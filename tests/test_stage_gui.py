import tkinter as tk
import unittest

from tuhoc.paths import PROJECT_ROOT
from tuhoc.ui.stage import Motion, Navigator, PageScene, Stage


class Page:
    def __init__(self, parent, text):
        self.root = tk.Frame(parent)
        self.root.pack(fill='both', expand=True)
        tk.Label(self.root, text=text).pack()


class StageGuiTests(unittest.TestCase):
    def test_scene_lifecycle_reduced_motion(self):
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.addCleanup(root.destroy)
        root.geometry('500x350')
        stage = Stage(root, PROJECT_ROOT / 'assets' / 'subject_loading_background.png')
        stage.pack(fill='both', expand=True)
        root.update()
        navigator = Navigator(stage, Motion(root, reduced=True))
        first = []
        def create(parent):
            page = Page(parent, 'first')
            first.append(page.root)
            return page
        self.assertTrue(navigator.go(lambda s, m: PageScene(s, m, create)))
        root.update()
        bg = stage.bg_item
        self.assertTrue(first[0].winfo_ismapped())
        self.assertTrue(navigator.go(lambda s, m: PageScene(s, m, lambda p: Page(p, 'second'))))
        root.update()
        self.assertFalse(first[0].winfo_exists())
        self.assertTrue(stage.type(bg))
        self.assertEqual(len(stage.find_withtag('scene')), 1)
        navigator.clear()
        self.assertFalse(stage.find_withtag('scene'))
        self.assertTrue(stage.type(bg))


if __name__ == '__main__':
    unittest.main()
