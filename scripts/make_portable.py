"""Assemble Windows x64 folder-portable distribution from verified upstream artifacts.
Run on Linux or Windows: python scripts/make_portable.py <python archive> <wheel directory>.
It does not execute Windows binaries.
"""
import argparse
import hashlib
import io
import shutil
import struct
import tarfile
from pathlib import Path
import zipfile

ROOT=Path(__file__).resolve().parents[1]
RUNTIME_SHA="51ce1061f62891598a63d3adefd55d4e6381ac82f2d2dbc7fe352511789831da"
# SHA-256 confirmed against the official PyPI release JSON for every wheel.
WHEELS={
    "pypdfium2-5.13.0-py3-none-win_amd64.whl":"47dcca2a8d507b5fd24f94c3c9d48fb379430f097bc20f01beff6c963ffbcedb",
    "pillow-13.0.0-cp312-cp312-win_amd64.whl":"ff3fe9eb621fbb9db4c4be33ab946f6bac5f98ab50ca8d3260503653656c961b",
    "tkinterdnd2-0.7.0-py3-none-any.whl":"f93d4f5ad439648ba1673f15db3e271cdd08f075c87f43553ffcdde4e634a717",
    "distlib-0.4.0-py2.py3-none-any.whl":"9659f7d87e46584a30b5780e43ac7a2143098441670ff0a49d5f9034c54a6c16",
}
MODULES=("app.py","pdf_extract.py","input_engine.py","win_input.py","workbench.py","i18n.py","key_actions.py","smart_selection.py","source_tracking.py","updater.py","update_ui.py","ui_layout.py","guide_ui.py","pdf_tools.py","update_notice.py")
def sha(path): return hashlib.file_digest(path.open("rb"),"sha256").hexdigest()
def pe_machine(path):
    data=path.read_bytes()
    if data[:2]!=b"MZ": raise ValueError(f"Not a PE file: {path}")
    off=struct.unpack_from("<I",data,0x3c)[0]
    if data[off:off+4]!=b"PE\0\0": raise ValueError(f"Bad PE header: {path}")
    return struct.unpack_from("<H",data,off+4)[0]
def assemble(archive,wheel_dir):
    if sha(archive)!=RUNTIME_SHA: raise ValueError("Python archive SHA-256 mismatch")
    # Create in a distinct staging directory, then publish to dist on success.
    staging=ROOT/"dist_staging"
    if staging.exists(): raise FileExistsError(f"Remove stale staging directory first: {staging}")
    staging.mkdir()
    try:
        with tarfile.open(archive,"r:gz") as tf:
            tf.extractall(staging,filter="data")
        runtime=staging/"python"
        pkg=runtime/"Lib"/"site-packages"
        wheel_manifest={}
        launcher=None
        licenses=staging/"licenses"
        licenses.mkdir()
        for filename in sorted(WHEELS):
            path=wheel_dir/filename
            wheel_manifest[filename]=sha(path)
            if wheel_manifest[filename]!=WHEELS[filename]: raise ValueError(f"Wheel SHA-256 mismatch: {filename}")
            with zipfile.ZipFile(path) as wheel:
                if wheel.testzip(): raise ValueError("Wheel CRC failure")
                if filename.startswith("distlib-"):
                    launcher=wheel.read("distlib/w64.exe")
                else:
                    if any(".data/" in name for name in wheel.namelist()): raise ValueError("Unexpected wheel data directory")
                    wheel.extractall(pkg)
                for name in wheel.namelist():
                    low=name.lower()
                    if name.endswith("/") or not any(x in low for x in ("license","copying","notice")): continue
                    if ".dist-info/" not in name and "license" not in Path(name).name.lower(): continue
                    dest=licenses/filename.split("-")[0]/name
                    dest.parent.mkdir(parents=True,exist_ok=True)
                    dest.write_bytes(wheel.read(name))
        shutil.copy2(runtime/"LICENSE.txt", licenses/"Python-LICENSE.txt")
        for notice in (ROOT/"licenses").glob("*.terms"): shutil.copy2(notice,licenses/notice.name)
        # Vendor package license notices from the original archive stay with the runtime.
        app=staging/"app"
        app.mkdir()
        for name in MODULES: shutil.copy2(ROOT/name,app/name)
        shutil.copytree(ROOT/"guide_assets",app/"guide_assets")
        boot = """import sys
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[0]).resolve().parent / 'app'))
try:
    from app import main
    main()
except Exception as exc:
    import ctypes
    ctypes.windll.user32.MessageBoxW(None, str(exc), 'PDF Auto Input - startup error', 0x10)
    raise
"""
        payload=io.BytesIO()
        with zipfile.ZipFile(payload,"w",zipfile.ZIP_DEFLATED) as z: z.writestr("__main__.py",boot)
        target=staging/"PDF_Auto_Input.exe"
        # Official distlib native launcher expands <launcher_dir> relative to itself.
        target.write_bytes(launcher+b'#!"<launcher_dir>\\python\\pythonw.exe" -I\r\n'+payload.getvalue())
        required=[target,runtime/"python.exe",runtime/"pythonw.exe",runtime/"python312.dll",runtime/"DLLs"/"_tkinter.pyd",pkg/"pypdfium2_raw"/"pdfium.dll"]
        required+=list((pkg/"PIL").glob("_imaging*.pyd"))[:1]
        assert all(pe_machine(p)==0x8664 for p in required)
        assert (runtime/"tcl"/"tcl8.6"/"init.tcl").is_file()
        assert (runtime/"tcl"/"tk8.6"/"tk.tcl").is_file()
        assert any((pkg/"tkinterdnd2"/"tkdnd"/"win-x64").glob("*.dll"))
        assert zipfile.ZipFile(target).testzip() is None
        (staging/"MANIFEST.txt").write_text(
            f"Portable folder, Windows x64; native launch not tested on Linux.\nPython archive SHA-256: {RUNTIME_SHA}\n"+
            "\n".join(f"{value}  {name}" for name,value in wheel_manifest.items())+
            f"\n{sha(target)}  PDF_Auto_Input.exe\n",encoding="utf-8")
        out=ROOT/"dist"
        if out.exists(): raise FileExistsError("dist already exists; rename it before assembly")
        staging.rename(out)
        print(out/"PDF_Auto_Input.exe")
    except Exception:
        shutil.rmtree(staging)
        raise
if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("archive",type=Path)
    parser.add_argument("wheel_dir",type=Path)
    args=parser.parse_args()
    assemble(args.archive,args.wheel_dir)
