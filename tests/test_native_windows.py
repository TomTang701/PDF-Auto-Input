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

@unittest.skipUnless(ENABLED,"Native foreground injection is opt-in on disposable Windows CI")
class NativeWindows(unittest.TestCase):
    def setUp(self):
        from win_input import WindowsKeyboard
        self.keyboard=WindowsKeyboard()
        self.events=Queue()
        self.process=subprocess.Popen([sys.executable,"-u",str(Path(__file__).resolve()),"--receiver"],
            stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding="utf-8",errors="replace")
        self.addCleanup(self._cleanup)
        self.reader=threading.Thread(target=self._read,daemon=True)
        self.reader.start()
        ready=self._wait(lambda m:"ready" in m,8)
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

if __name__=="__main__":
    if "--receiver" in sys.argv:receiver()
    else:unittest.main()
