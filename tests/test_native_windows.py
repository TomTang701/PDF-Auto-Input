"""Native Win32 integration tests, opt-in ONLY in a disposable Windows CI runner.

All injected events target a unique synthetic Tk window in a separate process.
Never run on a desktop containing real financial work.
"""
import ctypes as C
from ctypes import wintypes as W
import json
import os
from pathlib import Path
from queue import Queue, Empty
import subprocess
import sys
import threading
import time
import unittest

ENABLED=sys.platform=="win32" and os.environ.get("PDF_AUTO_NATIVE_CI")=="1"

def receiver():
    import tkinter as tk
    u=C.WinDLL("user32",use_last_error=True)
    u.GetAncestor.argtypes=[W.HWND,W.UINT];u.GetAncestor.restype=W.HWND
    root=tk.Tk()
    root.title(f"PDF Auto Input synthetic native probe {os.getpid()}")
    root.geometry("520x300+40+40")
    root.attributes("-topmost",True)
    text=tk.Text(root)
    text.pack(fill="both",expand=True)
    root.update()
    hwnd=int(u.GetAncestor(text.winfo_id(),2))
    def focus():
        root.lift();text.focus_force()
    focus()
    print(json.dumps({"ready":hwnd,"pid":os.getpid()}),flush=True)
    def key(event):
        print(json.dumps({"key":event.keysym,"char":event.char},ensure_ascii=True),flush=True)
    text.bind("<KeyPress>",key,add="+")
    last=None
    def snapshot():
        nonlocal last
        current=text.get("1.0","end-1c")
        if current!=last:
            print(json.dumps({"text":current},ensure_ascii=True),flush=True)
            last=current
        root.after(40,snapshot)
    root.after(40,snapshot)
    root.mainloop()

def receiver_focus():
    """Dedicated native Win32 EDIT children: Tk can share a native focus handle."""
    u=C.WinDLL("user32",use_last_error=True);k=C.WinDLL("kernel32",use_last_error=True)
    proc_t=C.WINFUNCTYPE(C.c_ssize_t,W.HWND,W.UINT,W.WPARAM,W.LPARAM)
    u.DefWindowProcW.argtypes=[W.HWND,W.UINT,W.WPARAM,W.LPARAM];u.DefWindowProcW.restype=C.c_ssize_t
    @proc_t
    def window_proc(hwnd,msg,wparam,lparam):
        return u.DefWindowProcW(hwnd,msg,wparam,lparam)
    class WNDCLASS(C.Structure):
        _fields_=[("style",W.UINT),("lpfnWndProc",proc_t),("cbClsExtra",C.c_int),
                  ("cbWndExtra",C.c_int),("hInstance",W.HINSTANCE),("hIcon",W.HANDLE),
                  ("hCursor",W.HANDLE),("hbrBackground",W.HANDLE),("lpszMenuName",W.LPCWSTR),
                  ("lpszClassName",W.LPCWSTR)]
    k.GetModuleHandleW.argtypes=[W.LPCWSTR];k.GetModuleHandleW.restype=W.HMODULE
    instance=k.GetModuleHandleW(None);name=f"PAI_Focus_{os.getpid()}"
    wc=WNDCLASS(lpfnWndProc=window_proc,hInstance=instance,hbrBackground=W.HANDLE(6),lpszClassName=name)
    u.RegisterClassW.argtypes=[C.POINTER(WNDCLASS)];u.RegisterClassW.restype=W.ATOM
    assert u.RegisterClassW(C.byref(wc)),C.get_last_error()
    u.CreateWindowExW.argtypes=[W.DWORD,W.LPCWSTR,W.LPCWSTR,W.DWORD,C.c_int,C.c_int,C.c_int,C.c_int,
                                W.HWND,W.HMENU,W.HINSTANCE,W.LPVOID]
    u.CreateWindowExW.restype=W.HWND
    parent=u.CreateWindowExW(0,name,"PDF Auto Input disposable native focus probe",0x10CF0000,
                             40,40,540,300,None,None,instance,None)
    first=u.CreateWindowExW(0,"EDIT","",0x50810080,20,20,450,40,parent,None,instance,None)
    second=u.CreateWindowExW(0,"EDIT","",0x50810080,20,85,450,40,parent,None,instance,None)
    assert parent and first and second and first!=second,C.get_last_error()
    u.SetForegroundWindow.argtypes=[W.HWND];u.SetFocus.argtypes=[W.HWND];u.SetFocus.restype=W.HWND
    u.GetFocus.restype=W.HWND
    u.GetWindowTextW.argtypes=[W.HWND,W.LPWSTR,C.c_int];u.GetWindowTextW.restype=C.c_int
    u.PeekMessageW.argtypes=[C.POINTER(W.MSG),W.HWND,W.UINT,W.UINT,W.UINT];u.PeekMessageW.restype=W.BOOL
    u.TranslateMessage.argtypes=[C.POINTER(W.MSG)];u.DispatchMessageW.argtypes=[C.POINTER(W.MSG)]
    u.DispatchMessageW.restype=C.c_ssize_t
    u.SetForegroundWindow(parent);u.SetFocus(first)
    print(json.dumps({"ready":int(parent),"pid":os.getpid(),"first":int(first),"second":int(second)}),flush=True)
    def read(hwnd):
        buf=C.create_unicode_buffer(256);u.GetWindowTextW(hwnd,buf,256);return buf.value
    msg=W.MSG();switched=False;last=None
    while True:
        while u.PeekMessageW(C.byref(msg),None,0,0,1):
            if msg.message==0x12:return
            u.TranslateMessage(C.byref(msg));u.DispatchMessageW(C.byref(msg))
        a,b=read(first),read(second)
        if a=="A" and not switched:
            u.SetFocus(second);switched=True
        state=(a,b,int(u.GetFocus() or 0))
        if state!=last:
            print(json.dumps({"text":a,"other":b,"focus_hwnd":state[2]}),flush=True);last=state
        time.sleep(.01)

