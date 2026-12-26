"""Nonblocking, single-owner input state machine. No Windows imports or background input."""
from dataclasses import dataclass

KEYS=("Enter","Double Enter","Down","NumPad Down","NumPad 2","Tab","None")
ACTIVE=("Countdown","Running","Paused")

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
    countdown: int=3
    start_line: int=1
    mode: str="Automatic"
    last_key: bool=True
    ignore_blank: bool=False
    trim: bool=False
    def validate(self):
        if self.key not in KEYS or self.mode not in ("Automatic","Manual"): raise ValueError("Invalid input mode or action")
        for value,low,high,name in ((self.char_ms,0,1000,"Character delay"),(self.line_ms,0,5000,"Line delay"),(self.countdown,0,10,"Countdown")):
            if not isinstance(value,int) or not low<=value<=high: raise ValueError(f"{name} must be {low}–{high}")
        if not isinstance(self.start_line,int) or self.start_line<1: raise ValueError("Start row must be >= 1")

class Controller:
    def __init__(self, keyboard):
        self.keyboard=keyboard
        self.state="Ready"
        self.message="Ready"
        self.records=[]
        self.row_index=0
        self.char_index=0
        self.action_index=0
        self.source_text=""
        self.can_resume=False
        self.stopped_manual_wait=False
        self.config=Config()
        self.target=None
        self.due=0.0
        self.remaining=0.0
        self.resume_state="Running"
        self.manual_wait=False
    @property
    def active(self): return self.state in ACTIVE
    @property
    def current_line(self):
        if not self.records: return 0
        return self.records[min(self.row_index,len(self.records)-1)][0]
    @property
    def progress(self): return self.row_index,len(self.records)
    def start(self,text,config,now,target=None):
        if self.active: raise RuntimeError("An input run is already active")
        config.validate()
        if not text: raise ValueError("Enter or extract some text first")
        raw=prepare_lines(text,False,config.trim)
        if config.start_line>len(raw): raise ValueError("Start row exceeds total rows")
        records=[(i,line) for i,line in enumerate(raw,1) if i>=config.start_line and (not config.ignore_blank or line.strip())]
        if not records: raise ValueError("No rows match current settings")
        if target is not None and not self.keyboard.is_target(target): raise ValueError("Focus the external target window")
        self.records=records
        self.source_text=text
        self.config=config
        self.row_index=self.char_index=self.action_index=0
        self.can_resume=False
        self.target=target
        self.manual_wait=False
        self.state="Countdown"
        self.message="Switch to target window"
        self.due=now+config.countdown
    def _focus_ok(self):
        h=self.keyboard.foreground()
        return self.keyboard.is_target(h) and (self.target is None or h==self.target)
    def _pause(self,now,message,resume_state=None):
        self.remaining=max(0.0,self.due-now)
        self.resume_state=resume_state or self.state
        self.state="Paused"
        self.message=message
        self.manual_wait=False
    def toggle_pause(self,now):
        if self.state=="Paused":
            if self.manual_wait:
                self.message="Manual mode: Start/Next hotkey sends next row"
                return
            if not self._focus_ok():
                self.message="Focus the original target window, then press Pause/Resume hotkey"
                return
            if self.target is None: self.target=self.keyboard.foreground()
            self.state=self.resume_state
            self.due=now+self.remaining
            self.message="Resumed"
        elif self.state in ("Countdown","Running"):
            self._pause(now,"Paused by user")
    def next_manual(self, now):
        if self.state!="Paused" or not self.manual_wait: return
        if not self._focus_ok():
            self.message="Focus the original target window, then press Start/Next hotkey"
            return
        self.manual_wait=False
        self.state="Running"
        self.due=max(self.due,now)
        self.message="Running"
    def stop(self,now=None,uncertain=False):
        if self.active:
            self.can_resume=not uncertain and self.target is not None
            self.stopped_manual_wait=self.manual_wait
            if self.state!="Paused":
                self.resume_state=self.state
                self.remaining=max(0.0,self.due-now) if now is not None else 0.0
            self.state="Stopped"
            self.message="Stopped; check the target row before restarting"
            self.manual_wait=False
    def arm_resume(self,text,config):
        if self.state!="Stopped" or not self.can_resume:
            raise ValueError("No safe stopped checkpoint to resume")
        if text!=self.source_text or config!=self.config:
            raise ValueError("Text or settings changed; start a new run instead")
        self.state="Paused"
        self.manual_wait=self.stopped_manual_wait
        self.can_resume=False
        self.message="Verified checkpoint armed; refocus original target and use Pause/Resume (Start/Next for manual wait)"
    def tick(self,now):
        if self.state not in ("Countdown","Running"): return
        if self.target is not None and not self._focus_ok():
            self._pause(now,"Target window changed; refocus it and press Pause/Resume hotkey")
            return
        if self.state=="Countdown":
            self.message=f"Starting in {max(0,self.due-now):.1f}s • focus target"
            if now<self.due: return
            if not self._focus_ok():
                self._pause(now,"No external target; focus it and press Pause/Resume hotkey","Countdown")
                return
            self.target=self.keyboard.foreground()
            self.state="Running"
            self.message="Running"
            return
        if now<self.due: return
        if not self._focus_ok():
            self._pause(now,"Focus changed; return to target and press Pause/Resume hotkey")
            return
        line=self.records[self.row_index][1]
        try:
            # One character or one line action per tick; never send an entire row in a loop.
            if self.char_index<len(line):
                self.keyboard.send_char(line[self.char_index])
                self.char_index+=1
                self.due=now+self.config.char_ms/1000
                return
            final=self.row_index==len(self.records)-1
            if self.config.key!="None" and (not final or self.config.last_key):
                if self.config.key=="Double Enter":
                    self.keyboard.send_key("Enter")
                    self.action_index+=1
                    if self.action_index==1:
                        self.due=now+.2
                        return
                else:
                    self.keyboard.send_key(self.config.key)
            self.row_index+=1
            self.char_index=self.action_index=0
            self.due=now+self.config.line_ms/1000
            if final:
                self.state="Completed"
                self.message="All selected rows entered"
            elif self.config.mode=="Manual":
                self.state="Paused"
                self.manual_wait=True
                self.message="Manual mode: Start/Next hotkey sends next row"
        except InterruptedError as exc:
            self.stop(now,uncertain=True)
            self.message=str(exc)
        except (OSError,RuntimeError,ValueError) as exc:
            self._pause(now, str(exc))
