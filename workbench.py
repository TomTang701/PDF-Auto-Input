"""Pure helpers for multi-page capture, review and nonsensitive local preferences."""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, localcontext
from datetime import date
from pathlib import Path
from collections import Counter
import json
import math
import os
import re
from input_engine import Config, KEYS, validate_sequence
from key_actions import validate_control_sequence, DISPLAY_KEYS
from pdf_extract import PDFDocument

# Validate dates without normalizing or altering the original input.
_MONTHS={name:i for i,name in enumerate(("january","february","march","april","may","june",
    "july","august","september","october","november","december"),1)}
_MONTHS.update({name[:3]:i for name,i in tuple(_MONTHS.items())})
_MONTHS["sept"]=9

def _calendar_date(year,month,day):
    try:date(year,month,day);return True
    except (ValueError,OverflowError):return False

def _date_row(value):
    value=value.strip()
    # A leading four-digit year is unambiguously year/month/day.
    m=re.fullmatch(r"([0-9]{4})([-/.])([0-9]{1,2})\2([0-9]{1,2})",value)
    if m:return _calendar_date(int(m[1]),int(m[3]),int(m[4]))
    m=re.fullmatch(r"([0-9]{1,2})([-/.])([0-9]{1,2})\2([0-9]{2}|[0-9]{4})",value)
    if m:
        a,b,year=int(m[1]),int(m[3]),int(m[4])
        if len(m[4])==2:year+=2000
        return _calendar_date(year,a,b) or _calendar_date(year,b,a)
    m=re.fullmatch(r"([0-9]{4})年([0-9]{1,2})月([0-9]{1,2})日",value)
    if m:return _calendar_date(int(m[1]),int(m[2]),int(m[3]))
    # US statements often omit the year. Slash-separated month/day only;
    # leap year allows Feb 29 without guessing the statement year.
    m=re.fullmatch(r"([0-9]{1,2})/([0-9]{1,2})",value)
    if m:return _calendar_date(2000,int(m[1]),int(m[2]))
    m=re.fullmatch(r"([A-Za-z]+)\.? +([0-9]{1,2}),? +([0-9]{4})",value)
    if m:return _calendar_date(int(m[3]),_MONTHS.get(m[1].lower(),0),int(m[2]))
    m=re.fullmatch(r"([0-9]{1,2}) +([A-Za-z]+)\.?,? +([0-9]{4})",value)
    if m:return _calendar_date(int(m[3]),_MONTHS.get(m[2].lower(),0),int(m[1]))
    return False

def date_only_rows(text):
    rows=[row.strip() for row in text.replace("\r\n","\n").replace("\r","\n").split("\n") if row.strip()]
    return bool(rows) and all(_date_row(row) for row in rows)

def complete_date_years(text,year,position="after"):
    """Explicitly add a chosen year to whole US M/D rows only, preserving the text."""
    year=year.strip()
    if not re.fullmatch(r"[0-9]{4}",year) or int(year)<1:
        raise ValueError("Enter a valid four-digit year (0001–9999).")
    if position not in ("after","before"):
        raise ValueError("Choose year first or year last.")
    count=0
    def complete(match):
        nonlocal count
        if not _calendar_date(int(year),int(match[2]),int(match[3])):
            return match[0]
        count+=1
        md=f"{match[2]}/{match[3]}"
        value=f"{year}/{md}" if position=="before" else f"{md}/{year}"
        return f"{match[1]}{value}{match[4]}"
    # Split on native line endings and preserve the separators verbatim.
    parts=re.split(r"(\r\n|\n|\r)",text)
    for i in range(0,len(parts),2):
        parts[i]=re.sub(r"^([ \t]*)([0-9]{1,2})/([0-9]{1,2})([ \t]*)$",complete,parts[i])
    return "".join(parts),count

