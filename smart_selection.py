"""Geometry and guarded editor updates for editable two-point selections."""
from dataclasses import dataclass
from bisect import bisect_left,bisect_right

MODES=('Free rectangle','Two-point smart')
HANDLES=('nw','n','ne','w','e','sw','s','se')

def clip(value):return max(0.,min(1.,value))

def edit_rect(rect,handle,start,point):
    l,t,r,b=rect
    dx,dy=point[0]-start[0],point[1]-start[1]
    if handle=='move':
        dx=max(-l,min(1-r,dx));dy=max(-t,min(1-b,dy))
        return l+dx,t+dy,r+dx,b+dy
    if 'w' in handle:l=clip(l+dx)
    if 'e' in handle:r=clip(r+dx)
    if 'n' in handle:t=clip(t+dy)
    if 's' in handle:b=clip(b+dy)
    return min(l,r),min(t,b),max(l,r),max(t,b)

def handle_points(rect):
    l,t,r,b=rect;cx=(l+r)/2;cy=(t+b)/2
    return dict(zip(HANDLES,((l,t),(cx,t),(r,t),(l,cy),(r,cy),(l,b),(cx,b),(r,b))))

@dataclass(frozen=True)
class Capture:
    prefix: str
    selected: str
    suffix: str=''
    @property
    def result(self):return self.prefix+self.selected+self.suffix
    @classmethod
    def create(cls,old,new,append):return cls(old+'\n' if old and append else '',new)
    def adjust(self,current,new):
        # Preserve rows subsequently appended, but never guess where edited content went.
        if current==self.result:return Capture(self.prefix,new,self.suffix)
        if current.startswith(self.result+'\n'):
            return Capture(self.prefix,new,self.suffix+current[len(self.result):])
        return None


def visible_row_labels(rows,page_height,margin,scroll_y,viewport_height,minimum_gap=10):
    """Label source rows using PDF-space centers, skipping only overlapping labels.

    Dropped labels retain their original numbering; scrolling never renumbers rows.
    """
    last=float('-inf');labels=[]
    for number,center in enumerate(rows,1):
        y=margin+center*page_height
        if y-last+1e-7<minimum_gap:continue
        last=y
        relative=y-scroll_y
        if 5<=relative<=viewport_height-5:labels.append((number,relative))
    return tuple(labels)


class RowLabelIndex:
    """Precompute stable non-overlapping source labels once per page/zoom."""
    def __init__(self,rows,page_height,margin,minimum_gap=10):
        positions=[];numbers=[];last=float("-inf")
        for number,center in enumerate(rows,1):
            y=margin+center*page_height
            if y-last+1e-7<minimum_gap:continue
            positions.append(y);numbers.append(number);last=y
        self.positions=tuple(positions);self.numbers=tuple(numbers)
    def visible(self,scroll_y,viewport_height):
        lo=bisect_left(self.positions,scroll_y+5)
        hi=bisect_right(self.positions,scroll_y+viewport_height-5)
        return tuple((self.numbers[i],self.positions[i]-scroll_y) for i in range(lo,hi))
