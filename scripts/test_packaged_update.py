"""Exercise the actual copied onefile helper and new GUI on disposable Windows CI."""
from pathlib import Path
import ctypes as C
from ctypes import wintypes as W
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

def close_window(pid):
    user=C.WinDLL("user32",use_last_error=True)
    callback=C.WINFUNCTYPE(W.BOOL,W.HWND,W.LPARAM)
    user.IsWindowVisible.argtypes=[W.HWND];user.IsWindowVisible.restype=W.BOOL
    user.EnumWindows.argtypes=[callback,W.LPARAM];user.EnumWindows.restype=W.BOOL
    user.GetWindowThreadProcessId.argtypes=[W.HWND,C.POINTER(W.DWORD)]
    user.PostMessageW.argtypes=[W.HWND,W.UINT,W.WPARAM,W.LPARAM]
    @callback
    def visit(hwnd,_):
        owner=W.DWORD();user.GetWindowThreadProcessId(hwnd,C.byref(owner))
        if owner.value==pid and user.IsWindowVisible(hwnd):user.PostMessageW(hwnd,0x10,0,0)
        return True
    user.EnumWindows(visit,0)

def main():
    exe=Path(sys.argv[1]).resolve()
    previous=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else exe
    assert sys.platform=="win32" and os.environ.get("GITHUB_ACTIONS")=="true"
    with tempfile.TemporaryDirectory(prefix="PDF Auto Input integration ") as temp:
        root=Path(temp);stage=root/".pdf-auto-update-ci";stage.mkdir()
        target=root/"PDF Auto Input original.exe"
        shutil.copy2(previous,target)
        shutil.copy2(previous,stage/"helper.exe");shutil.copy2(exe,stage/"new.exe")
        digest=hashlib.sha256(exe.read_bytes()).hexdigest()
        parent=subprocess.Popen([sys.executable,"-c","pass"]);parent.wait()
        env=dict(os.environ,LOCALAPPDATA=str(root/"preferences"),PYINSTALLER_RESET_ENVIRONMENT="1")
        prefs=Path(env["LOCALAPPDATA"])/"PDF Auto Input"/"preferences.json"
        prefs.parent.mkdir(parents=True)
        prior={"language":"zh","hotkeys":["F6","F11"],"settings":{"char_ms":53,"line_ms":337,"check_updates":False,"advanced_open":True,"split_percent":45,"theme":"dark"}}
        prefs.write_text(json.dumps(prior),encoding="utf-8")
        helper=subprocess.Popen([str(stage/"helper.exe"),"--apply-update",str(target),str(stage),digest,str(parent.pid)],env=env)
        pid=None;deadline=time.monotonic()+90
        try:
            while time.monotonic()<deadline:
                marker=stage/"ready"
                if marker.exists():
                    try:pid=int(marker.read_text())
                    except (OSError,ValueError):pass
                if helper.poll() is not None and pid:break
                time.sleep(.05)
            assert helper.poll()==0,"Packaged updater helper failed"
            assert pid,"Replacement GUI never acknowledged startup"
            assert hashlib.sha256(target.read_bytes()).hexdigest()==digest,"Replacement binary mismatch"
            assert not (stage/"backup.exe").exists(),"Backup not retired after successful startup"
            print("Packaged standalone update replaced the target and new GUI acknowledged startup",flush=True)
            # Let the GUI retire the helper after the old bootloader releases it.
            deadline=time.monotonic()+15
            while stage.exists() and time.monotonic()<deadline:time.sleep(.1)
            assert not stage.exists(),"Staged updater directory was not cleaned"
            close_window(pid)
            # Wait for new GUI and bootloader file handles to release.
            deadline=time.monotonic()+15
            while time.monotonic()<deadline:
                try:target.unlink();break
                except PermissionError:time.sleep(.2)
            assert not target.exists(),"Updated GUI did not close"
            saved=json.loads(prefs.read_text(encoding="utf-8"))
            assert saved["language"]==prior["language"],saved
            assert saved["hotkeys"]==prior["hotkeys"],saved
            assert all(saved["settings"][k]==v for k,v in prior["settings"].items()),saved
            assert saved["settings"]["theme"]=="dark",saved
            print("Verified v0.8.1 settings and dark theme retained, and temporary staging cleaned",flush=True)
        finally:
            if helper.poll() is None:helper.kill();helper.wait()
            if pid:close_window(pid)
if __name__=="__main__":main()
