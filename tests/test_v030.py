import json
import tempfile
import unittest
from pathlib import Path
from input_engine import Controller,Config
from tests.test_input import FakeKeyboard
from workbench import Preferences

class RangeTests(unittest.TestCase):
    def run_input(self,text,**kw):
        keyboard=FakeKeyboard();controller=Controller(keyboard)
        cfg=Config(countdown=0,char_ms=0,line_ms=0,action_ms=0,**kw)
        controller.start(text,cfg,0,21)
        for i in range(500):controller.tick(i*.05)
        return keyboard,controller
    def test_inclusive_end_original_rows_ignore_blank(self):
        k,c=self.run_input("A\n\nB\nC\nD",start_line=2,end_line=4,ignore_blank=True,key="Enter",last_key=False)
        self.assertEqual(c.records,[(3,"B"),(4,"C")])
        self.assertEqual(k.events,[("char","B"),("key","Enter"),("char","C")])
    def test_invalid_end_before_start_or_past_data(self):
        for cfg in (Config(start_line=3,end_line=2),Config(end_line=4)):
            with self.assertRaises(ValueError):Controller(FakeKeyboard()).start("A\nB\nC",cfg,0,21)
    def test_zero_end_means_all(self):
        k,c=self.run_input("A\nB",end_line=0,key="None")
        self.assertEqual(k.events,[("char","A"),("char","B")])
    def test_saved_chain_longer_than_legacy_limit(self):
        seq=("Enter","Tab","Down","Enter","Tab","Enter")
        k,c=self.run_input("X",key="Custom",row_sequence=seq)
        self.assertEqual(k.events,[("char","X")]+[("key",v) for v in seq])
    def test_stop_mid_custom_sequence(self):
        k=FakeKeyboard();c=Controller(k)
        c.start("X",Config(key="Custom",row_sequence=("Enter","Tab","Down","Enter"),countdown=0,char_ms=0,action_ms=500),0,21)
        c.tick(0);c.tick(.01);c.tick(.02);c.stop()
        for x in range(20):c.tick(x)
        self.assertEqual(k.events,[("char","X"),("key","Enter")])
        self.assertEqual(c.state,"Stopped")

class PreferencesV030Tests(unittest.TestCase):
    def test_settings_template_roundtrip_and_no_material(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"prefs.json"
            p=Preferences(path)
            self.assertEqual(p.language,"en")
            p.language="zh"
            p.set_custom_sequence(("Enter","Tab","Down"),330)
            p.save_template("Statement",(0.2,0.1,0.4,0.8),(612,792),{"key":"Custom","char_ms":30,"line_ms":200,"action_ms":330,"row_sequence":["Enter","Tab","Down"]})
            p.save()
            content=json.loads(path.read_text())
            self.assertEqual(set(content),{"hotkeys","profiles","language","custom_sequence","custom_gap_ms","templates","settings"})
            q=Preferences(path);self.assertEqual(q.language,"zh")
            self.assertEqual(q.custom_sequence,("Enter","Tab","Down"))
            self.assertEqual(q.custom_gap_ms,330)
            self.assertEqual(q.templates["Statement"]["rect"],[0.2,0.1,0.4,0.8])
            self.assertNotIn("text",q.templates["Statement"])
            self.assertEqual(q.template_rect("Statement",(612,792)),(0.2,0.1,0.4,0.8))
            with self.assertRaises(ValueError):q.template_rect("Statement",(792,612))
    def test_invalid_rect_and_legacy_isolation(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"prefs.json"
            path.write_text(json.dumps({"hotkeys":["F4","F5","F6"],"language":"bad","custom_sequence":["F9"],"custom_gap_ms":-1,"templates":{"bad":{"rect":[0,0,2,1],"page_size":[612,792],"settings":{"key":"Enter","char_ms":30,"line_ms":200}}}}))
            p=Preferences(path)
            self.assertEqual(p.hotkeys,("F4","F6"))
            self.assertEqual(p.language,"en");self.assertEqual(p.custom_sequence,("Enter","Enter"))
            self.assertEqual(p.templates,{})
            with self.assertRaises(ValueError):p.save_template("Invalid",(0,0,2,1),(612,792),{"key":"Enter","char_ms":30,"line_ms":200})
            with self.assertRaises(ValueError):p.set_custom_sequence(("Enter","Alt+F4"),200)

class TranslationTests(unittest.TestCase):
    def test_language_canonical_mapping(self):
        from i18n import translate,choice_labels
        from input_engine import KEYS
        self.assertEqual(translate("en","Double Enter"),"Double Enter")
        self.assertEqual(translate("zh","Double Enter"),"双回车")
        self.assertEqual(translate("zh","End row exceeds total rows"),"结束行超过总行数")
        self.assertEqual(translate("zh","Selection: 24 rows • Review extracted values on the right"),"选区：24 行 • 请在右侧核对提取内容")
        self.assertEqual(translate("zh","synthetic.pdf • Drag over the text column"),"synthetic.pdf • 拖动框选文字列")
        labels=choice_labels("zh",KEYS)
        self.assertEqual(len(set(labels)),len(KEYS))
        self.assertEqual(KEYS[labels.index("双回车")],"Double Enter")
        self.assertEqual(translate("zh","$1,234.56"),"$1,234.56")
if __name__=="__main__":unittest.main()
