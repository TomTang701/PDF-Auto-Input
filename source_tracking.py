"""Session-only exact source links. Never infer locations from matching strings."""
from dataclasses import dataclass

@dataclass(frozen=True)
class SourceLocation:
    page: int
    rect: tuple[float,float,float,float]

class SourceMap:
    def __init__(self):
        self.invalidate()
    def invalidate(self):
        self.text=""
        self.locations=()
    @staticmethod
    def count(text):
        return len(text.split("\n")) if text else 0
    def links(self,text):
        return self.locations if text==self.text else (None,)*self.count(text)
    def replace(self,text,locations=()):
        self.text=text
        self.locations=tuple(locations) if len(locations)==self.count(text) else (None,)*self.count(text)
    def capture(self,old,new,locations,append):
        before=self.links(old) if append and old else ()
        self.replace(old+"\n"+new if before else new, before+tuple(locations))
    def adjust(self,current,prefix,old_selected,new,suffix,locations):
        # Prefix/suffix boundaries are created only by the Capture abstraction.
        expected=prefix+old_selected+suffix
        if expected!=current:
            self.replace(prefix+new+suffix)
            return
        links=self.links(current)
        first=prefix.count("\n")
        last=first+self.count(old_selected)
        self.replace(prefix+new+suffix,links[:first]+tuple(locations)+links[last:])
    def lookup(self,text,row):
        if text!=self.text or not 1<=row<=len(self.locations):return None
        return self.locations[row-1]
