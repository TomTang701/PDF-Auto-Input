import unittest
from types import SimpleNamespace
from unittest.mock import Mock
from tests.test_input import FakeKeyboard
from input_engine import Controller,Config
from app import Application
from workbench import validate_hotkeys,Preferences
from pathlib import Path
from tempfile import TemporaryDirectory

class StartStopTests(unittest.TestCase):
    def setUp(self):
        self.k=FakeKeyboard();self.c=Controller(self.k)
        self.cfg=Config(countdown=0,char_ms=0,line_ms=0,key="None")
    def tick(self,now=0):
        for i in range(50):self.c.tick(now+i*.05)
    def test_repeat_completed_run_with_f8(self):
        self.c.start("AB",self.cfg,0,21);self.tick()
        self.assertEqual(self.c.state,"Completed")
        # Explicit F8 after completion starts new replay without a dialog.
        stub=SimpleNamespace(engine=self.c,keyboard=self.k,modal_busy=False,_start=Mock())
        Application._handle_hotkey(stub,8,21)
        stub._start.assert_called_once_with(21)
        self.c.start("AB",self.cfg,3,21);self.tick(3)
        self.assertEqual(self.k.events,[("char","A"),("char","B")]*2)
    def test_click_start_after_complete_has_no_modal(self):
        self.c.start("A",self.cfg,0,21);self.tick()
        stub=SimpleNamespace(engine=self.c,_start=Mock())
        Application.start_button(stub)
        stub._start.assert_called_once_with()
    def test_stop_is_terminal_and_f8_can_start_again(self):
        self.c.start("AB",self.cfg,0,21);self.c.tick(0);self.c.tick(.01);self.c.stop(.02)
        self.tick(1)
        self.assertEqual(self.k.events,[("char","A")])
        self.assertEqual(self.c.state,"Stopped")
        self.c.start("AB",self.cfg,3,21);self.tick(3)
        self.assertEqual(self.k.events,[("char","A"),("char","A"),("char","B")])
    def test_foreground_loss_stops_irreversibly_until_new_start(self):
        self.c.start("AB",self.cfg,0,21);self.c.tick(0);self.c.tick(.01)
        self.k.focus=22;self.c.tick(.02);self.assertEqual(self.c.state,"Stopped")
        self.k.focus=21;self.tick(1)
        self.assertEqual(self.k.events,[("char","A")])
    def test_manual_wait_is_not_pause(self):
        cfg=Config(countdown=0,char_ms=0,line_ms=0,key="Enter",mode="Manual")
        self.c.start("A\nB",cfg,0,21);self.tick()
        self.assertEqual(self.c.state,"Waiting")
        self.assertEqual(self.k.events,[("char","A"),("key","Enter")])
        self.c.next_manual(3);self.tick(3)
        self.assertEqual(self.c.state,"Completed")
        self.assertEqual(self.k.events,[("char","A"),("key","Enter"),("char","B"),("key","Enter")])
    def test_two_hotkeys_and_legacy_migration(self):
        self.assertEqual(validate_hotkeys(("F8","F10")),("F8","F10"))
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/"prefs.json"
            p.write_text('{"hotkeys":["F4","F5","F6"],"profiles":{}}')
            self.assertEqual(Preferences(p).hotkeys,("F4","F6"))
