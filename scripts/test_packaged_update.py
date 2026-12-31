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
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from updater import VERSION
TAG="v"+VERSION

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

def visible_windows(pid=None):
    user=C.WinDLL("user32",use_last_error=True)
    callback=C.WINFUNCTYPE(W.BOOL,W.HWND,W.LPARAM)
    user.EnumWindows.argtypes=[callback,W.LPARAM];user.IsWindowVisible.argtypes=[W.HWND]
    user.GetWindowThreadProcessId.argtypes=[W.HWND,C.POINTER(W.DWORD)]
    user.GetWindowTextLengthW.argtypes=[W.HWND];user.GetWindowTextLengthW.restype=C.c_int
    user.GetWindowTextW.argtypes=[W.HWND,W.LPWSTR,C.c_int]
    found=[]
    @callback
    def visit(hwnd,_):
        owner=W.DWORD();user.GetWindowThreadProcessId(hwnd,C.byref(owner))
        if (pid is None or owner.value==pid) and user.IsWindowVisible(hwnd):
            n=user.GetWindowTextLengthW(hwnd);buf=C.create_unicode_buffer(n+1)
            if n:user.GetWindowTextW(hwnd,buf,n+1);found.append((owner.value,buf.value))
        return True
    user.EnumWindows(visit,0)
    return found

def main():
    exe=Path(sys.argv[1]).resolve()
    previous=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else exe
    lang=sys.argv[3] if len(sys.argv)>3 else "zh"
    assert lang in ("en","zh")
    notice_title="版本更新内容" if lang=="zh" else "What's new"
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
        prior={"language":lang,"hotkeys":["F6","F11"],"settings":{"char_ms":53,"line_ms":337,"check_updates":False,"advanced_open":True,"split_percent":45,"theme":"dark"}}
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
            deadline=time.monotonic()+12
            while time.monotonic()<deadline:
                if any(notice_title in title and TAG in title for _,title in visible_windows(pid)):break
                time.sleep(.1)
            else:raise AssertionError(("Localized post-update notice missing",visible_windows(pid)))
            print(f"Verified actual {lang} new-features popup after successful replacement",flush=True)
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
            assert saved["settings"]["last_notice_version"]==TAG,saved
            print("Verified previous release settings, dark theme, notice marker, and staging cleanup",flush=True)
            # Normal relaunch must not show the post-update notice again.
            shutil.copy2(exe,target)
            again=subprocess.Popen([str(target)],env=env)
            again_pid=None
            try:
                deadline=time.monotonic()+30
                while time.monotonic()<deadline:
                    found=[owner for owner,title in visible_windows() if title=="PDF Auto Input "+TAG]
                    if found:again_pid=found[0];break
                    time.sleep(.1)
                assert again_pid,"Normal relaunch GUI missing"
                time.sleep(2)
                assert not any(notice_title in title for _,title in visible_windows(again_pid)),visible_windows(again_pid)
                print("Verified normal relaunch does not repeat update notice",flush=True)
            finally:
                if again_pid:close_window(again_pid)
                try:again.wait(timeout=15)
                except subprocess.TimeoutExpired:again.kill();again.wait()
        finally:
            if helper.poll() is None:helper.kill();helper.wait()
            if pid:close_window(pid)
if __name__=="__main__":main()
