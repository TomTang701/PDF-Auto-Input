"""Capture real feature UI on a disposable, interactive Windows CI desktop.

Only bundled synthetic PDFs, temporary preferences and a uniquely identified
synthetic keyboard target are used. Nothing from a user's desktop is captured.
"""
from pathlib import Path
import ctypes as C
from ctypes import wintypes as W
import os
import sys
import tempfile
import time
import tkinter as tk
from tkinter import ttk
from unittest.mock import patch
from PIL import ImageGrab, ImageStat
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from app import Application,create_root,ZOOMS
from workbench import Preferences
from tests.make_sample import AMOUNTS

OUT=ROOT/'docs'/'feature_previews'

def sample_update_tag():
    from updater import VERSION,version_tuple
    major,minor,patch=version_tuple(VERSION)
    return f"v{major}.{minor}.{patch+1}"

def screenshot(widget,name):
    widget.update_idletasks();widget.update()
    time.sleep(.18);widget.update()
    x,y=widget.winfo_rootx(),widget.winfo_rooty()
    w,h=widget.winfo_width(),widget.winfo_height()
    shot=ImageGrab.grab(bbox=(x,y,x+w,y+h),all_screens=True).convert('RGB')
    assert shot.size==(w,h) and w>=220 and h>=100,name
    assert max(ImageStat.Stat(shot).stddev)>8,name
    shot.save(OUT/name,optimize=True)
    print(f'Captured {name}: {w}x{h}',flush=True)

def descend(widget):
    for w in widget.winfo_children():
        yield w
        yield from descend(w)

