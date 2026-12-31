"""Nonblocking, single-owner input state machine. No Windows imports or background input."""
from dataclasses import dataclass
from key_actions import PRIMITIVE_KEYS, MAX_SEQUENCE, DISPLAY_KEYS
KEYS=("Enter","Double Enter","Down","NumPad Down","NumPad 2","Tab","Enter → Tab","Down → Enter","Custom","None")
ACTIVE=("Countdown","Running","Waiting")

def choose_hotkey_event(events):
    """Stop always wins; do not replay queued start events through confirmation."""
    return next((event for event in events if event[0]==10),
                next((event for event in events if event[0]==8),None))

def validate_sequence(keys):
    if not isinstance(keys,(tuple,list)) or not 1<=len(keys)<=MAX_SEQUENCE or any(k not in PRIMITIVE_KEYS for k in keys):
        raise ValueError(f"Custom sequence needs 1–{MAX_SEQUENCE} supported keys")
    return tuple(keys)

def prepare_lines(text,ignore_blank=False,trim=False):
    lines=text.replace("\r\n","\n").replace("\r","\n").split("\n")
    if trim: lines=[x.strip() for x in lines]
    if ignore_blank: lines=[x for x in lines if x.strip()]
    return lines

@dataclass(frozen=True)
class Config:
    key: str="Enter"
    char_ms: int=30
    line_ms: int=200
    countdown: int=1
    start_line: int=1
    mode: str="Automatic"
    last_key: bool=True
    ignore_blank: bool=False
    trim: bool=False
    action_ms: int=200
    pre_ms: int=0
    row_sequence: tuple[str,...]=()
    end_line: int=0 # 0 means through the last original source row
    def actions(self):
        if self.key=="None":return ()
        if self.key=="Double Enter":return ("Enter","Enter")
        if self.key=="Enter → Tab":return ("Enter","Tab")
        if self.key=="Down → Enter":return ("Down","Enter")
        if self.key=="Custom":return self.row_sequence
        return (self.key,)
    def validate(self):
        if self.key not in KEYS or self.mode not in ("Automatic","Manual"): raise ValueError("Invalid input mode or action")
        for value,low,high,name in ((self.char_ms,0,1000,"Character delay"),(self.line_ms,0,5000,"Line delay"),(self.action_ms,0,5000,"Key gap"),(self.pre_ms,0,5000,"Pre-input delay"),(self.countdown,0,10,"Countdown")):
            if not isinstance(value,int) or not low<=value<=high: raise ValueError(f"{name} must be {low}–{high}")
        if self.key=="Custom":validate_sequence(self.row_sequence)
        if not isinstance(self.start_line,int) or self.start_line<1: raise ValueError("Start row must be >= 1")
        if not isinstance(self.end_line,int) or self.end_line<0 or (self.end_line and self.end_line<self.start_line):raise ValueError("End row must be 0 (all) or at least Start row")

class StartConfirmation:
    """One pending acknowledgement; a different snapshot is never confirmed."""
    def __init__(self): self.pending=None
    def clear(self): self.pending=None
    def valid(self,snapshot):
        if snapshot is None or self.pending!=snapshot:
            self.clear();return False
        return True
    def press(self,snapshot):
        if snapshot is None:
            self.clear();return False
        if self.pending==snapshot:
            self.clear();return True
        self.pending=snapshot
        return False