def auto_complete_date_years(text,year,position="after"):
    """Conservative automatic operation: all non-empty rows must be valid dates.
    If a yearless date is invalid for the selected year, don't change any row.
    """
    if not date_only_rows(text):return text,0
    expected=sum(bool(re.fullmatch(r"[0-9]{1,2}/[0-9]{1,2}",row.strip())) for row in re.split(r"\r\n|\r|\n",text))
    if not expected:return text,0
    result,count=complete_date_years(text,year,position)
    return (result,count) if count==expected else (text,0)

def generate_number_rows(initial,step,count):
    """Build one exact decimal value per row without binary floating-point rounding."""
    numbers=[initial.strip(),step.strip()]
    if any(len(value)>30 or not re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)",value) for value in numbers):
        raise ValueError("Enter plain numbers (up to 30 characters), using a decimal point if needed.")
    count=count.strip()
    if not re.fullmatch(r"[0-9]{1,5}",count) or not 1<=int(count)<=10000:
        raise ValueError("Row count must be a whole number from 1 to 10000.")
    start,increment=map(Decimal,numbers)
    places=max(0,-start.as_tuple().exponent,-increment.as_tuple().exponent)
    # Two 30-character inputs and a 5-digit multiplier fit in this precision,
    # including the fractional alignment when one value is entirely integral.
    with localcontext() as context:
        context.prec=70
        values=[]
        for index in range(int(count)):
            value=start+increment*index
            if not value:value=value.copy_abs()
            values.append(format(value,f".{places}f"))
    return "\n".join(values)

def combine_text(old,new,append):
    if not append: return new
    if not new: return old
    return old+"\n"+new if old else new

def parse_page_range(value,count):
    if not value.strip(): raise ValueError("Enter pages such as 1-5 or 1,3,5")
    pages=set()
    for part in value.split(","):
        m=re.fullmatch(r"\s*(\d+)\s*(?:-\s*(\d+)\s*)?",part)
        if not m: raise ValueError("Use page numbers or ranges, such as 1-5,8")
        a=int(m[1]);b=int(m[2] or m[1])
        if not 1<=a<=b<=count: raise ValueError(f"Page range must be 1–{count}")
        if b-a+1>200: raise ValueError("Select at most 200 pages per batch")
        pages.update(range(a-1,b))
        if len(pages)>200: raise ValueError("Select at most 200 pages per batch")
    return sorted(pages)

@dataclass(frozen=True)
class BatchPage:
    page: int
    text: str
    status: str
    locations: tuple=()
    @property
    def rows(self):
        return len(self.text.split("\n")) if self.text else 0

@dataclass
class BatchResult:
    details: list[BatchPage]
    @property
    def text(self):return self.selected_text({p.page for p in self.details})
    @property
    def skipped(self):return [p.page for p in self.details if not p.text]
    @property
    def pages(self):return [p.page for p in self.details if p.text]
    def selected_text(self,included):return "\n".join(p.text for p in self.details if p.text and p.page in included)

class BatchSession:
    """One PDF document and one page per UI tick. Close on completion/cancellation."""
    def __init__(self,path,rect,source_size,smart=False):
        self.doc=PDFDocument(path)
        self.rect=rect
        self.source_size=source_size
        self.smart=smart
    def read_page(self,index):
        page=self.doc.page(index)
        if abs(page.width-self.source_size[0])>2 or abs(page.height-self.source_size[1])>2:
            return BatchPage(index+1,"","Different page size — skipped")
        text,locations=page.extract_with_locations(self.rect,self.smart)
        status="Review selection edge" if text and page.edge_warning_count(self.rect,self.smart) else (
            "Ready for review" if text else "No selected text — skipped")
        return BatchPage(index+1,text,status,locations)
    def close(self):self.doc.close()

def batch_extract(path,indices,rect,source_size):
    session=BatchSession(path,rect,source_size)
    try:return BatchResult([session.read_page(index) for index in indices])
    finally:session.close()

