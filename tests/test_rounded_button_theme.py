import tkinter as tk
import unittest

from tuhoc.ui.ui_components import RoundedButton
from tuhoc.ui.ui_tokens import COLORS, set_appearance


class RoundedButtonThemeTests(unittest.TestCase):
    def test_button_background_matches_parent_in_each_theme(self):
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.addCleanup(root.destroy)
        self.addCleanup(set_appearance, 'forest')
        for theme in ('forest', 'dark', 'ocean', 'plum'):
            set_appearance(theme)
            parent = tk.Frame(root, bg=COLORS['surface'])
            button = RoundedButton(parent, 'Chọn Bộ đề')
            self.assertEqual(button.cget('background'), parent.cget('background'))
            self.assertEqual(button.cget('highlightbackground'), parent.cget('background'))
            self.assertEqual(button.cget('highlightcolor'), COLORS['focus'])
            button.destroy()
            parent.destroy()


if __name__ == '__main__':
    unittest.main()