class Controller:
    def __init__(self, keyboard):
        self.keyboard=keyboard
        self.state="Ready"
        self.message="Ready"
        self.records=[]
        self.row_index=0
        self.char_index=0
        self.action_index=0
        self.send_attempted=False
        self.row_prepared=False
        self.config=Config()
        self.target=None
        self.target_identity=None
        self.expected_initial_focus=None
        self.due=0.0
    @property
    def active(self): return self.state in ACTIVE
    @property
    def current_line(self):
        if not self.records: return 0
        return self.records[min(self.row_index,len(self.records)-1)][0]
    @property
    def progress(self): return self.row_index,len(self.records)
    def row_marks(self):
        """Sent rows, next/current row, and uncertain stopped row (original indices)."""
        completed=tuple(row for row,_ in self.records[:self.row_index])
        if self.row_index>=len(self.records):return completed,None,None
        line=self.records[self.row_index][0]
        if self.state=="Stopped" and self.send_attempted:return completed,None,line
        if self.state in (*ACTIVE,"Stopped"):return completed,line,None
        return completed,None,None
    def start(self,text,config,now,target=None,expected_focus=None):
        if self.active: raise RuntimeError("An input run is already active")
        config.validate()
        if not text: raise ValueError("Enter or extract some text first")
        raw=prepare_lines(text,False,config.trim)
        if config.start_line>len(raw): raise ValueError("Start row exceeds total rows")
        end=config.end_line or len(raw)
        if end>len(raw): raise ValueError("End row exceeds total rows")
        records=[(i,line) for i,line in enumerate(raw,1) if config.start_line<=i<=end and (not config.ignore_blank or line.strip())]
        if not records: raise ValueError("No rows match current settings")
        if target is not None and not self.keyboard.is_target(target): raise ValueError("Focus the external target window")
        self.records=records
        self.config=config
        self.row_index=self.char_index=self.action_index=0
        self.send_attempted=False
        self.row_prepared=False
        self.target=target
        self.target_identity=self._identity(target) if target is not None else None
        self.expected_initial_focus=expected_focus
        self.state="Countdown"
        self.message="Switch to target window"
        self.due=now+config.countdown
    def _identity(self,hwnd):
        identify=getattr(self.keyboard,"identity",None)
        return identify(hwnd) if identify else hwnd
    def _bind_target(self,hwnd):
        self.target=hwnd
        self.target_identity=self._identity(hwnd)
    def _arm_control_guard(self):
        # Record a known child control at the start of each uninterrupted text segment.
        # Some applications expose no child control; retain the top-level guard there.
        if self.expected_initial_focus is not None:return
        identify=getattr(self.keyboard,"focus_identity",None)
        focus=identify(self.target) if identify and self.target is not None else None
        if focus and focus[1]:self.expected_initial_focus=focus
    def _focus_ok(self):
        h=self.keyboard.foreground()
        if not (self.keyboard.is_target(h) and (self.target is None or (h==self.target and self._identity(h)==self.target_identity))):
            return False
        if self.expected_initial_focus is not None:
            identify=getattr(self.keyboard,"focus_identity",None)
            return identify is not None and identify(h)==self.expected_initial_focus
        return True
    def next_manual(self,now):
        if self.state!="Waiting":return
        if not self._focus_ok():
            self.stop(now,message="Target window changed; stopped. Check target and choose Start row before starting again")
            return
        self._arm_control_guard()
        self.state="Running"
        self.due=max(self.due,now)
        self.message="Running"
    def stop(self,now=None,message=None):
        if self.active:
            self.state="Stopped"
            self.message=message or "Stopped; check target row and Start row before pressing Start again"
    def tick(self,now):
        if not self.active:return
        if self.target is not None and not self._focus_ok():
            self.stop(now,message="Focus changed; stopped. Check target and Start row before starting again")
            return
        if self.state=="Waiting":return
        if self.state=="Countdown":
            self.message=f"Starting in {max(0,self.due-now):.1f}s • focus target"
            if now<self.due: return
            if not self._focus_ok():
                self.stop(now,message="No external target; focus the target and press Start again")
                return
            self._bind_target(self.keyboard.foreground())
            self._arm_control_guard()
            self.state="Running"
            self.message="Running"
            return
        if now<self.due: return
        if not self._focus_ok():
            self.stop(now,message="Focus changed; stopped. Check target and Start row before starting again")
            return
        line=self.records[self.row_index][1]
        try:
            # Pre-input wait applies once per row; Stop always ends the run.
            if not self.row_prepared:
                self._arm_control_guard()
                self.row_prepared=True
                if self.config.pre_ms:
                    self.due=now+self.config.pre_ms/1000
                    return
            # One character or one line action per tick; never send an entire row in a loop.
            if self.char_index<len(line):
                self.send_attempted=True
                self.keyboard.send_char(line[self.char_index])
                self.char_index+=1
                self.due=now+self.config.char_ms/1000
                return
            final=self.row_index==len(self.records)-1
            actions=self.config.actions() if not final or self.config.last_key else ()
            if self.action_index<len(actions):
                self.send_attempted=True
                self.keyboard.send_key(actions[self.action_index])
                self.expected_initial_focus=None
                self.action_index+=1
                if self.action_index<len(actions):
                    self.due=now+self.config.action_ms/1000
                    return
            self.row_index+=1
            self.char_index=self.action_index=0
            self.send_attempted=False
            self.row_prepared=False
            self.due=now+self.config.line_ms/1000
            if final:
                self.state="Completed"
                self.message="All selected rows entered"
            elif self.config.mode=="Manual":
                self.expected_initial_focus=None # The next manual hotkey explicitly chooses the next control.
                self.state="Waiting"
                self.message="Manual mode: Start/Next hotkey sends next row"
        except InterruptedError as exc:
            self.stop(now,message=str(exc))
        except (OSError,RuntimeError,ValueError) as exc:
            self.stop(now,message=f"{exc} — stopped; inspect the target before starting again")