AMOUNT=re.compile(r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?|\.\d+")
def parse_amount(raw):
    text=raw.strip().replace("−","-").replace("＄","$")
    parenthesized=text.startswith("(") and text.endswith(")")
    if parenthesized:text=text[1:-1].strip()
    negative=parenthesized
    sign=None
    if text[:1] in ("+","-"):
        sign=text[0];text=text[1:].strip()
    if text.startswith("$"):
        text=text[1:].strip()
        if text[:1] in ("+","-"):
            if sign is not None:return None
            sign=text[0];text=text[1:].strip()
    if text.endswith("-"):
        if sign is not None:return None
        sign="-";text=text[:-1].strip()
    if parenthesized and sign is not None:return None
    if not AMOUNT.fullmatch(text):return None
    try:
        value=Decimal(text.replace(",",""))
        return value.copy_negate() if negative or sign=="-" else value
    except InvalidOperation:return None

@dataclass(frozen=True)
class ReviewRow:
    line: int
    raw: str
    amount: Decimal|None
    note: str

def review_rows(text):
    if not text:return [],Decimal(0),0
    data=text.split("\n")
    duplicate=Counter(row for row in data if row.strip())
    amounts=[parse_amount(raw) for raw in data]
    numbers=[amount for amount in amounts if amount is not None]
    # Compare exact Decimal values but never change raw text or delete a row.
    same_value=Counter(numbers)
    rows=[]
    for index,(raw,amount) in enumerate(zip(data,amounts),1):
        notes=[]
        if not raw.strip(): notes.append("Blank")
        elif amount is None: notes.append("Non-amount")
        if duplicate[raw]>1: notes.append("Repeat (check)")
        if amount is not None and same_value[amount]>duplicate[raw]:notes.append("Same amount (check)")
        rows.append(ReviewRow(index,raw,amount,", ".join(notes)))
    if not numbers:return rows,Decimal(0),0
    # Exact subtotal even for unusually large integer/fractional values.
    integer=max(1,max(v.adjusted()+1 for v in numbers if v) if any(numbers) else 1)
    fractional=max(0,max(-v.as_tuple().exponent for v in numbers))
    with localcontext() as context:
        context.prec=max(28,integer+fractional+len(str(len(numbers)))+2)
        total=sum(numbers,Decimal(0))
    return rows,total,len(numbers)

def review_context(text,kind="Auto"):
    raw=text.split("\n") if text else []
    nonempty=[line for line in raw if line.strip()]
    dates=sum(date_only_rows(line) for line in nonempty)
    amounts=sum(parse_amount(line) is not None for line in nonempty)
    if kind not in ("Auto","Dates","Amounts","Text"):raise ValueError("Invalid review type")
    if kind=="Auto":
        if nonempty and dates*4>=len(nonempty)*3:
            kind="Dates"
        elif nonempty and amounts*4>=len(nonempty)*3:
            kind="Amounts"
        else:
            kind="Text"
    rows,total,count=review_rows(text)
    if kind=="Amounts":return kind,rows,total,count
    seen=Counter(line for line in raw if line.strip())
    contextual=[]
    for index,line in enumerate(raw,1):
        notes=[]
        if not line.strip():notes.append("Blank")
        elif kind=="Dates" and not date_only_rows(line):notes.append("Invalid date (check)")
        if seen[line]>1:notes.append("Repeat (check)")
        contextual.append(ReviewRow(index,line,None,", ".join(notes)))
    return kind,contextual,Decimal(0),0

HOTKEY_CHOICES=tuple(f"F{i}" for i in range(1,12))
DEFAULT_HOTKEYS=("F8","F10")
BUILTINS={
    "Sage 50 (Double Enter)":{"key":"Double Enter","char_ms":40,"line_ms":400},
    "Excel (Down)":{"key":"Down","char_ms":30,"line_ms":200},
    "Notepad (Enter)":{"key":"Enter","char_ms":30,"line_ms":200},
}
def validate_hotkeys(keys):
    if len(keys)!=2 or len(set(keys))!=2 or any(k not in HOTKEY_CHOICES for k in keys):
        raise ValueError("Choose two different function keys from F1–F11")
    return tuple(keys)

def _profile_settings(profile):
    # Only whitelist non-sensitive input settings, independent of locale.
    cfg=Config(key=profile["key"],char_ms=profile["char_ms"],line_ms=profile["line_ms"],
        pre_ms=profile.get("pre_ms",0),action_ms=profile.get("action_ms",200),
        row_sequence=tuple(profile.get("row_sequence",())))
    cfg.validate()
    return {"key":cfg.key,"char_ms":cfg.char_ms,"line_ms":cfg.line_ms,"pre_ms":cfg.pre_ms,
        "action_ms":cfg.action_ms,"row_sequence":list(cfg.row_sequence)}

def _template_settings(settings):
    profile=_profile_settings(settings)
    cfg=Config(**profile,countdown=settings.get("countdown",1),mode=settings.get("mode","Automatic"),
        last_key=settings.get("last_key",True),ignore_blank=settings.get("ignore_blank",False),
        trim=settings.get("trim",False))
    cfg.validate()
    for key in ("last_key","ignore_blank","trim"):
        if not isinstance(getattr(cfg,key),bool):raise ValueError("Template contains invalid settings")
    return {**profile,"countdown":cfg.countdown,"mode":cfg.mode,"last_key":cfg.last_key,
        "ignore_blank":cfg.ignore_blank,"trim":cfg.trim}

def _valid_template_geometry(rect,page_size):
    if not isinstance(rect,(tuple,list)) or not isinstance(page_size,(tuple,list)) or len(rect)!=4 or len(page_size)!=2:
        raise ValueError("Invalid template geometry")
    if any(type(v) not in (int,float) or not math.isfinite(v) for v in (*rect,*page_size)):
        raise ValueError("Invalid template geometry")
    l,t,r,b=rect
    if not (0<=l<r<=1 and 0<=t<b<=1) or any(v<=0 or v>100000 for v in page_size):
        raise ValueError("Invalid template geometry")
    return list(rect),list(page_size)

LOCAL_SETTING_DEFAULTS={"last_notice_version":"","auto_year":False,"date_year":"","date_year_position":"after","auto_loupe":True,"theme":"default","split_percent":55,"advanced_open":False,"check_updates":True,"skip_version":"","double_start":True,"auto_date":True,"mode":"Automatic","row_action":"Enter",
    "char_ms":30,"line_ms":200,"action_ms":200,"pre_ms":0,"countdown":1,
    "last_key":True,"ignore_blank":False,"trim":False,"append":False,"zoom":100,"selection_mode":"Free rectangle"}
LOCAL_SETTING_LIMITS={"split_percent":(35,65),"char_ms":(0,1000),"line_ms":(0,5000),"action_ms":(0,5000),"pre_ms":(0,5000),"countdown":(0,10)}
LOCAL_ZOOMS=(50,75,100,125,150,175,200,250,300)

class Preferences:
    def __init__(self,path=None):
        self.path=Path(path) if path is not None else Path(os.getenv("LOCALAPPDATA",str(Path.home())))/"PDF Auto Input"/"preferences.json"
        self.hotkeys=DEFAULT_HOTKEYS
        self.profiles={}
        self.language="en"
        self.custom_sequence=("Enter","Enter")
        self.custom_gap_ms=200
        self.templates={}
        self.settings=dict(LOCAL_SETTING_DEFAULTS)
        try:data=json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {}
        except (ValueError,OSError):data={}
        if not isinstance(data,dict):data={}
        try:
            saved=data.get("hotkeys",DEFAULT_HOTKEYS)
            if isinstance(saved,(list,tuple)) and len(saved)==3:saved=(saved[0],saved[2])
            self.hotkeys=validate_hotkeys(saved)
        except (ValueError,TypeError):pass
        if data.get("language") in ("en","zh"):self.language=data["language"]
        self.set_settings(data.get("settings",{}))
        try:self.set_custom_sequence(data.get("custom_sequence",self.custom_sequence),data.get("custom_gap_ms",200))
        except (ValueError,TypeError):pass
        for name,profile in (data.get("profiles",{}) if isinstance(data.get("profiles",{}),dict) else {}).items():
            try:self.save_profile(name,profile)
            except (ValueError,TypeError,KeyError,AttributeError):pass
        for name,template in (data.get("templates",{}) if isinstance(data.get("templates",{}),dict) else {}).items():
            try:self.save_template(name,template["rect"],template["page_size"],template["settings"])
            except (ValueError,TypeError,KeyError,AttributeError):pass
    def set_settings(self,values):
        """Merge only validated, explicitly non-sensitive settings."""
        if not isinstance(values,dict):return
        for name,value in values.items():
            if name not in LOCAL_SETTING_DEFAULTS:continue
            default=LOCAL_SETTING_DEFAULTS[name]
            if type(default) is bool:
                valid=type(value) is bool
            elif name in LOCAL_SETTING_LIMITS:
                low,high=LOCAL_SETTING_LIMITS[name]
                valid=type(value) is int and low<=value<=high
            elif name in ("skip_version","last_notice_version"):
                from updater import version_tuple
                valid=isinstance(value,str) and (value=="" or (value.startswith("v") and version_tuple(value) is not None))
            elif name=="date_year":
                valid=isinstance(value,str) and (value=="" or bool(re.fullmatch(r"[0-9]{4}",value)) and int(value)>0)
            elif name=="date_year_position":
                valid=value in ("before","after")
            elif name=="zoom":
                valid=type(value) is int and value in LOCAL_ZOOMS
            elif name=="theme":
                valid=value in ("default","dark","xp","aero")
            elif name=="mode":
                valid=value in ("Automatic","Manual")
            elif name=="selection_mode":
                valid=value in ("Free rectangle","Two-point smart")
            elif name=="row_action":
                valid=value in DISPLAY_KEYS
            else:
                valid=False
            if valid:self.settings[name]=value
    def save_profile(self,name,profile):
        name=name.strip()
        if not name or len(name)>60 or name in BUILTINS:raise ValueError("Enter a unique custom profile name (1–60 characters)")
        self.profiles[name]=_profile_settings(profile)
    def choices(self):return {**BUILTINS,**self.profiles}
    def set_custom_sequence(self,keys,gap):
        seq=validate_sequence(keys)
        validate_control_sequence(seq,self.hotkeys)
        if type(gap) is not int or not 0<=gap<=5000:raise ValueError("Key gap must be 0–5000")
        self.custom_sequence=seq
        self.custom_gap_ms=gap
    def save_template(self,name,rect,page_size,settings):
        name=name.strip()
        if not name or len(name)>60:raise ValueError("Enter a template name (1–60 characters)")
        rect,page_size=_valid_template_geometry(rect,page_size)
        self.templates[name]={"rect":rect,"page_size":page_size,"settings":_template_settings(settings)}
    def template_rect(self,name,page_size):
        template=self.templates[name]
        _,size=_valid_template_geometry(template["rect"],page_size)
        if any(abs(a-b)>2 for a,b in zip(template["page_size"],size)):
            raise ValueError("Template page size differs from this page; draw a new selection")
        return tuple(template["rect"])
    def save(self):
        self.path.parent.mkdir(parents=True,exist_ok=True)
        tmp=self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"hotkeys":list(self.hotkeys),"profiles":self.profiles,
            "language":self.language,"custom_sequence":list(self.custom_sequence),
            "custom_gap_ms":self.custom_gap_ms,"templates":self.templates,"settings":self.settings},indent=2,ensure_ascii=False),encoding="utf-8")
        tmp.replace(self.path)