@unittest.skipUnless(ENABLED,"Native foreground injection is opt-in on disposable Windows CI")
class NativeWindows(unittest.TestCase):
    def setUp(self):
        from win_input import WindowsKeyboard
        self.keyboard=WindowsKeyboard()
        self.events=Queue()
        arg="--receiver-focus" if self._testMethodName=="test_native_same_window_child_focus_guard" else "--receiver"
        self.process=subprocess.Popen([sys.executable,"-u",str(Path(__file__).resolve()),arg],
            stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding="utf-8",errors="replace")
        self.addCleanup(self._cleanup)
        self.reader=threading.Thread(target=self._read,daemon=True)
        self.reader.start()
        ready=self._wait(lambda m:"ready" in m,8)
        self.ready=ready
        self.hwnd=ready["ready"];self.identity=self.keyboard.identity(self.hwnd)
        self.assertIsNotNone(self.identity)
        self.assertEqual(self.identity[1],self.process.pid)
        deadline=time.monotonic()+3
        while time.monotonic()<deadline and not self._focused():time.sleep(.03)
        if not self._focused():
            self.skipTest("CI runner has no controllable foreground desktop for the synthetic target")
    def _read(self):
        for line in self.process.stdout:
            try:self.events.put(json.loads(line))
            except (ValueError,TypeError):pass
    def _cleanup(self):
        if self.process.poll() is None:
            self.process.terminate()
            try:self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:self.process.kill();self.process.wait()
        if self.process.stdout:self.process.stdout.close()
        if self.process.stderr:self.process.stderr.close()
    def _focused(self):
        return self.keyboard.foreground()==self.hwnd and self.keyboard.identity(self.hwnd)==self.identity
    def _safe(self):
        if not self._focused():
            self.skipTest("Synthetic CI target lost foreground; no further keys injected")
    def _wait(self,predicate,timeout=5):
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            try:m=self.events.get(timeout=min(.1,max(.001,deadline-time.monotonic())))
            except Empty:
                if self.process.poll() is not None:break
                continue
            if predicate(m):return m
        self.fail("Timed out waiting for synthetic target event")
    def test_native_same_window_child_focus_guard(self):
        from input_engine import Controller,Config
        self._safe()
        c=Controller(self.keyboard)
        now=time.monotonic()
        original=self.keyboard.focus_identity(self.hwnd)
        self.assertTrue(original and original[1]==self.ready["first"])
        c.start("ABC",Config(key="None",countdown=0,char_ms=1000),now,self.hwnd,expected_focus=original)
        c.tick(now);c.tick(now+.01)
        result=self._wait(lambda m:m.get("text")=="A" and m.get("focus_hwnd")==self.ready["second"])
        self.assertEqual(result["other"],"")
        self._safe();self.assertEqual(self.keyboard.focus_identity(self.hwnd)[1],self.ready["second"])
        c.tick(time.monotonic())
        self.assertEqual(c.state,"Stopped")
        c.tick(time.monotonic()+5)
        self.assertEqual(c.row_marks(),((),None,1))
        self.assertEqual(c.char_index,1)
    def test_native_text_double_enter_and_order(self):
        from input_engine import Controller,Config
        self._safe()
        controller=Controller(self.keyboard)
        cfg=Config(key="Double Enter",char_ms=12,line_ms=20,action_ms=40,countdown=0)
        controller.start("A12\nB34",cfg,time.monotonic(),self.hwnd)
        deadline=time.monotonic()+8
        while controller.active and time.monotonic()<deadline:
            self._safe()
            controller.tick(time.monotonic())
            if controller.state=="Stopped":
                self.fail(f"Native controlled input stopped unexpectedly: {controller.message}")
            time.sleep(.005)
        self.assertEqual(controller.state,"Completed")
        self._wait(lambda m:m.get("text")=="A12\n\nB34\n\n",5)
    def test_native_custom_sequence_and_bounded_row(self):
        from input_engine import Controller,Config
        self._safe()
        c=Controller(self.keyboard)
        seq=("Enter","Tab","Enter","Tab","Down","Enter")
        cfg=Config(key="Custom",row_sequence=seq,start_line=2,end_line=2,char_ms=12,line_ms=20,action_ms=30,countdown=0)
        c.start("A\nB\nC",cfg,time.monotonic(),self.hwnd)
        deadline=time.monotonic()+8
        while c.active and time.monotonic()<deadline:
            self._safe();c.tick(time.monotonic());time.sleep(.005)
        self.assertEqual(c.state,"Completed")
        self.assertEqual(c.records,[(2,"B")])
        self._wait(lambda m:m.get("char")=="B",5)
        # Tk on Windows may report an additional VK_PACKET ("??") KeyPress
        # for Unicode input. It is not one of the physical row-action keys.
        keys=[]
        deadline=time.monotonic()+5
        while len(keys)<len(seq) and time.monotonic()<deadline:
            event=self._wait(lambda m:"key" in m,max(.01,deadline-time.monotonic()))
            if event["key"]=="??":
                self.assertIn(event.get("char"),("","B"))
                continue
            keys.append(event["key"])
        self.assertEqual(keys,["Return","Tab","Return","Tab","Down","Return"])
        # Verify real target content, not only the controller's internal records.
        snapshot=self._wait(lambda m:"text" in m,5)["text"]
        self.assertEqual("".join(ch for ch in snapshot if ch.isalnum()),"B")

    def test_native_expanded_single_keys(self):
        from input_engine import Controller,Config
        self._safe()
        seq=("Space","B","Backspace","Right","F9","Enter")
        c=Controller(self.keyboard)
        c.start("X",Config(key="Custom",row_sequence=seq,countdown=0,char_ms=12,action_ms=40,line_ms=20),time.monotonic(),self.hwnd)
        deadline=time.monotonic()+8
        while c.active and time.monotonic()<deadline:
            self._safe();c.tick(time.monotonic());time.sleep(.005)
        self.assertEqual(c.state,"Completed")
        self._wait(lambda m:m.get("char")=="X",5)
        keys=[]
        deadline=time.monotonic()+5
        while len(keys)<len(seq) and time.monotonic()<deadline:
            event=self._wait(lambda m:"key" in m,max(.01,deadline-time.monotonic()))
            if event["key"]=="??":continue
            keys.append(event["key"].lower())
        self.assertEqual(keys,["space","b","backspace","right","f9","return"])
        self._wait(lambda m:m.get("text")=="X \n",5)

    def test_native_registered_hotkeys(self):
        from win_input import Hotkeys
        q=Queue()
        hooks=Hotkeys(q)
        self.addCleanup(hooks.close)
        if hooks.errors:
            self.skipTest("CI global test hotkeys unavailable: "+"; ".join(hooks.errors))
        for ident,scan in ((8,0x42),(10,0x44)):
            self._safe()
            self.keyboard._send([(scan,0x0008)]) # F8/F10, only into identified synthetic target
            try:got,foreground=q.get(timeout=3)
            except Empty:self.fail(f"Registered global hotkey F{ident} did not dispatch on controlled desktop")
            self.assertEqual((got,foreground),(ident,self.hwnd))
        # F9 remains an ordinary key for the destination application, not a global pause shortcut.
        self._safe();self.keyboard._send([(0x43,0x0008)])
        self._wait(lambda m:m.get("key")=="F9",3)
        self.assertTrue(q.empty())



    def test_native_f8_starts_second_completed_run(self):
        from input_engine import Controller,Config
        from win_input import Hotkeys
        from app import Application
        from types import SimpleNamespace
        q=Queue();hooks=Hotkeys(q);self.addCleanup(hooks.close)
        if hooks.errors:self.skipTest("CI global test hotkeys unavailable: "+"; ".join(hooks.errors))
        controller=Controller(self.keyboard)
        cfg=Config(key="Enter",char_ms=12,line_ms=20,countdown=0)
        stub=SimpleNamespace(engine=controller,keyboard=self.keyboard,modal_busy=False,
            _start=lambda target:controller.start("R",cfg,time.monotonic(),target))
        for expected in ("R\n","R\nR\n"):
            self._safe()
            self.keyboard._send([(0x42,0x0008)])
            try:key,foreground=q.get(timeout=3)
            except Empty:self.fail("Global Start hotkey did not dispatch")
            self.assertEqual((key,foreground),(8,self.hwnd))
            Application._handle_hotkey(stub,key,foreground)
            until=time.monotonic()+5
            while controller.active and time.monotonic()<until:
                self._safe()
                controller.tick(time.monotonic())
                time.sleep(.005)
            self.assertEqual(controller.state,"Completed")
            self._wait(lambda m:m.get("text")==expected,5)

    def test_native_double_start_hint_mouse_reset_and_opt_out(self):
        """Real F8/F10, mouse movement and an actual external text target."""
        from app import create_root
        from tests import fresh_app
        from win_input import U
        root=create_root();app=None
        try:
            app=fresh_app(root);root.withdraw();root.update()
            U.SetForegroundWindow(self.hwnd)
            def pump_until(predicate,seconds=5):
                until=time.monotonic()+seconds
                while time.monotonic()<until:
                    root.update()
                    if predicate():return
                    time.sleep(.01)
                self.fail("Timed out: "+app.engine.state+" "+app.engine.message)
            pump_until(self._focused)
            expected=self.keyboard.focus_identity(self.hwnd)
            self.assertIsNotNone(expected);self.assertTrue(expected[1])
            self.assertTrue(app._can_inject())
            self.assertTrue(app.date_confirm_var.get())
            self.assertTrue(app.auto_date_var.get())
            app.replace_text("X");app.count_var.set("0")
            app.char_var.set("0");app.delay_var.set("0")
            U.GetWindowRect.argtypes=[W.HWND,C.POINTER(W.RECT)];U.GetWindowRect.restype=W.BOOL
            U.SetCursorPos.argtypes=[C.c_int,C.c_int];U.SetCursorPos.restype=W.BOOL
            rect=W.RECT();self.assertTrue(U.GetWindowRect(self.hwnd,C.byref(rect)))
            x=(rect.left+rect.right)//2;y=(rect.top+rect.bottom)//2
            self.assertTrue(U.SetCursorPos(x,y))
            def physical(scan):
                self._safe();self.keyboard._send([(scan,0x0008)])
            def check_focus():
                self.assertEqual(self.keyboard.foreground(),self.hwnd)
                self.assertEqual(self.keyboard.focus_identity(self.hwnd),expected)
            def armed():
                return app.start_confirmation.pending is not None and app.date_prompt_panel is not None
            physical(0x42);pump_until(armed);check_focus()
            labels=[w.cget("text") for w in app.date_prompt_panel.winfo_children()[0].winfo_children()]
            self.assertEqual(labels,["Single Enter","F8 again to start · Move mouse to cancel"])
            self.assertFalse(app.engine.active)
            # Moving away and returning cannot revive a prior confirmation.
            self.assertTrue(U.SetCursorPos(x+8,y));pump_until(lambda:not armed())
            self.assertTrue(U.SetCursorPos(x,y));physical(0x42);pump_until(armed)
            self.assertFalse(app.engine.active);check_focus()
            physical(0x42);pump_until(lambda:app.engine.state=="Completed")
            check_focus();self.assertFalse(armed())
            self._wait(lambda m:m.get("text")=="X\n",5)
            # A fresh batch requires two presses again; F10 cancels first.
            physical(0x42);pump_until(armed);physical(0x44)
            pump_until(lambda:not armed());self.assertFalse(app.engine.active);check_focus()
            # Double Enter label + exact input after two fresh presses.
            app.key_var.set("Double Enter");app._manual_row_action()
            physical(0x42);pump_until(armed);check_focus()
            physical(0x42)
            pump_until(lambda:app.engine.state=="Completed" and app.engine.config.key=="Double Enter")
            self._wait(lambda m:m.get("text")=="X\nX\n\n",5)
            # Turning the independent switch off reverts to one press.
            app.date_confirm_var.set(False);app.key_var.set("Enter");app._manual_row_action()
            physical(0x42)
            pump_until(lambda:app.engine.state=="Completed" and app.engine.config.key=="Enter")
            check_focus();self.assertFalse(armed())
            self._wait(lambda m:m.get("text")=="X\nX\n\nX\n",5)
        finally:
            if app:app.close()
            else:root.destroy()

if __name__=="__main__":
    if "--receiver-focus" in sys.argv:receiver_focus()
    elif "--receiver" in sys.argv:receiver()
    else:unittest.main()
