"""Windows CI screenshot of the real GUI using ONLY the bundled synthetic PDF."""
from pathlib import Path
import os
import sys
import time
from PIL import ImageGrab, ImageStat
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from app import Application,create_root,ZOOMS
from tests.make_sample import AMOUNTS

def main():
    if sys.platform!="win32":raise RuntimeError("Capture the packaged app's real Windows GUI on CI")
    root=create_root();app=None
    try:
        app=Application(root)
        # Fit inside the CI desktop. The screenshot captures only the app client.
        width=max(880,min(1280,root.winfo_screenwidth()-48))
        height=max(600,min(900,root.winfo_screenheight()-72))
        root.geometry(f"{width}x{height}+18+18")
        root.attributes("-topmost",True);root.lift();root.focus_force();root.update()
        assert app.open_pdf(ROOT/"samples/synthetic_statement.pdf")
        root.update()
        scale=min((app.canvas.winfo_width()-32)/app.view.width,(app.canvas.winfo_height()-32)/app.view.height)
        zoom=max((z for z in ZOOMS if z/100<=scale),default=50)
        app.set_zoom(zoom);root.update()
        rect=(420/612,50/792,560/612,650/792)
        app.selection_mode_var.set("Two-point smart")
        app._commit_smart(rect)
        assert app.selected_text.splitlines()==AMOUNTS
        assert len(app.canvas.find_withtag("smart-handle"))==8
        app.settings_canvas.yview_moveto(0)
        root.update();time.sleep(.25);root.update()
        x,y=root.winfo_rootx(),root.winfo_rooty()
        w,h=root.winfo_width(),root.winfo_height()
        shot=ImageGrab.grab(bbox=(x,y,x+w,y+h),all_screens=True).convert("RGB")
        assert shot.size==(w,h) and min(w,h)>=550
        assert max(ImageStat.Stat(shot).stddev)>10,"Screen capture is unexpectedly uniform"
        out=ROOT/"docs"/"PDF_Auto_Input_preview.png"
        shot.save(out,optimize=True)
        print(f"Saved real synthetic-data UI screenshot: {out.name} ({w}x{h})")
    finally:
        if app:app.close()
        else:root.destroy()
if __name__=="__main__":main()
