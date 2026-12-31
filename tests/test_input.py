import unittest
from input_engine import Controller, Config, prepare_lines
from win_input import key_plan, unicode_plan

class FakeKeyboard:
    def __init__(self):
        self.focus=21
        self.events=[]
        self.fail=False
    def foreground(self): return self.focus
    def is_target(self,h): return h in (21,22)
    def send_char(self,ch):
        if self.fail: raise RuntimeError("blocked")
        self.events.append(("char",ch))
    def send_key(self,key): self.events.append(("key",key))

class InputTests(unittest.TestCase):
    def setUp(self):
        self.k=FakeKeyboard()
        self.c=Controller(self.k)
    def run_ticks(self,start=0,n=100,dt=.05):
        for i in range(n): self.c.tick(start+i*dt)
    def setup_run(self, text, **kw):
        self.c.start(text,Config(countdown=0,char_ms=0,line_ms=0,**kw),0,21)
    def test_preserve_and_prepare_lines(self):
        self.assertEqual(prepare_lines(" $1,000.00 \n\n-2.00\n",False,False),[" $1,000.00 ","","-2.00",""])
        self.assertEqual(prepare_lines(" a\n \n\tb\t",True,True),["a","b"])
    def test_auto_order_and_final_key(self):
        self.setup_run("1\n-2",key="Down",last_key=False)
        self.run_ticks()
        self.assertEqual(self.k.events,[("char","1"),("key","Down"),("char","-"),("char","2")])
        self.assertEqual(self.c.state,"Completed")
    def test_manual_wait_and_f8(self):
        self.setup_run("1\n2",mode="Manual",key="Tab")
        self.run_ticks()
        self.assertEqual(self.c.state,"Waiting")
        self.assertEqual(self.k.events,[("char","1"),("key","Tab")])
        self.c.next_manual(5)
        self.run_ticks(5)
        self.assertEqual(self.k.events,[("char","1"),("key","Tab"),("char","2"),("key","Tab")])
        self.assertEqual(self.c.state,"Completed")
    def test_stop_does_not_resume_partial_row(self):
        self.setup_run("ABC",key="None")
        self.c.tick(0);self.c.tick(.01);self.c.stop(.02)
        events=list(self.k.events);self.run_ticks(.03)
        self.assertEqual(self.k.events,events)
        self.assertEqual(self.c.state,"Stopped")
        self.setup_run("ABC",key="None");self.run_ticks()
        self.assertEqual(self.k.events,events+[("char",x) for x in "ABC"])
    def test_switch_window_terminates_run(self):
        self.setup_run("12",key="Enter")
        self.c.tick(0);self.c.tick(.01);self.k.focus=22
        self.run_ticks(.02)
        self.assertEqual(self.c.state,"Stopped")
        events=list(self.k.events)
        self.k.focus=21;self.run_ticks(12)
        self.assertEqual(self.k.events,events)
        self.assertEqual(self.c.char_index,1)
    def test_stop_during_delay(self):
        self.c.start("12",Config(countdown=0,char_ms=1000,line_ms=5000),0,21)
        self.c.tick(0); self.c.tick(.01)
        self.c.stop()
        events=list(self.k.events)
        self.run_ticks(100)
        self.assertEqual(self.c.state,"Stopped")
        self.assertEqual(events,self.k.events)
    def test_confirmed_control_change_stops_before_first_input(self):
        self.k.control=101
        self.k.focus_identity=lambda hwnd: (hwnd,self.k.control)
        self.c.start("X",Config(countdown=1,char_ms=0,line_ms=0),0,21,expected_focus=(21,101))
        self.c.tick(.25);self.k.control=102
        self.c.tick(.5);self.run_ticks(2)
        self.assertEqual(self.c.state,"Stopped")
        self.assertEqual(self.k.events,[])
    def test_confirmed_control_guard_survives_pre_row_delay(self):
        self.k.control=101
        self.k.focus_identity=lambda hwnd: (hwnd,self.k.control)
        self.c.start("X",Config(countdown=0,pre_ms=500),0,21,expected_focus=(21,101))
        self.c.tick(0);self.c.tick(.01)
        self.k.control=102;self.c.tick(.15)
        self.assertEqual(self.c.state,"Stopped")
        self.assertEqual(self.k.events,[])
    def test_confirmed_control_guard_stops_mid_text_in_same_window(self):
        self.k.control=101
        self.k.focus_identity=lambda hwnd:(hwnd,self.k.control)
        self.c.start("XY",Config(countdown=0,char_ms=0,line_ms=0,key="Tab"),0,21,expected_focus=(21,101))
        self.c.tick(0);self.c.tick(.01);self.k.control=102;self.c.tick(.02)
        self.run_ticks(.03)
        self.assertEqual(self.c.state,"Stopped")
        self.assertEqual(self.k.events,[("char","X")])
        self.assertEqual(self.c.row_marks(),((),None,1))
    def test_button_start_binds_control_and_stops_mid_row(self):
        self.k.control=101
        self.k.focus_identity=lambda hwnd:(hwnd,self.k.control)
        self.c.start("12",Config(countdown=0,char_ms=0,line_ms=0,key="None"),0,None)
        self.c.tick(0);self.c.tick(.01);self.k.control=102;self.c.tick(.02)
        self.assertEqual(self.c.state,"Stopped")
        self.assertEqual(self.k.events,[("char","1")])
    def test_manual_can_intentionally_focus_next_cell_after_completed_action(self):
        self.k.control=101
        self.k.focus_identity=lambda hwnd:(hwnd,self.k.control)
        self.c.start("X\nY",Config(countdown=0,char_ms=0,line_ms=0,key="Tab",mode="Manual"),0,21,expected_focus=(21,101))
        self.run_ticks()
        self.assertEqual(self.c.state,"Waiting")
        self.k.control=102;self.c.next_manual(6);self.run_ticks(6)
        self.assertEqual(self.c.state,"Completed")
        self.assertEqual(self.k.events,[("char","X"),("key","Tab"),("char","Y"),("key","Tab")])
    def test_confirmed_control_guard_releases_after_intentional_navigation(self):
        self.k.control=101
        self.k.focus_identity=lambda hwnd: (hwnd,self.k.control)
        self.c.start("X\nY",Config(countdown=0,char_ms=0,line_ms=0,key="Tab"),0,21,expected_focus=(21,101))
        self.c.tick(0);self.c.tick(.01);self.c.tick(.02);self.k.control=102;self.run_ticks(.03)
        self.assertEqual(self.c.state,"Completed")
        self.assertEqual(self.k.events,[("char","X"),("key","Tab"),("char","Y"),("key","Tab")])
    def test_countdown_and_focus(self):
        self.c.start("X",Config(countdown=3,char_ms=0,line_ms=0),0,None)
        self.k.focus=1
        self.c.tick(1); self.assertFalse(self.k.events)
        self.c.tick(3); self.assertEqual(self.c.state,"Stopped")
        self.k.focus=21; self.c.start("X",Config(countdown=0,char_ms=0,line_ms=0),4,21); self.run_ticks(4)
        self.assertIn(("char","X"),self.k.events)
    def test_start_row_and_blank(self):
        self.setup_run("skip\n\nZ",key="Enter",start_line=2)
        self.run_ticks()
        self.assertEqual(self.k.events,[("key","Enter"),("char","Z"),("key","Enter")])
    def test_duplicate_start(self):
        self.setup_run("first")
        with self.assertRaises(RuntimeError): self.setup_run("second")
        self.run_ticks()
        self.assertEqual("".join(v for typ,v in self.k.events if typ=="char"),"first")
    def test_send_failure_stops_without_advancing(self):
        self.setup_run("12"); self.k.fail=True; self.run_ticks(n=3)
        self.assertEqual(self.c.state,"Stopped")
        self.assertEqual(self.c.char_index,0)
        self.k.fail=False; self.run_ticks(1)
        self.assertEqual(self.k.events,[])
        self.setup_run("12");self.run_ticks(1)
        self.assertEqual(self.k.events,[("char","1"),("char","2"),("key","Enter")])
    def test_partial_input_stops_without_retry(self):
        self.setup_run("12")
        self.k.send_char=lambda ch: (_ for _ in ()).throw(InterruptedError("partial"))
        self.run_ticks(n=4)
        self.assertEqual(self.c.state,"Stopped")
        self.run_ticks(1)
        self.assertEqual(self.c.state,"Stopped")
    def test_countdown_stop(self):
        self.c.start("1",Config(countdown=10),0,21)
        self.c.stop(); self.run_ticks(20)
        self.assertEqual(self.k.events,[])
    def test_start_row_before_blank_filter(self):
        self.setup_run("X\n\nY\nZ",start_line=2,ignore_blank=True,key="None")
        self.run_ticks()
        self.assertEqual(self.k.events,[("char","Y"),("char","Z")])
    def test_double_enter_spacing_and_order(self):
        self.setup_run("1\n2",key="Double Enter")
        self.c.tick(0); self.c.tick(.01); self.c.tick(.02)
        self.assertEqual(self.k.events,[("char","1"),("key","Enter")])
        self.c.tick(.21)
        self.assertEqual(len(self.k.events),2)
        self.c.tick(.23)
        self.assertEqual(self.k.events,[("char","1"),("key","Enter"),("key","Enter")])
        self.run_ticks(.24)
        self.assertEqual(self.k.events,[("char","1"),("key","Enter"),("key","Enter"),("char","2"),("key","Enter"),("key","Enter")])
    def test_double_enter_focus_stop_prevents_second_enter(self):
        self.setup_run("1",key="Double Enter")
        self.c.tick(0);self.c.tick(.01);self.c.tick(.02)
        self.k.focus=22;self.c.tick(.05)
        self.assertEqual(self.c.state,"Stopped")
        self.k.focus=21;self.run_ticks(6)
        self.assertEqual(self.k.events,[("char","1"),("key","Enter")])
    def test_double_enter_stop_between_keys(self):
        self.setup_run("1",key="Double Enter")
        self.c.tick(0); self.c.tick(.01); self.c.tick(.02)
        self.c.stop(); self.run_ticks(1)
        self.assertEqual(self.k.events,[("char","1"),("key","Enter")])
    def test_double_enter_manual_skip_final(self):
        self.setup_run("1\n2",key="Double Enter",mode="Manual",last_key=False)
        self.run_ticks()
        self.assertEqual(self.c.state,"Waiting")
        self.assertEqual(self.k.events,[("char","1"),("key","Enter"),("key","Enter")])
        self.c.next_manual(5);self.run_ticks(5)
        self.assertEqual(self.k.events,[("char","1"),("key","Enter"),("key","Enter"),("char","2")])
        self.assertEqual(self.c.state,"Completed")
    def test_new_run_resets_double_enter_state(self):
        self.setup_run("1",key="Double Enter")
        self.c.tick(0);self.c.tick(.01);self.c.tick(.02);self.c.stop(.03)
        self.setup_run("2",key="Double Enter");self.run_ticks()
        self.assertEqual(self.k.events,[("char","1"),("key","Enter"),("char","2"),("key","Enter"),("key","Enter")])
    def test_new_run_uses_changed_text_and_settings(self):
        self.setup_run("1");self.c.tick(0);self.c.tick(.01);self.c.stop(.02)
        self.setup_run("2",key="Tab");self.run_ticks()
        self.assertEqual(self.k.events,[("char","1"),("char","2"),("key","Tab")])
    def test_uncertain_partial_input_does_not_replay(self):
        self.setup_run("ABC")
        self.k.send_char=lambda ch: (_ for _ in ()).throw(InterruptedError("partial"))
        self.run_ticks(0,3);self.run_ticks(1)
        self.assertEqual(self.c.state,"Stopped")
        self.assertEqual(self.k.events,[])
    def test_scan_codes(self):
        self.assertEqual(key_plan("Down",False),(0x50,True))
        self.assertEqual(key_plan("NumPad Down",False),(0x50,False))
        self.assertEqual(key_plan("NumPad 2",True),(0x50,False))
        self.assertEqual(key_plan("Enter",False),(0x1c,False))
        self.assertEqual(key_plan("Tab",False),(0x0f,False))
        self.assertIsNone(key_plan("None",True))
        for key,num in [("NumPad Down",True),("NumPad 2",False)]:
            with self.assertRaises(ValueError): key_plan(key,num)
    def test_unicode_surrogates(self):
        self.assertEqual(unicode_plan("中"),[0x4e2d])
        self.assertEqual(unicode_plan("😀"),[0xd83d,0xde00])
if __name__=="__main__": unittest.main()
