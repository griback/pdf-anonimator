"""Exercise the actual Tk widgets and document state during language changes."""
import unittest
import tkinter as tk

import pymupdf

from anonimizador_pdf import App
from i18n import set_language


class LanguageSwitchTests(unittest.TestCase):
    def test_control_mouse_wheel_changes_document_zoom(self):
        app = App()
        self.addCleanup(app.destroy)
        app.doc = pymupdf.open()
        self.addCleanup(app.doc.close)
        app.doc.new_page(width=100, height=100)
        app.update()
        initial = app.zoom
        app.cv.event_generate('<MouseWheel>', delta=120, state=0x0004, x=10, y=10)
        app.update()
        self.assertGreater(app.zoom, initial)
        app.cv.event_generate('<MouseWheel>', delta=-120, state=0x0004, x=10, y=10)
        app.update()
        self.assertAlmostEqual(app.zoom, initial)
        app.cv.event_generate('<MouseWheel>', delta=120, x=10, y=10)
        app.update()
        self.assertAlmostEqual(app.zoom, initial)

    def test_small_window_keeps_controls_in_scrollable_viewport(self):
        app = App()
        self.addCleanup(app.destroy)
        app.geometry('500x350')
        app.update()
        self.assertEqual(app.minsize(), (500, 350))
        self.assertLess(app.winfo_width(), 1000)
        container = app.winfo_children()[0]
        viewport = next(child for child in container.winfo_children() if isinstance(child, tk.Canvas))
        region = tuple(map(int, viewport.cget('scrollregion').split()))
        self.assertEqual(region[2], viewport.winfo_width())
        self.assertGreater(region[3], viewport.winfo_height())
        self.assertLessEqual(app.cv.winfo_width(), viewport.winfo_width())
        viewport.yview_moveto(1)
        self.assertGreater(viewport.yview()[0], 0)
        app.geometry('1220x820')
        app.update()
        self.assertGreater(app.cv.winfo_width(), 300)
        self.assertGreater(app.cv.winfo_rootx(), app.terms.winfo_rootx())
        app.geometry('600x600')
        app.update()
        self.assertGreater(app.cv.winfo_rooty(), app.terms.winfo_rooty())

    def test_zoom_extremes_and_manual_area_coordinates(self):
        app = App()
        app.withdraw()
        self.addCleanup(app.destroy)
        app.doc = pymupdf.open()
        self.addCleanup(app.doc.close)
        app.doc.new_page(width=100, height=100)
        for _ in range(30):
            app.z(-1)
        self.assertEqual(app.zoom, 0.1)
        self.assertEqual(app.zoom_label['text'], '10%')
        for _ in range(40):
            app.z(1)
        self.assertEqual(app.zoom, 8.0)
        self.assertEqual(app.zoom_label['text'], '800%')
        event = lambda x, y: type('Event', (), {'x': x, 'y': y})()
        app.down(event(80, 80))
        app.up(event(240, 240))
        self.assertEqual(app.manual[0], [(10, 10, 30, 30)])

    def test_language_switch_keeps_document_and_result(self):
        set_language('pt_BR')
        self.addCleanup(set_language, 'pt_BR')
        app = App()
        app.withdraw()
        self.addCleanup(app.destroy)
        app.doc = pymupdf.open()
        self.addCleanup(app.doc.close)
        app.doc.new_page().insert_text((72, 72), 'Example Person')
        app.terms.insert('1.0', 'Example Person')
        app.manual = {0: [(10, 20, 30, 40)]}
        app.cpf.set(True)
        app.last = ('output.pdf', ['Example Person'], {'CPF': True})
        result = app.last
        app.gen.configure(state='normal')
        app.ver.configure(state='normal')
        for language, button in [('English', '2. Analyze file'), ('Português', '2. Analisar arquivo')]:
            app.language.set(language)
            app.switch_language()
            self.assertEqual(app.an_btn['text'], button)
            self.assertEqual(app.terms.get('1.0', 'end-1c'), 'Example Person')
            self.assertEqual(app.manual, {0: [(10, 20, 30, 40)]})
            self.assertEqual(app.last, result)
            self.assertTrue(app.cpf.get())
            self.assertEqual(str(app.ver['state']), 'normal')
            self.assertEqual(str(app.gen['state']), 'normal')
            self.assertIsNotNone(app.img)
