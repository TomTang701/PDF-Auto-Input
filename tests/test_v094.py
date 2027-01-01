"""Regression checks for search completeness notices and language changes."""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock
from pdf_tools import PDFSearch

RECTS=((.1,.1,.2,.2),)


def search_for_pages(pages, limit=3):
    """Use the real search controller without requiring a graphical desktop."""
    queue=[]
    def search_page(page, term, limit):
        data=pages[page]
        if isinstance(data,Exception):raise data
        return tuple(data[:limit])
    class Pages:
        def __len__(self):return len(pages)
    Pages.search_page=staticmethod(search_page)
    search=PDFSearch.__new__(PDFSearch)
    search.LIMIT=limit;search.document=Pages();search.term='match'
    search.results=[];search.page=0;search.errors=0;search.truncated=False
    search.current=-1;search.busy=True;search.pending=None
    search.app=SimpleNamespace(doc=search.document,closing=False,index=-1,view=None,
                               language='en',engine=SimpleNamespace(active=False),canvas=Mock())
    search._safe=lambda:False
    search.root=SimpleNamespace(after=lambda ms,action:queue.append(action))
    search.find=Mock();search.prev=Mock();search.next_btn=Mock()
    search.status=SimpleNamespace(value='',set=lambda value:setattr(search.status,'value',value),
                                  get=lambda:search.status.value)
    search.status_raw=''
    search._step()
    while queue:queue.pop(0)()
    return search


class SearchCompleteness(unittest.TestCase):
    def test_exact_limit_on_last_page_is_not_truncated(self):
        s=search_for_pages([[RECTS,RECTS,RECTS]])
        self.assertEqual(len(s.results),3)
        self.assertFalse(s.truncated)
        self.assertNotIn('Result limit reached',s.status.get())

    def test_exact_limit_with_remaining_nonmatching_pages(self):
        s=search_for_pages([[RECTS,RECTS,RECTS],[],[]])
        self.assertEqual(len(s.results),3)
        self.assertFalse(s.truncated)

    def test_additional_matches_are_not_discarded_silently(self):
        s=search_for_pages([[RECTS,RECTS,RECTS],[],[RECTS]])
        self.assertEqual(len(s.results),3)
        self.assertTrue(s.truncated)
        self.assertIn('Result limit reached',s.status.get())

    def test_language_switch_preserves_all_search_warnings(self):
        s=search_for_pages([[RECTS],ValueError('unreadable'),[RECTS]*4])
        self.assertIn('Result limit reached',s.status.get())
        self.assertIn('Some pages could not be read',s.status.get())
        s.app.language='zh';s.refresh()
        self.assertIn(s.tr('Result limit reached'),s.status.get())
        self.assertIn(s.tr('Some pages could not be read'),s.status.get())
        s.app.language='en';s.refresh()
        self.assertIn('Result limit reached',s.status.get())
        self.assertIn('Some pages could not be read',s.status.get())
        s.reset()
        self.assertEqual(s.status.get(),'')


class ConfigurableHotkeyLabels(unittest.TestCase):
    def test_confirmation_option_does_not_name_default_key(self):
        from i18n import translate
        self.assertNotIn("F8",translate("zh","Confirm start with two hotkey presses"))

    def test_focus_failure_uses_configured_start_key(self):
        from app import Application
        from i18n import translate
        app=Application.__new__(Application)
        app.modal_busy=False;app.drag_start=None;app.smart_first=None;app.smart_edit=None
        app.input_needs_review=False;app._can_inject=lambda:True
        app.text_value=lambda:"sample"
        app._config=lambda:SimpleNamespace(validate=lambda:None)
        app._should_confirm_start=lambda target:True
        app._confirmation_snapshot=lambda target:None
        app._cancel_date_prompt=Mock();app._refresh_status=Mock()
        app.engine=SimpleNamespace(message="")
        app.preferences=SimpleNamespace(hotkeys=("F6","F10"))
        app._start(123)
        self.assertIn("F6",app.engine.message)
        self.assertNotIn("F8",app.engine.message)
        self.assertIn("F6",translate("zh",app.engine.message))
        self.assertIn("焦点",translate("zh",app.engine.message))


class SearchWindowIntegration(unittest.TestCase):
    def test_visible_search_status_and_language_switch(self):
        import tempfile
        import time
        import tkinter as tk
        from pathlib import Path
        from app import Application,create_root
        from workbench import Preferences
        try:root=create_root()
        except tk.TclError as exc:self.skipTest(str(exc))
        app=None
        try:
            with tempfile.TemporaryDirectory() as tmp:
                app=Application(root,Preferences(Path(tmp)/"prefs.json"))
                root.update()
                self.assertTrue(app.open_pdf(Path(__file__).resolve().parents[1]/"samples/synthetic_statement.pdf"))
                search=app.search
                search.toggle()
                search.query.set("Example transaction")
                def run(limit):
                    search.LIMIT=limit
                    search.start()
                    deadline=time.monotonic()+4
                    while search.busy and time.monotonic()<deadline:
                        root.update();time.sleep(.01)
                    self.assertFalse(search.busy)
                    self.assertEqual(len(search.results),limit)
                run(24)
                self.assertFalse(search.truncated)
                run(23)
                self.assertTrue(search.truncated)
                self.assertIn("Result limit reached",search.status.get())
                app.language="zh";search.refresh()
                self.assertIn(search.tr("Result limit reached"),search.status.get())
                search.next(1)
                self.assertIn(search.tr("Result limit reached"),search.status.get())
                app.language="en";search.refresh()
                self.assertIn("Result limit reached",search.status.get())
                search.hide()
                self.assertEqual(search.status.get(),"")
                app.close();app=None
        finally:
            if app:app.close()
            else:
                try:root.destroy()
                except tk.TclError:pass


class GuideUpdatePreview(unittest.TestCase):
    def test_example_update_is_always_strictly_newer_than_current_version(self):
        from scripts.capture_feature_previews import sample_update_tag
        from updater import VERSION,version_tuple
        self.assertGreater(version_tuple(sample_update_tag()),version_tuple(VERSION))
