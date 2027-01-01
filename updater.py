"""Optional public Release check and verified standalone replacement."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlsplit
from urllib.request import Request, urlopen, build_opener, HTTPRedirectHandler

VERSION="0.9.5"
REPO_URL="https://github.com/TomTang701/PDF-Auto-Input"
API_URL="https://api.github.com/repos/TomTang701/PDF-Auto-Input/releases/latest"
STAGE_PREFIX=".pdf-auto-update-"
MAX_BYTES=150*1024*1024
VERSION_RE=re.compile(r"v?(0|[1-9][0-9]{0,5})\.(0|[1-9][0-9]{0,5})\.(0|[1-9][0-9]{0,5})\Z")
DIGEST_RE=re.compile(r"[a-f0-9]{64}\Z")

@dataclass(frozen=True)
class Release:
    tag: str
    notes: str
    url: str
    size: int
    digest: str

def version_tuple(value):
    match=VERSION_RE.fullmatch(value) if isinstance(value,str) else None
    return tuple(map(int,match.groups())) if match else None

def parse_release(data,current=VERSION):
    if not isinstance(data,dict) or data.get("draft") is not False or data.get("prerelease") is not False:return None
    tag=data.get("tag_name");ver=version_tuple(tag);local=version_tuple(current)
    if not ver or not local or ver<=local or not tag.startswith("v"):return None
    name=f"PDF_Auto_Input_{tag}_Windows_x64.exe"
    url=f"{REPO_URL}/releases/download/{tag}/{name}"
    assets=data.get("assets")
    if not isinstance(assets,list):return None
    matches=[a for a in assets if isinstance(a,dict) and a.get("name")==name]
    if len(matches)!=1:return None
    a=matches[0];size=a.get("size");digest=a.get("digest")
    if (a.get("state")!="uploaded" or a.get("browser_download_url")!=url or
        type(size) is not int or not 0<size<=MAX_BYTES or not isinstance(digest,str) or
        not digest.startswith("sha256:") or not DIGEST_RE.fullmatch(digest[7:])):return None
    notes=data.get("body")
    return Release(tag,notes[:5000] if isinstance(notes,str) else "",url,size,digest[7:])

NOTES_BLOCK=re.compile(r"<!--\s*pai:(en|zh)\s*-->\s*(.*?)\s*<!--\s*pai:end\s*-->",re.S)
def localized_notes(body,language):
    """Select publisher-authored language. Never translate or infer missing notes."""
    if not isinstance(body,str) or not body.strip():return "",False
    blocks={key:content.strip() for key,content in NOTES_BLOCK.findall(body) if content.strip()}
    available=language in blocks
    selected=blocks.get(language) or blocks.get("en") or blocks.get("zh") or body
    selected=re.sub(r"^#{1,6}\s+","",selected,flags=re.M)
    selected=re.sub(r"^[-*]\s+","• ",selected,flags=re.M)
    selected=re.sub(r"`([^`\n]+)`",r"\1",selected)
    return selected.strip(),available

def allowed_url(url):
    parts=urlsplit(url)
    return (parts.scheme=="https" and parts.hostname in ("api.github.com","github.com","release-assets.githubusercontent.com","objects.githubusercontent.com")
            and not parts.username and not parts.password and parts.port in (None,443))

class ReleaseRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if not allowed_url(newurl):raise ValueError("Untrusted release redirect")
        return super().redirect_request(req,fp,code,msg,headers,newurl)

def open_url(url):
    if not allowed_url(url):raise ValueError("Untrusted release URL")
    return build_opener(ReleaseRedirect()).open(Request(url,headers={"User-Agent":"PDF-Auto-Input/"+VERSION,"Accept":"application/vnd.github+json" if url==API_URL else "application/octet-stream"}),timeout=8)

def check_release():
    with open_url(API_URL) as response:
        data=response.read(1024*1024+1)
        if len(data)>1024*1024:raise ValueError("Release metadata too large")
        return parse_release(json.loads(data))

def sha256_file(path):
    with Path(path).open("rb") as file:return hashlib.file_digest(file,"sha256").hexdigest()

def download_release(release,destination,progress=lambda done,total:None):
    destination=Path(destination);partial=destination.with_suffix(".part")
    if destination.exists() or partial.exists():raise FileExistsError("Update destination already exists")
    digest=hashlib.sha256();count=0;deadline=time.monotonic()+180
    try:
        with open_url(release.url) as response,partial.open("xb") as file:
            while block:=response.read(64*1024):
                if time.monotonic()>deadline:raise TimeoutError("Update timed out")
                count+=len(block)
                if count>release.size:raise ValueError("Download is larger than expected")
                digest.update(block);file.write(block);progress(count,release.size)
            file.flush();os.fsync(file.fileno())
        if count!=release.size or digest.hexdigest()!=release.digest:raise ValueError("Update checksum or size mismatch")
        partial.replace(destination)
    finally:
        partial.unlink(missing_ok=True)

def standalone():
    return sys.platform=="win32" and bool(getattr(sys,"frozen",False)) and Path(getattr(sys,"_MEIPASS","")).name.startswith("_MEI")

def stage_release(release,progress):
    if not standalone():raise RuntimeError("Standalone EXE required")
    target=Path(sys.executable).resolve()
    stage=Path(tempfile.mkdtemp(prefix=STAGE_PREFIX,dir=target.parent))
    try:
        download_release(release,stage/"new.exe",progress)
        shutil.copy2(target,stage/"helper.exe")
    except BaseException:
        shutil.rmtree(stage,ignore_errors=True);raise
    return stage

def process_env():
    env=dict(os.environ)
    # PyInstaller 6: independent new onefile process, not a child sharing extraction.
    env["PYINSTALLER_RESET_ENVIRONMENT"]="1"
    return env

def launch_helper(stage,digest):
    stage=Path(stage)
    return subprocess.Popen([str(stage/"helper.exe"),"--apply-update",str(Path(sys.executable).resolve()),str(stage),digest,str(os.getpid())],
                            cwd=str(stage),env=process_env(),close_fds=True)

def retry_replace(source,target,seconds=20):
    end=time.monotonic()+seconds
    while True:
        try:os.replace(source,target);return
        except PermissionError:
            if time.monotonic()>=end:raise
            time.sleep(.15)

def replace_and_launch(target,stage,digest,launch):
    """Preserve recovery binary until the new UI signals readiness."""
    target=Path(target);stage=Path(stage);candidate=stage/"new.exe";backup=stage/"backup.exe"
    if not DIGEST_RE.fullmatch(digest) or sha256_file(candidate)!=digest:raise ValueError("Staged update checksum mismatch")
    if backup.exists():raise FileExistsError("Update backup already exists")
    retry_replace(target,backup)
    try:
        retry_replace(candidate,target)
        if not launch(target):raise RuntimeError("Updated program did not start")
    except Exception:
        # If the new process is still locked, the backup stays intact for recovery.
        retry_replace(backup,target)
        return False
    backup.unlink(missing_ok=True)
    return True

def valid_stage(stage,target):
    stage=Path(stage).resolve();target=Path(target).resolve()
    return stage.parent==target.parent and stage.name.startswith(STAGE_PREFIX) and target.suffix.lower()==".exe"

def wait_parent(pid):
    import ctypes as C
    from ctypes import wintypes as W
    k=C.WinDLL("kernel32",use_last_error=True)
    k.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD];k.OpenProcess.restype=W.HANDLE
    k.WaitForSingleObject.argtypes=[W.HANDLE,W.DWORD];k.WaitForSingleObject.restype=W.DWORD
    k.CloseHandle.argtypes=[W.HANDLE];k.CloseHandle.restype=W.BOOL
    handle=k.OpenProcess(0x00100000,False,pid)
    if not handle:
        if C.get_last_error()==87:return
        raise OSError("Could not wait for original program")
    try:
        if k.WaitForSingleObject(handle,45000)!=0:raise TimeoutError("Original program is still running")
    finally:k.CloseHandle(handle)

def notify_failure(text):
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(None,text,"PDF Auto Input — Update / 更新",0x10)
    except Exception:pass

def apply_update(target,stage,digest,pid):
    """Executed only by the staged independent copy after explicit approval."""
    target=Path(target).resolve();stage=Path(stage).resolve()
    if not standalone() or not valid_stage(stage,target) or Path(sys.executable).resolve()!=stage/"helper.exe":
        return 2
    ready=stage/"ready"
    def launch(path):
        p=subprocess.Popen([str(path),"--update-ready",str(stage)],cwd=str(path.parent),env=process_env(),close_fds=True)
        deadline=time.monotonic()+45
        while time.monotonic()<deadline:
            if ready.is_file() and p.poll() is None:return True
            if p.poll() is not None:return False
            time.sleep(.1)
        # Terminate only this child and wait before restoring. The onefile
        # bootloader may leave a child temporarily holding the file; retry.
        p.terminate()
        try:p.wait(timeout=10)
        except subprocess.TimeoutExpired:p.kill();p.wait(timeout=10)
        return False
    try:
        wait_parent(pid)
        if not replace_and_launch(target,stage,digest,launch):
            notify_failure("Update failed. The previous EXE was restored.\n更新失败，已恢复旧版本。")
            subprocess.Popen([str(target),"--update-cleanup",str(stage)],cwd=str(target.parent),env=process_env(),close_fds=True)
        (stage/"done").touch()
        return 0
    except Exception:
        # Never remove the backup or attempt to bypass access controls.
        notify_failure(f"Update could not finish. Keep the existing EXE and any backup in:\n{stage}\n更新未完成，请保留原程序及备份。")
        return 1

def acknowledge_start(stage):
    stage=Path(stage).resolve()
    if not standalone() or not valid_stage(stage,Path(sys.executable)):return False
    (stage/"ready").write_text(str(os.getpid()),encoding="ascii")
    return True

def cleanup_finished(stage):
    stage=Path(stage).resolve()
    if not valid_stage(stage,Path(sys.executable)) or not (stage/"done").is_file() or (stage/"backup.exe").exists():return False
    # Only known updater files, never follow a directory supplied by release data.
    try:
        for name in ("helper.exe","new.exe","new.part","ready","done"):(stage/name).unlink(missing_ok=True)
        stage.rmdir()
        return True
    except OSError:return False
