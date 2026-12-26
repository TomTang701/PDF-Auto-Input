"""Pure helpers for multi-page capture, review and nonsensitive local preferences."""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from collections import Counter
import json
import os
import re
from input_engine import Config, KEYS
from pdf_extract import PDFDocument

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

@dataclass
class BatchResult:
    text: str
    skipped: list
    pages: list

def batch_extract(path,indices,rect,source_size):
    doc=PDFDocument(path)
    values=[]; skipped=[]; pages=[]
    try:
        for index in indices:
            page=doc.page(index)
            if (abs(page.width-source_size[0])>2 or abs(page.height-source_size[1])>2):
                skipped.append(index+1); continue
            text=page.extract(rect)
            if text:
                values.append(text); pages.append(index+1)
            else: skipped.append(index+1)
    finally: doc.close()
    return BatchResult("\n".join(values),skipped,pages)

AMOUNT=re.compile(r"(?P<sign>[+-]?)(?:\$\s*)?(?P<num>(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?|\.\d+)\Z")
def parse_amount(raw):
    text=raw.strip()
    negative=text.startswith("(") and text.endswith(")")
    if negative:text=text[1:-1].strip()
    m=AMOUNT.fullmatch(text)
    if not m or (negative and m["sign"]): return None
    try:
        value=Decimal(m["num"].replace(",",""))
        return -value if negative or m["sign"]=="-" else value
    except InvalidOperation: return None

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
    rows=[];total=Decimal(0);count=0
    for index,raw in enumerate(data,1):
        amount=parse_amount(raw)
        notes=[]
        if not raw.strip(): notes.append("Blank")
        elif amount is None: notes.append("Non-amount")
        if duplicate[raw]>1: notes.append("Repeat (check)")
        if amount is not None: total+=amount;count+=1
        rows.append(ReviewRow(index,raw,amount,", ".join(notes)))
    return rows,total,count

HOTKEY_CHOICES=tuple(f"F{i}" for i in range(1,12))
DEFAULT_HOTKEYS=("F8","F9","F10")
BUILTINS={
    "Sage 50 (Double Enter)":{"key":"Double Enter","char_ms":40,"line_ms":400},
    "Excel (Down)":{"key":"Down","char_ms":30,"line_ms":200},
    "Notepad (Enter)":{"key":"Enter","char_ms":30,"line_ms":200},
}
def validate_hotkeys(keys):
    if len(keys)!=3 or len(set(keys))!=3 or any(k not in HOTKEY_CHOICES for k in keys):
        raise ValueError("Choose three different function keys from F1–F11")
    return tuple(keys)

class Preferences:
    def __init__(self,path=None):
        self.path=Path(path) if path is not None else Path(os.getenv("LOCALAPPDATA",str(Path.home())))/"PDF Auto Input"/"preferences.json"
        self.hotkeys=DEFAULT_HOTKEYS
        self.profiles={}
        if self.path.exists():
            try:
                data=json.loads(self.path.read_text(encoding="utf-8"))
                self.hotkeys=validate_hotkeys(data.get("hotkeys",DEFAULT_HOTKEYS))
                for name,profile in data.get("profiles",{}).items():
                    try:self.save_profile(name,profile)
                    except (ValueError,TypeError,KeyError):pass
            except (ValueError,TypeError,AttributeError,OSError): pass
    def save_profile(self,name,profile):
        name=name.strip()
        if not name or len(name)>60 or name in BUILTINS:raise ValueError("Enter a unique custom profile name (1–60 characters)")
        setting=Config(key=profile["key"],char_ms=profile["char_ms"],line_ms=profile["line_ms"])
        setting.validate()
        self.profiles[name]={"key":setting.key,"char_ms":setting.char_ms,"line_ms":setting.line_ms}
    def choices(self):return {**BUILTINS,**self.profiles}
    def save(self):
        self.path.parent.mkdir(parents=True,exist_ok=True)
        tmp=self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"hotkeys":list(self.hotkeys),"profiles":self.profiles},indent=2),encoding="utf-8")
        tmp.replace(self.path)
