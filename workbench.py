"""Pure helpers for multi-page capture, review and nonsensitive local preferences."""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, localcontext
from datetime import date
from pathlib import Path
from collections import Counter
import json
import os
import re
from input_engine import Config, KEYS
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
    def __init__(self,path,rect,source_size):
        self.doc=PDFDocument(path)
        self.rect=rect
        self.source_size=source_size
    def read_page(self,index):
        page=self.doc.page(index)
        if abs(page.width-self.source_size[0])>2 or abs(page.height-self.source_size[1])>2:
            return BatchPage(index+1,"","Different page size — skipped")
        text=page.extract(self.rect)
        return BatchPage(index+1,text,"Ready for review" if text else "No selected text — skipped")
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

class Preferences:
    def __init__(self,path=None):
        self.path=Path(path) if path is not None else Path(os.getenv("LOCALAPPDATA",str(Path.home())))/"PDF Auto Input"/"preferences.json"
        self.hotkeys=DEFAULT_HOTKEYS
        self.profiles={}
        if self.path.exists():
            try:
                data=json.loads(self.path.read_text(encoding="utf-8"))
                saved=data.get("hotkeys",DEFAULT_HOTKEYS)
                # Migrate older Start/Pause/Stop preferences without changing Start or Stop.
                if isinstance(saved,(list,tuple)) and len(saved)==3:saved=(saved[0],saved[2])
                self.hotkeys=validate_hotkeys(saved)
                for name,profile in data.get("profiles",{}).items():
                    try:self.save_profile(name,profile)
                    except (ValueError,TypeError,KeyError):pass
            except (ValueError,TypeError,AttributeError,OSError): pass
    def save_profile(self,name,profile):
        name=name.strip()
        if not name or len(name)>60 or name in BUILTINS:raise ValueError("Enter a unique custom profile name (1–60 characters)")
        setting=Config(key=profile["key"],char_ms=profile["char_ms"],line_ms=profile["line_ms"],pre_ms=profile.get("pre_ms",0),action_ms=profile.get("action_ms",200),row_sequence=tuple(profile.get("row_sequence",())))
        setting.validate()
        self.profiles[name]={"key":setting.key,"char_ms":setting.char_ms,"line_ms":setting.line_ms,"pre_ms":setting.pre_ms,"action_ms":setting.action_ms,"row_sequence":list(setting.row_sequence)}
    def choices(self):return {**BUILTINS,**self.profiles}
    def save(self):
        self.path.parent.mkdir(parents=True,exist_ok=True)
        tmp=self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"hotkeys":list(self.hotkeys),"profiles":self.profiles},indent=2),encoding="utf-8")
        tmp.replace(self.path)
