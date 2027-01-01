"""Slow release gates for interaction sequences and real disposable Windows input."""
import os
import sys
import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
from reportlab.pdfgen import canvas as pdf_canvas
from app import Application,create_root,MARGIN
from workbench import Preferences
from tests.make_sample import AMOUNTS
ROOT=Path(__file__).resolve().parents[1]
NATIVE=sys.platform=="win32" and os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("PDF_AUTO_NATIVE_CI")=="1"

def pump(root,condition,seconds=3):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        root.update()
        if condition():return True
        time.sleep(.02)
    root.update()
    return bool(condition())

class ReleaseScenarios(unittest.TestCase):
    def run_app(self,tmp):
        try:root=create_root()
        except tk.TclError as exc:self.skipTest(str(exc))
        app=Application(root,Preferences(Path(tmp)/"prefs.json"))
        root.geometry("960x680+15+15");root.lift();root.focus_force();root.update()
        self.addCleanup(lambda: self.close_app(app))
        return root,app
    def close_app(self,app):
        if not app.closing:app.close()
    def test_search_cancel_document_change_and_settings_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root,app=self.run_app(tmp)
            path=Path(tmp)/"multi.pdf";pdf=pdf_canvas.Canvas(str(path),pagesize=(300,400))
            for i in range(3):
                pdf.drawString(35,280,"Matching transaction "+str(i));pdf.showPage()
            pdf.save()
            self.assertTrue(app.open_pdf(path));app.replace_text("Keep original")
            app.search.toggle();app.search.query.set("Matching");app.search.start()
            self.assertTrue(pump(root,lambda:not app.search.busy))
            self.assertEqual(len(app.search.results),3)
            self.assertEqual(app.index,0)
            app.search.next(1);self.assertEqual(app.index,1)
            app.search.next(1);self.assertEqual(app.index,2)
            app.search.next(-1);self.assertEqual(app.index,1)
            self.assertEqual(app.text_value(),"Keep original")
            app.search.query.set("not present");app.search.start()
            self.assertTrue(pump(root,lambda:not app.search.busy));self.assertEqual(len(app.search.results),0)
            app.search.query.set("Matching");app.search.start();app.search.hide()
            root.update();self.assertFalse(app.search.busy);self.assertFalse(app.canvas.find_withtag("search-match"))
            app.search.toggle();app.search.query.set("Matching");app.search.start()
            self.assertTrue(app.open_pdf(ROOT/"samples/synthetic_statement.pdf"))
            root.update();self.assertFalse(app.search.busy);self.assertEqual(app.search.query.get(),"")
            app.loupe_var.set(False);app.close()
            saved=Preferences(Path(tmp)/"prefs.json")
            self.assertFalse(saved.settings["auto_loupe"])
            self.assertNotIn("Matching",saved.path.read_text(encoding="utf-8"))

    def test_loupe_disable_matrix_and_alt_release(self):
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as tmp:
            root,app=self.run_app(tmp);self.assertTrue(app.open_pdf(ROOT/"samples/synthetic_statement.pdf"))
            def evt(x,y,state=0):return SimpleNamespace(x=x,y=y,state=state)
            def visible():return bool(app.canvas.find_withtag("loupe"))
            with patch("pdf_tools.alt_physically_down",return_value=False):
                for mode in ("Free rectangle","Two-point smart"):
                    for zoom,auto,expected in ((50,True,True),(100,True,True),(125,True,True),(200,True,True),(300,True,True),(50,False,False),(300,False,False)):
                        app.selection_mode_var.set(mode);app.set_zoom(zoom);app.loupe_var.set(auto)
                        app.smart_regions.clear();app._restore_smart_region();app._draw_selection()
                        app.canvas.xview_moveto(.2 if zoom>100 else 0);app.canvas.yview_moveto(.2 if zoom>100 else 0);root.update()
                        app.select_begin(evt(MARGIN+60,MARGIN+60))
                        app.select_move(evt(MARGIN+100,MARGIN+90,0x20008))
                        app.loupe.render_now();root.update()
                        self.assertEqual(visible(),expected,(mode,zoom,auto))
                        app.cancel_smart_gesture();root.update();self.assertFalse(visible())
            app.loupe_var.set(False)
            with patch("pdf_tools.alt_physically_down",return_value=True):
                app.loupe.motion(evt(MARGIN+70,MARGIN+70));app.loupe.render_now()
                self.assertTrue(visible())
            app.loupe.release();self.assertFalse(visible())
    @unittest.skipUnless(NATIVE,"Physical mouse and Alt tests run only on disposable Windows CI")
    def test_actual_windows_drag_alt_follows_and_disappears(self):
        import ctypes as C
        from ctypes import wintypes as W
        from pdf_tools import alt_physically_down
        u=C.WinDLL("user32",use_last_error=True)
        u.SetCursorPos.argtypes=[C.c_int,C.c_int];u.SetCursorPos.restype=W.BOOL
        u.GetCursorPos.argtypes=[C.POINTER(W.POINT)];u.GetCursorPos.restype=W.BOOL
        u.keybd_event.argtypes=[W.BYTE,W.BYTE,W.DWORD,C.c_size_t]
        u.mouse_event.argtypes=[W.DWORD,W.DWORD,W.DWORD,W.DWORD,C.c_size_t]
        u.GetKeyState.argtypes=[C.c_int];u.GetKeyState.restype=C.c_short
        saved_num=bool(u.GetKeyState(0x90)&1)
        saved=W.POINT();u.GetCursorPos(C.byref(saved))
        with tempfile.TemporaryDirectory() as tmp:
            root,app=self.run_app(tmp)
            root.attributes("-topmost",True);root.lift();root.focus_force();root.update()
            self.assertTrue(app.open_pdf(ROOT/"samples/synthetic_statement.pdf"));app.set_zoom(50);app.canvas.focus_force();root.update()
            def own():
                ident=app.keyboard.identity(app.keyboard.foreground())
                return ident is not None and ident[1]==os.getpid()
            self.assertTrue(pump(root,own),"No foreground synthetic app available")
            app.loupe_var.set(False)
            def move(x,y):
                self.assertTrue(own(),"Refuse mouse/key test outside synthetic app")
                self.assertTrue(u.SetCursorPos(app.canvas.winfo_rootx()+x,app.canvas.winfo_rooty()+y))
                root.update()
            def vis():return bool(app.canvas.find_withtag("loupe"))
            def numlock(value):
                if bool(u.GetKeyState(0x90)&1)!=value:
                    self.assertTrue(own())
                    u.keybd_event(0x90,0,1,0);u.keybd_event(0x90,0,3,0)
                    self.assertTrue(pump(root,lambda:bool(u.GetKeyState(0x90)&1)==value),"NumLock did not toggle")
            try:
                self.assertFalse(alt_physically_down())
                # Actual selection drag with the automatic option off.
                move(MARGIN+190,MARGIN+35);u.mouse_event(0x0002,0,0,0,0);root.update()
                move(MARGIN+246,MARGIN+90)
                self.assertTrue(pump(root,lambda:app.drag_start is not None))
                self.assertFalse(vis());u.mouse_event(0x0004,0,0,0,0);root.update()
                self.assertFalse(vis());self.assertIsNone(app.drag_start)
                # Manual Alt preview follows physical pointer even without Motion delivery.
                move(MARGIN+80,MARGIN+55);u.keybd_event(0x12,0,0,0)
                self.assertTrue(pump(root,lambda:alt_physically_down() and vis()),"Alt did not display magnifier")
                p1=app.loupe.request[2]
                move(MARGIN+190,MARGIN+110)
                self.assertTrue(pump(root,lambda:app.loupe.request is not None and app.loupe.request[2]!=p1 and vis()),"Magnifier remained at initial Alt position")
                p2=app.loupe.request[2];self.assertGreater(p2[0],p1[0]);self.assertGreater(p2[1],p1[1])
                u.keybd_event(0x12,0,2,0)
                self.assertTrue(pump(root,lambda:not alt_physically_down() and not vis()),"Alt release did not hide magnifier")
                move(MARGIN+220,MARGIN+140);self.assertFalse(vis())
                # Real two-point selection with automatic display enabled.
                app.selection_mode_var.set("Two-point smart");app.loupe_var.set(True);app.set_zoom(150)
                app.canvas.xview_moveto(.15);app.canvas.yview_moveto(.15);root.update()
                move(MARGIN+205,MARGIN+32);u.mouse_event(0x0002,0,0,0,0);u.mouse_event(0x0004,0,0,0,0);root.update()
                move(MARGIN+260,MARGIN+100)
                self.assertTrue(pump(root,vis),"Two-point loupe missing")
                u.mouse_event(0x0002,0,0,0,0);u.mouse_event(0x0004,0,0,0,0);root.update()
                self.assertTrue(pump(root,lambda:not vis() and app.smart_first is None),"Loupe remained after second click")
                # Click the actual checkbox (not just the Tk variable) and repeat on a
                # real Win32 pointer with different zoom/NumLock states.
                app.selection_mode_var.set("Free rectangle");root.update()
                check=app.loupe_check
                self.assertTrue(own() and check.winfo_ismapped())
                u.SetCursorPos(check.winfo_rootx()+check.winfo_width()//2,check.winfo_rooty()+check.winfo_height()//2)
                root.update();u.mouse_event(0x0002,0,0,0,0);u.mouse_event(0x0004,0,0,0,0);root.update()
                self.assertFalse(app.loupe_var.get(),"Real checkbox click did not disable automatic magnifier")
                for zoom,lock in ((50,False),(100,True),(150,True),(75,False),(300,False)):
                    numlock(lock);app.set_zoom(zoom);app.canvas.xview_moveto(0);app.canvas.yview_moveto(0);root.update()
                    move(MARGIN+60,MARGIN+45);u.mouse_event(0x0002,0,0,0,0);root.update()
                    move(MARGIN+105,MARGIN+75);root.update()
                    self.assertFalse(vis(),("automatic opt-out",zoom,lock))
                    u.mouse_event(0x0004,0,0,0,0);root.update()
                    move(MARGIN+60,MARGIN+50);u.keybd_event(0x12,0,0,0)
                    self.assertTrue(pump(root,lambda:alt_physically_down() and vis()),("manual start",zoom,lock))
                    for x,y in ((MARGIN+98,MARGIN+85),(MARGIN+135,MARGIN+115),(MARGIN+170,MARGIN+145)):
                        last=app.loupe.request[2];move(x,y)
                        self.assertTrue(pump(root,lambda:vis() and app.loupe.request is not None and app.loupe.request[2]!=last),("manual follow",zoom,lock))
                    u.keybd_event(0x12,0,2,0)
                    self.assertTrue(pump(root,lambda:not alt_physically_down() and not vis()),("manual release",zoom,lock))
                self.assertFalse(app.loupe_var.get())
            finally:
                u.keybd_event(0x12,0,2,0);u.mouse_event(0x0004,0,0,0,0)
                if bool(u.GetKeyState(0x90)&1)!=saved_num and own():
                    u.keybd_event(0x90,0,1,0);u.keybd_event(0x90,0,3,0);root.update()
                u.SetCursorPos(saved.x,saved.y)
                app.close()
