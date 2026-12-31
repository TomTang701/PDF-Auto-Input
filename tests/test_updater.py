import hashlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from updater import Release, parse_release, download_release, replace_and_launch, REPO_URL
from workbench import Preferences

PAYLOAD=b"MZ"+b"test binary"*10
DIGEST=hashlib.sha256(PAYLOAD).hexdigest()

def metadata(tag="v0.7.1"):
    name=f"PDF_Auto_Input_{tag}_Windows_x64.exe"
    return {"tag_name":tag,"draft":False,"prerelease":False,"body":"Changes",
            "assets":[{"name":name,"state":"uploaded","size":len(PAYLOAD),
                       "digest":"sha256:"+DIGEST,"browser_download_url":f"{REPO_URL}/releases/download/{tag}/{name}"}]}

class Response(io.BytesIO):
    def geturl(self):return metadata()["assets"][0]["browser_download_url"]

class UpdateTests(unittest.TestCase):
    def test_numeric_versions(self):
        self.assertIsNotNone(parse_release(metadata("v0.10.0"),"0.7.0"))
        self.assertIsNone(parse_release(metadata("v0.6.9"),"0.7.0"))
        self.assertIsNone(parse_release(metadata("v0.7.0"),"0.7.0"))
    def test_invalid_releases(self):
        for mut in (lambda d:d.update(draft=True),lambda d:d.update(prerelease=True),
                    lambda d:d.update(tag_name="v0.7.1-beta"),
                    lambda d:d["assets"][0].update(browser_download_url="https://example.com/a.exe"),
                    lambda d:d["assets"][0].update(digest=None),
                    lambda d:d["assets"][0].update(size=0),
                    lambda d:d["assets"][0].update(name="PDF_Auto_Input.zip")):
            d=metadata();mut(d)
            self.assertIsNone(parse_release(d,"0.7.0"))
    def test_download_validates_size_digest_and_atomic_destination(self):
        release=parse_release(metadata(),"0.7.0")
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"new.exe"
            with patch("updater.open_url",return_value=Response(PAYLOAD)):
                download_release(release,path)
            self.assertEqual(path.read_bytes(),PAYLOAD)
            path.unlink()
            for data in (PAYLOAD[:-1],PAYLOAD[:-1]+b"x",PAYLOAD+b"x"):
                with patch("updater.open_url",return_value=Response(data)):
                    with self.assertRaises(ValueError):download_release(release,path)
                self.assertFalse(path.exists())
                self.assertEqual(list(Path(directory).iterdir()),[])
    def test_transaction_success(self):
        with tempfile.TemporaryDirectory() as directory:
            target=Path(directory)/"current.exe";target.write_bytes(b"old")
            stage=Path(directory)/"stage";stage.mkdir();(stage/"new.exe").write_bytes(PAYLOAD)
            self.assertTrue(replace_and_launch(target,stage,DIGEST,lambda p: p.read_bytes()==PAYLOAD))
            self.assertEqual(target.read_bytes(),PAYLOAD)
            self.assertFalse((stage/"backup.exe").exists())
    def test_transaction_rolls_back_failed_start(self):
        with tempfile.TemporaryDirectory() as directory:
            target=Path(directory)/"current.exe";target.write_bytes(b"old")
            stage=Path(directory)/"stage";stage.mkdir();(stage/"new.exe").write_bytes(PAYLOAD)
            self.assertFalse(replace_and_launch(target,stage,DIGEST,lambda p:False))
            self.assertEqual(target.read_bytes(),b"old")
    def test_tampered_stage_keeps_original(self):
        with tempfile.TemporaryDirectory() as directory:
            target=Path(directory)/"current.exe";target.write_bytes(b"old")
            stage=Path(directory)/"stage";stage.mkdir();(stage/"new.exe").write_bytes(b"tampered")
            with self.assertRaises(ValueError):replace_and_launch(target,stage,DIGEST,lambda p:True)
            self.assertEqual(target.read_bytes(),b"old")
    def test_preferences_migrate_and_persist(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"prefs.json"
            p=Preferences(path);self.assertIs(p.settings["check_updates"],True)
            p.set_settings({"check_updates":False,"skip_version":"v0.7.1"});p.save()
            p=Preferences(path)
            self.assertIs(p.settings["check_updates"],False)
            self.assertEqual(p.settings["skip_version"],"v0.7.1")
            p.set_settings({"skip_version":"garbage","check_updates":"false"})
            self.assertEqual(p.settings["skip_version"],"v0.7.1")
            self.assertIs(p.settings["check_updates"],False)

    def test_startup_check_failure_is_nonfatal(self):
        from update_ui import UpdateUI
        from app import Application,create_root
        import tkinter as tk
        import time
        try:root=create_root()
        except tk.TclError as exc:self.skipTest(str(exc))
        app=None
        try:
            with tempfile.TemporaryDirectory() as tmp:
                prefs=Preferences(Path(tmp)/"prefs.json")
                app=Application(root,prefs);root.update()
                with patch("update_ui.check_release",side_effect=OSError("offline")):
                    app.updates.startup()
                    deadline=time.monotonic()+3
                    while app.updates.checking and time.monotonic()<deadline:
                        root.update();time.sleep(.03)
                self.assertFalse(app.updates.checking)
                self.assertIsNone(app.updates.panel)
                self.assertEqual(app.updates.check_status,"Could not check for updates")
                app.updates.release=parse_release(metadata(),"0.7.0")
                app.updates.open(check=False)
                self.assertTrue(app.modal_busy)
                app.updates.skip()
                self.assertFalse(app.modal_busy)
                self.assertEqual(Preferences(prefs.path).settings["skip_version"],"v0.7.1")
                self.assertIsNone(app.updates.release)
                app.close();app=None
        finally:
            if app:app.close()

    @unittest.skipUnless(__import__("sys").platform=="win32","Windows executable launch required")
    def test_windows_invalid_exe_rolls_back(self):
        import subprocess
        with tempfile.TemporaryDirectory() as directory:
            target=Path(directory)/"current.exe";target.write_bytes(b"old")
            stage=Path(directory)/"stage";stage.mkdir();(stage/"new.exe").write_bytes(PAYLOAD)
            def launch(p):return subprocess.Popen([str(p)]).wait()==0
            self.assertFalse(replace_and_launch(target,stage,DIGEST,launch))
            self.assertEqual(target.read_bytes(),b"old")