def modal_capture(root,operation,find,name,ready=lambda w:True,prepare=lambda w:None,finish=lambda w:w.destroy()):
    """Wait for a real application modal, capture it, then dismiss or apply it."""
    errors=[];done=False;timer=None;deadline=time.monotonic()+8
    def poll():
        nonlocal done,timer
        timer=None;w=find()
        if w is None or not w.winfo_ismapped() or not ready(w):
            if time.monotonic()<deadline:timer=root.after(80,poll);return
            errors.append(RuntimeError(f'Modal not ready for {name}'))
            for child in root.winfo_children():
                if isinstance(child,tk.Toplevel) or str(child).endswith(('.number_generator','.date_year')):child.destroy()
            return
        try:
            if isinstance(w,tk.Toplevel):
                w.update_idletasks();width,height=w.winfo_width(),w.winfo_height()
                x=max(0,(root.winfo_screenwidth()-width)//2);y=max(0,(root.winfo_screenheight()-height)//2)
                w.geometry(f'+{x}+{y}');w.lift();w.focus_force()
            prepare(w);screenshot(w,name);done=True;finish(w)
        except BaseException as exc:
            errors.append(exc)
            if w.winfo_exists():w.destroy()
    timer=root.after(80,poll)
    try:operation()
    finally:
        if timer is not None:root.after_cancel(timer)
    if errors:raise errors[0]
    assert done,f'No screenshot captured for {name}'

def by_title(root,title):
    return next((w for w in root.winfo_children() if isinstance(w,tk.Toplevel) and w.title()==title),None)

def capture_prompt(app,root,name="start-confirmation.png"):
    from tests.test_native_windows import NativeWindows
    from win_input import U
    test=NativeWindows('test_native_double_start_hint_mouse_reset_and_opt_out')
    root.attributes('-topmost',False);root.withdraw();root.update()
    try:
        test.setUp();U.SetForegroundWindow(test.hwnd)
        deadline=time.monotonic()+5
        while time.monotonic()<deadline and not test._focused():root.update();time.sleep(.02)
        assert test._focused(),'Synthetic focus failed'
        app.replace_text('2026-01-01\n2026-01-02');app._reset_row_action();app._update_lines()
        assert app.key_var.get()=='Double Enter'
        U.GetWindowRect.argtypes=[W.HWND,C.POINTER(W.RECT)];U.GetWindowRect.restype=W.BOOL
        U.SetCursorPos.argtypes=[C.c_int,C.c_int];U.SetCursorPos.restype=W.BOOL
        rect=W.RECT();assert U.GetWindowRect(test.hwnd,C.byref(rect))
        assert U.SetCursorPos(rect.left+90,rect.top+90)
        before=test.keyboard.focus_identity(test.hwnd)
        assert before and before[1]
        test._safe();test.keyboard._send([(0x42,0x0008)]) # F8, ONLY synthetic target
        deadline=time.monotonic()+5
        while time.monotonic()<deadline:
            root.update()
            if app.start_confirmation.pending is not None and app.date_prompt_panel is not None:break
            time.sleep(.01)
        assert app.date_prompt_panel is not None and not app.engine.active
        assert test.keyboard.foreground()==test.hwnd and test.keyboard.focus_identity(test.hwnd)==before
        root.update();time.sleep(.15);root.update()
        assert app.date_prompt_panel is not None and not app.engine.active
        # Capture the actual nonactivating popup and its synthetic test window.
        # GetWindowRect includes invisible resize borders on Windows; clip to visible frame.
        visible=W.RECT()
        dwm=C.WinDLL('dwmapi',use_last_error=True)
        dwm.DwmGetWindowAttribute.argtypes=[W.HWND,W.DWORD,C.c_void_p,W.DWORD]
        dwm.DwmGetWindowAttribute.restype=C.c_long
        if dwm.DwmGetWindowAttribute(test.hwnd,9,C.byref(visible),C.sizeof(visible))!=0:
            client=W.RECT();origin=W.POINT(0,0)
            U.GetClientRect.argtypes=[W.HWND,C.POINTER(W.RECT)];U.GetClientRect.restype=W.BOOL
            U.ClientToScreen.argtypes=[W.HWND,C.POINTER(W.POINT)];U.ClientToScreen.restype=W.BOOL
            assert U.GetClientRect(test.hwnd,C.byref(client)) and U.ClientToScreen(test.hwnd,C.byref(origin))
            visible.left=origin.x;visible.top=origin.y;visible.right=origin.x+client.right;visible.bottom=origin.y+client.bottom
        shot=ImageGrab.grab(bbox=(visible.left,visible.top,visible.right,visible.bottom),all_screens=True).convert('RGB')
        assert max(ImageStat.Stat(shot).stddev)>8
        shot.save(OUT/name,optimize=True)
        print(f'Captured {name}: {shot.size}',flush=True)
        app._cancel_date_prompt()
    finally:
        app._cancel_date_prompt()
        if hasattr(test,'process'):test._cleanup()

def main():
    if sys.platform!='win32' or os.environ.get('GITHUB_ACTIONS')!='true' or os.environ.get('PDF_AUTO_NATIVE_CI')!='1':
        raise RuntimeError('Only disposable Windows CI is supported for these feature screenshots')
    OUT.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        root=create_root();app=None
        try:
            app=Application(root,Preferences(Path(tmp)/'prefs.json'))
            width=max(880,min(1280,root.winfo_screenwidth()-48));height=max(600,min(900,root.winfo_screenheight()-72))
            root.geometry(f'{width}x{height}+18+18');root.attributes('-topmost',True);root.lift();root.focus_force();root.update()
            assert app.open_pdf(ROOT/'samples'/'synthetic_statement.pdf');root.update()
            scale=min((app.canvas.winfo_width()-32)/app.view.width,(app.canvas.winfo_height()-32)/app.view.height)
            app.set_zoom(max((z for z in ZOOMS if z/100<=scale),default=50));root.update()
            app.selection_mode_var.set('Two-point smart');app._commit_smart((420/612,50/792,560/612,650/792))
            assert app.selected_text.splitlines()==AMOUNTS
            assert app.locate_source_row(4)
            screenshot(root,'source-location.png')
            modal_capture(root,app.open_review,lambda:by_title(root,'Review input rows — read only'),'explicit-review.png')
            def numeric_panel():return next((w for w in root.winfo_children() if str(w).endswith('.number_generator')),None)
            def numeric_values(w):
                for name,value in (('initial_value','1001'),('step_value','1'),('row_count','5')):
                    entry=w.nametowidget(name);entry.delete(0,'end');entry.insert(0,value)
            modal_capture(root,app.generate_numbers,numeric_panel,'number-generator.png',prepare=numeric_values,finish=lambda w:w.nametowidget('generate').invoke())
            assert app.text_value()=='1001\n1002\n1003\n1004\n1005'
            app.replace_text('\n'.join(AMOUNTS));app.key_var.set('Custom');app.sequence_var.set('Enter, Tab, Down');app.action_var.set('200')
            modal_capture(root,app.edit_sequence,lambda:by_title(root,'Edit custom sequence'),'custom-sequence.png')
            app.key_var.set('Enter');app.append_var.set(False)
            def batch_ready(w):
                return any(isinstance(child,ttk.Button) and child.cget('text')=='Apply selected pages' and str(child.cget('state'))=='normal' for child in descend(w))
            with patch('app.simpledialog.askstring',return_value='1-2'):
                modal_capture(root,app.batch_apply,lambda:by_title(root,'Batch capture — review before applying'),'batch-preview.png',ready=batch_ready)
            from updater import Release
            app.updates.release=Release(sample_update_tag(),"<!-- pai:en -->\nExample update preview (synthetic release).\n• Improvements and fixes.\n<!-- pai:end -->\n<!-- pai:zh -->\n示例更新说明（模拟版本）。\n• 功能改进与修复。\n<!-- pai:end -->", "", 123, "0"*64)
            with patch("update_ui.standalone",return_value=True):
                app.updates.open(check=False)
                screenshot(app.updates.panel,"software-update.png")
                app.updates.close();app.updates.release=None;app.updates.refresh()
            # Actual compact layout, advanced disclosure and Chinese translation.
            app.open_pdf(ROOT/'samples'/'synthetic_statement.pdf')
            app.set_zoom(50);app.selection_mode_var.set('Two-point smart')
            app._commit_smart((420/612,50/792,560/612,650/792))
            root.geometry('880x600+18+18');root.update()
            screenshot(root,'compact-window.png')
            root.geometry(f'{width}x{height}+18+18');root.update()
            app.advanced_btn.invoke();root.update();screenshot(root,'advanced-settings.png')
            app.advanced_btn.invoke();root.geometry('880x600+18+18');root.update();app.language_var.set('简体中文');app._change_language();root.update()
            screenshot(root,'chinese-window.png')
            app.language_var.set('English');app._change_language()
            # Identical synthetic PDF, selection and extracted values across all palettes.
            root.geometry(f'{width}x{height}+18+18');root.update()
            for idx,name in ((1,"dark"),(2,"xp"),(3,"aero")):
                app.theme_box.current(idx);app._change_theme();root.update()
                assert app.text_value().splitlines()==AMOUNTS
                screenshot(root,f'theme-{name}.png')
                if name=="dark":
                    modal_capture(root,app.open_review,lambda:by_title(root,'Review input rows — read only'),'theme-dark-review.png')
            app.theme_box.current(0);app._change_theme();root.update()
            capture_prompt(app,root)
            root.deiconify();root.attributes("-topmost",True);root.lift();root.focus_force();root.update()
            app.selection_mode_var.set("Free rectangle");app.loupe_var.set(False);app.set_zoom(125);root.update()
            app.canvas.xview_moveto(0);app.canvas.yview_moveto(0);root.update()
            g=next(g for g in app.view.glyphs if g.text=="E")
            from types import SimpleNamespace
            def edge_point(x,y):
                return SimpleNamespace(x=app.margin+x*app.image_size[0]/app.view.width-app.canvas.canvasx(0),
                    y=app.margin+y*app.image_size[1]/app.view.height-app.canvas.canvasy(0))
            a,b=edge_point(g.x0+.65*(g.x1-g.x0),45),edge_point(310,70)
            app.select_begin(a);app.select_move(b);app.select_end(b);root.update()
            assert app.text_value()=="xample transaction 01",app.text_value()
            assert app.pdf_status_label.cget("style")=="EdgeWarning.TLabel"
            assert app.engine.message=="Ready",app.engine.message
            screenshot(root,"selection-edge-en.png")
            app.language_var.set("简体中文");app._change_language();root.update()
            assert "检查选区边缘" in app.pdf_status.get()
            screenshot(root,"selection-edge-zh.png")
        finally:
            if app:app.close()
            else:root.destroy()
if __name__=='__main__':main()
