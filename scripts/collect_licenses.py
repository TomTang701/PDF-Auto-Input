"""Copy installed wheel notices into build output (without deleting anything)."""
import importlib.metadata as md
from pathlib import Path
import shutil
import sys
root=Path(__file__).resolve().parents[1]
out=root/"licenses"/"build_runtime"
out.mkdir(parents=True,exist_ok=True)
for name in ("pypdfium2","Pillow","tkinterdnd2","pyinstaller"):
    d=md.distribution(name)
    for f in d.files or ():
        low=str(f).lower()
        if not any(tag in low for tag in ("license","copying","notice")): continue
        source=d.locate_file(f)
        if source.is_file() and ".." not in f.parts and not f.is_absolute():
            target=out/name/f
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(source,target)
for candidate in (Path(sys.base_prefix)/"LICENSE.txt",Path(sys.base_prefix)/"LICENSE"):
    if candidate.is_file():
        shutil.copy2(candidate,out/"Python-LICENSE.txt")
        break
print("Build notices:",out)
