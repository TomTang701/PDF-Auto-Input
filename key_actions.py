"""Single foreground key capture + safe Windows physical key plans.

No hooks, logging or background monitoring. Canonical names are stored instead
of text or arbitrary scan codes. The user explicitly requests one key.
"""
MAX_SEQUENCE=20
DISPLAY_KEYS=("Enter","Double Enter","Tab","Down","Custom","None")

# Standard Windows keyboard scan set 1. Navigation keys have the extended bit;
# keypad digits/navigation are deliberately distinct and checked against Num Lock.
KEY_PLANS={
    "Escape":(0x01,False),"Minus":(0x0c,False),"Equals":(0x0d,False),
    "Backspace":(0x0e,False),"Tab":(0x0f,False),"Left bracket":(0x1a,False),
    "Right bracket":(0x1b,False),"Enter":(0x1c,False),"Semicolon":(0x27,False),
    "Apostrophe":(0x28,False),"Grave":(0x29,False),"Backslash":(0x2b,False),
    "Comma":(0x33,False),"Period":(0x34,False),"Slash":(0x35,False),"Space":(0x39,False),
    "Home":(0x47,True),"Up":(0x48,True),"Page Up":(0x49,True),"Left":(0x4b,True),
    "Right":(0x4d,True),"End":(0x4f,True),"Down":(0x50,True),"Page Down":(0x51,True),
    "Insert":(0x52,True),"Delete":(0x53,True),"NumPad Enter":(0x1c,True),
    "NumPad Divide":(0x35,True),"NumPad Multiply":(0x37,False),
    "NumPad Minus":(0x4a,False),"NumPad Plus":(0x4e,False),"NumPad Decimal":(0x53,False)
}
for chars,start in (("1234567890",0x02),("QWERTYUIOP",0x10),("ASDFGHJKL",0x1e),("ZXCVBNM",0x2c)):
    KEY_PLANS.update({key:(start+i,False) for i,key in enumerate(chars)})
KEY_PLANS.update({f"F{i}":(0x3a+i,False) for i in range(1,11)})
KEY_PLANS.update({"F11":(0x57,False),"F12":(0x58,False)})
_PAD_SCAN={"0":0x52,"1":0x4f,"2":0x50,"3":0x51,"4":0x4b,"5":0x4c,"6":0x4d,"7":0x47,"8":0x48,"9":0x49}
KEY_PLANS.update({f"NumPad {key}":(scan,False) for key,scan in _PAD_SCAN.items()})
_PAD_NAV={"Insert":"0","End":"1","Down":"2","Page Down":"3","Left":"4","Begin":"5","Right":"6","Home":"7","Up":"8","Page Up":"9"}
KEY_PLANS.update({f"NumPad {key}":(_PAD_SCAN[digit],False) for key,digit in _PAD_NAV.items()})
KEY_PLANS["NumPad Delete"]=(0x53,False)
NUMLOCK_ON={f"NumPad {x}" for x in _PAD_SCAN}|{"NumPad Decimal"}
NUMLOCK_OFF={f"NumPad {x}" for x in _PAD_NAV}|{"NumPad Delete"}

_ALIASES={
    "Return":"Enter","BackSpace":"Backspace","Prior":"Page Up","Next":"Page Down",
    "Page_Up":"Page Up","Page_Down":"Page Down","space":"Space","minus":"Minus",
    "equal":"Equals","bracketleft":"Left bracket","bracketright":"Right bracket",
    "semicolon":"Semicolon","apostrophe":"Apostrophe","grave":"Grave",
    "backslash":"Backslash","comma":"Comma","period":"Period","slash":"Slash",
    "KP_Enter":"NumPad Enter","KP_Divide":"NumPad Divide","KP_Multiply":"NumPad Multiply",
    "KP_Subtract":"NumPad Minus","KP_Add":"NumPad Plus","KP_Decimal":"NumPad Decimal",
    "KP_Insert":"NumPad Insert","KP_End":"NumPad End","KP_Down":"NumPad Down",
    "KP_Next":"NumPad Page Down","KP_Page_Down":"NumPad Page Down","KP_Left":"NumPad Left",
    "KP_Begin":"NumPad Begin","KP_Right":"NumPad Right","KP_Home":"NumPad Home",
    "KP_Up":"NumPad Up","KP_Prior":"NumPad Page Up","KP_Page_Up":"NumPad Page Up",
    "KP_Delete":"NumPad Delete"
}
_ALIASES.update({f"KP_{n}":f"NumPad {n}" for n in range(10)})
PRIMITIVE_KEYS=tuple(KEY_PLANS)

def validate_control_sequence(keys,hotkeys):
    if any(k in hotkeys for k in keys):
        raise ValueError("A custom sequence cannot contain the Start or Stop hotkey")

def capture_key(keysym,state,hotkeys):
    # Shift/Ctrl/Alt/Win combos are not recorded. Caps Lock / Num Lock don't count
    # as chords. Only the focused capture control gets this Tk key event.
    if int(state)&(0x1|0x4|0x8|0x40|0x20000):
        raise ValueError("Press one key without modifiers")
    key=_ALIASES.get(keysym,keysym.upper() if len(keysym)==1 and keysym.isascii() and keysym.isalpha() else keysym)
    if key not in KEY_PLANS:
        raise ValueError("Unsupported single key; choose a standard keyboard key")
    validate_control_sequence((key,),hotkeys)
    return key

class SingleKeyCapture:
    def __init__(self,sequence,hotkeys):
        self.sequence=list(sequence)
        self.hotkeys=tuple(hotkeys)
        self.armed=False
    def begin(self):
        if len(self.sequence)>=MAX_SEQUENCE:raise ValueError("Custom sequence is full")
        self.armed=True
    def cancel(self):
        self.armed=False
    def accept(self,keysym,state):
        if not self.armed:return None
        key=capture_key(keysym,state,self.hotkeys)
        self.sequence.append(key)
        self.armed=False
        return key

def physical_key_plan(key,numlock):
    if key=="None":return None
    if key in NUMLOCK_OFF and numlock:
        raise ValueError(f"{key} requires Num Lock OFF; change it and check the Start row before starting again")
    if key in NUMLOCK_ON and not numlock:
        raise ValueError(f"{key} requires Num Lock ON; change it and check the Start row before starting again")
    if key not in KEY_PLANS:raise ValueError("Unsupported single key; choose a standard keyboard key")
    return KEY_PLANS[key]
