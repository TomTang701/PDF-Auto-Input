"""Windows keyboard adapter. All injected text uses SendInput; clipboard is not used."""
import sys
import ctypes as C
from ctypes import wintypes as W
import threading
from queue import Queue
from key_actions import physical_key_plan

def unicode_plan(ch):
    encoded=ch.encode("utf-16-le")
    return [int.from_bytes(encoded[i:i+2],"little") for i in range(0,len(encoded),2)]

def key_plan(key,numlock):
    return physical_key_plan(key,numlock)

def popup_position(pointer,size,area):
    """Place next to pointer, flipping at the work-area edge."""
    x,y=pointer; width,height=size; left,top,right,bottom=area
    x=x+8 if x+8+width<=right else x-width
    y=y+8 if y+8+height<=bottom else y-height
    return max(left,min(x,right-width)),max(top,min(y,bottom-height))

if sys.platform=="win32":
    U=C.WinDLL("user32",use_last_error=True)
    K=C.WinDLL("kernel32",use_last_error=True)
    class KEYBDINPUT(C.Structure):
        _fields_=[("wVk",W.WORD),("wScan",W.WORD),("dwFlags",W.DWORD),("time",W.DWORD),("dwExtraInfo",C.c_size_t)]
    class MOUSEINPUT(C.Structure):
        _fields_=[("dx",W.LONG),("dy",W.LONG),("mouseData",W.DWORD),("dwFlags",W.DWORD),("time",W.DWORD),("dwExtraInfo",C.c_size_t)]
    class HARDWAREINPUT(C.Structure):
        _fields_=[("uMsg",W.DWORD),("wParamL",W.WORD),("wParamH",W.WORD)]
    class INPUT_UNION(C.Union):
        _fields_=[("ki",KEYBDINPUT),("mi",MOUSEINPUT),("hi",HARDWAREINPUT)]
    class INPUT(C.Structure):
        _anonymous_=("u",)
        _fields_=[("type",W.DWORD),("u",INPUT_UNION)]
    U.SendInput.argtypes=[W.UINT,C.POINTER(INPUT),C.c_int]
    U.SendInput.restype=W.UINT
    U.GetForegroundWindow.restype=W.HWND
    U.GetWindowThreadProcessId.argtypes=[W.HWND,C.POINTER(W.DWORD)]
    U.GetWindowThreadProcessId.restype=W.DWORD
    U.IsWindow.argtypes=[W.HWND]; U.IsWindow.restype=W.BOOL
    U.GetKeyState.argtypes=[C.c_int]; U.GetKeyState.restype=C.c_short
    U.GetAsyncKeyState.argtypes=[C.c_int]; U.GetAsyncKeyState.restype=C.c_short
    U.RegisterHotKey.argtypes=[W.HWND,C.c_int,W.UINT,W.UINT]; U.RegisterHotKey.restype=W.BOOL
    U.UnregisterHotKey.argtypes=[W.HWND,C.c_int]; U.UnregisterHotKey.restype=W.BOOL
    U.GetMessageW.argtypes=[C.POINTER(W.MSG),W.HWND,W.UINT,W.UINT]; U.GetMessageW.restype=C.c_int
    U.PeekMessageW.argtypes=[C.POINTER(W.MSG),W.HWND,W.UINT,W.UINT,W.UINT]; U.PeekMessageW.restype=W.BOOL
    U.PostThreadMessageW.argtypes=[W.DWORD,W.UINT,W.WPARAM,W.LPARAM]; U.PostThreadMessageW.restype=W.BOOL
    U.SetForegroundWindow.argtypes=[W.HWND]; U.SetForegroundWindow.restype=W.BOOL
    U.GetAncestor.argtypes=[W.HWND,W.UINT]; U.GetAncestor.restype=W.HWND
    U.GetWindowLongPtrW.argtypes=[W.HWND,C.c_int]; U.GetWindowLongPtrW.restype=C.c_ssize_t
    U.SetWindowLongPtrW.argtypes=[W.HWND,C.c_int,C.c_ssize_t]; U.SetWindowLongPtrW.restype=C.c_ssize_t
    U.SetWindowPos.argtypes=[W.HWND,W.HWND,C.c_int,C.c_int,C.c_int,C.c_int,W.UINT]
    U.SetWindowPos.restype=W.BOOL
    U.GetCursorPos.argtypes=[C.POINTER(W.POINT)]; U.GetCursorPos.restype=W.BOOL
    U.MonitorFromPoint.argtypes=[W.POINT,W.DWORD]; U.MonitorFromPoint.restype=W.HANDLE
    class MONITORINFO(C.Structure):
        _fields_=[("cbSize",W.DWORD),("rcMonitor",W.RECT),("rcWork",W.RECT),("dwFlags",W.DWORD)]
    U.GetMonitorInfoW.argtypes=[W.HANDLE,C.POINTER(MONITORINFO)]; U.GetMonitorInfoW.restype=W.BOOL
    class GUITHREADINFO(C.Structure):
        _fields_=[("cbSize",W.DWORD),("flags",W.DWORD),("hwndActive",W.HWND),("hwndFocus",W.HWND),
                  ("hwndCapture",W.HWND),("hwndMenuOwner",W.HWND),("hwndMoveSize",W.HWND),("hwndCaret",W.HWND),("rcCaret",W.RECT)]
    U.GetGUIThreadInfo.argtypes=[W.DWORD,C.POINTER(GUITHREADINFO)]; U.GetGUIThreadInfo.restype=W.BOOL
    K.GetCurrentThreadId.restype=W.DWORD
    K.GetCurrentProcessId.restype=W.DWORD

    class WindowsKeyboard:
        def __init__(self):
            self.pid=K.GetCurrentProcessId()
        def foreground(self): return U.GetForegroundWindow()
        def identity(self,hwnd):
            if not hwnd or not U.IsWindow(hwnd):return None
            pid=W.DWORD()
            thread=U.GetWindowThreadProcessId(hwnd,C.byref(pid))
            return (hwnd,pid.value,int(thread)) if thread and pid.value else None
        def is_target(self, hwnd):
            identity=self.identity(hwnd)
            return bool(identity and identity[1]!=self.pid)
        def focus_identity(self,hwnd):
            identity=self.identity(hwnd)
            if not identity:return None
            info=GUITHREADINFO(cbSize=C.sizeof(GUITHREADINFO))
            if not U.GetGUIThreadInfo(identity[2],C.byref(info)):return None
            return identity,info.hwndFocus
        def restore_target(self,expected):
            """Fail closed rather than attempt to restore an unknown app's internal cell."""
            if not expected:return False
            identity,focus=expected
            target=identity[0]
            return bool(focus and self.foreground()==target and self.focus_identity(target)==expected)
        def cursor_position(self):
            point=W.POINT()
            if not U.GetCursorPos(C.byref(point)):return None
            return point.x,point.y
        def show_mouse_popup(self,window):
            point=W.POINT()
            if not U.GetCursorPos(C.byref(point)):raise RuntimeError("Cannot locate mouse")
            monitor=U.MonitorFromPoint(point,2)
            info=MONITORINFO(cbSize=C.sizeof(MONITORINFO))
            if not U.GetMonitorInfoW(monitor,C.byref(info)):raise RuntimeError("Cannot locate monitor")
            area=info.rcWork
            window.update_idletasks()
            width,height=window.winfo_reqwidth(),window.winfo_reqheight()
            x,y=popup_position((point.x,point.y),(width,height),(area.left,area.top,area.right,area.bottom))
            # Style the actual top-level HWND: mouse clicks must not activate it.
            handle=U.GetAncestor(window.winfo_id(),2) or window.winfo_id()
            style=U.GetWindowLongPtrW(handle,-20)
            U.SetWindowLongPtrW(handle,-20,style|0x08000000|0x80)
            window.deiconify()
            window.update_idletasks()
            handle=U.GetAncestor(window.winfo_id(),2) or window.winfo_id()
            style=U.GetWindowLongPtrW(handle,-20)
            U.SetWindowLongPtrW(handle,-20,style|0x08000000|0x80)
            if not U.SetWindowPos(handle,W.HWND(-1),x,y,width,height,0x0010|0x0040|0x0020):
                raise RuntimeError("Cannot position start prompt")
        def _send(self,units):
            # A held modifier may change the meaning of an injected key. Do not release user's keys.
            if any(U.GetAsyncKeyState(v)&0x8000 for v in (0x10,0x11,0x12,0x5b,0x5c)):
                raise RuntimeError("Release Shift/Ctrl/Alt/Win, then check the Start row before starting again")
            events=[]
            for scan,flags in units:
                for up in (0,2):
                    ev=INPUT(type=1)
                    ev.ki=KEYBDINPUT(0,scan,flags|up,0,0)
                    events.append(ev)
            if not events: return
            arr=(INPUT*len(events))(*events)
            sent=U.SendInput(len(arr),arr,C.sizeof(INPUT))
            if sent!=len(arr):
                # If a key-down was accepted without its up, release it to avoid a stuck key.
                if sent % 2 and sent < len(events):
                    release=(INPUT*1)(events[sent])
                    U.SendInput(1,release,C.sizeof(INPUT))
                if sent:
                    raise InterruptedError("Partial Windows input; check the target text before restarting")
                raise RuntimeError("Windows rejected input; check permissions/target, then check the Start row before starting again")
        def send_char(self,ch):
            self._send([(u,0x0004) for u in unicode_plan(ch)])
        def send_key(self,key):
            plan=key_plan(key,bool(U.GetKeyState(0x90)&1))
            if plan:
                scan,extended=plan
                self._send([(scan,0x0008|(0x0001 if extended else 0))])

    class Hotkeys:
        def __init__(self,queue: Queue,keys=("F8","F10")):
            self.queue=queue
            self.keys=tuple(keys)
            self.stop_ready=False
            self.ready=threading.Event()
            self.thread_id=None
            self.errors=[]
            self.thread=threading.Thread(target=self._run,name="Global hotkeys",daemon=True)
            self.thread.start()
            if not self.ready.wait(3): self.errors.append("Stop hotkey unavailable (initialization timed out)")
        def _run(self):
            msg=W.MSG()
            self.thread_id=K.GetCurrentThreadId()
            U.PeekMessageW(C.byref(msg),None,0,0,0)
            registered=[]
            try:
                for ident,key in zip((8,10),self.keys):
                    vk=0x70+int(key[1:])-1
                    if U.RegisterHotKey(None,ident,0x4000,vk): registered.append(ident)
                    else: self.errors.append(f"{key} unavailable (already registered?)")
                self.stop_ready=10 in registered
                self.ready.set()
                while True:
                    result=U.GetMessageW(C.byref(msg),None,0,0)
                    if result<=0: break
                    if msg.message==0x0312:
                        self.queue.put((int(msg.wParam),U.GetForegroundWindow()))
            finally:
                self.stop_ready=False
                for ident in registered: U.UnregisterHotKey(None,ident)
                self.ready.set()
        def close(self):
            if self.thread_id and self.thread.is_alive():
                U.PostThreadMessageW(self.thread_id,0x0012,0,0)
                self.thread.join(2)
else:
    class WindowsKeyboard:
        def foreground(self): return None
        def is_target(self,hwnd): return False
        def send_char(self,ch): raise RuntimeError("Keyboard injection is Windows-only")
        def send_key(self,key): raise RuntimeError("Keyboard injection is Windows-only")
    class Hotkeys:
        errors=["Global hotkeys are Windows-only"]
        stop_ready=False
        def __init__(self,queue,keys=("F8","F10")): pass
        def close(self): pass
