import tkinter as tk
from types import SimpleNamespace
import unittest

from PIL import Image

from tuhoc.ui.app_theme import STATES, asset, palette
from tuhoc.ui.home_ui import HomeDashboard
from tuhoc.ui.ui_components import ProgressRing
from tuhoc.ui.theme_images import nine_slice
from tuhoc.ui.ui_tokens import appearance_colors, contrast_ratio


class AppThemeTests(unittest.TestCase):
    def test_packaged_assets_and_text_contrast(self):
        for theme in ('dark', 'light'):
            self.assertTrue(palette(theme))
            colors = appearance_colors(theme)
            for fg, bg in (('text', 'surface'), ('text_muted', 'background')):
                self.assertGreaterEqual(contrast_ratio(colors[fg], colors[bg]), 4.5)
            self.assertGreaterEqual(contrast_ratio('#ffffff', colors['primary']), 4.5)
            for role in ('background', 'surface', 'orbit_frame',
                         'sparkle_corner', 'planet_system_corner'):
                self.assertIsNotNone(asset(theme, role))
            for role in ('buttons_plain', 'buttons_baked'):
                for state in STATES:
                    self.assertIsNotNone(asset(theme, role, state))

    def test_nine_slice_preserves_corners_and_supports_small_panels(self):
        source = Image.new('RGBA', (20, 20))
        source.putpixel((0, 0), (255, 0, 0, 255))
        self.assertEqual(nine_slice(source, (45, 30), 5).getpixel((0, 0)),
                         (255, 0, 0, 255))
        self.assertEqual(nine_slice(source, (3, 2), 5).size, (3, 2))

    def test_home_button_animation_and_static_mode(self):
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.addCleanup(root.destroy)
        for theme in ('dark', 'light'):
            for reduced in (False, True):
                home = HomeDashboard.__new__(HomeDashboard)
                home.app = SimpleNamespace(_display_settings={'ui_appearance': theme},
                                           reduce_motion=reduced)
                hero = tk.Frame(root, width=620, height=170)
                hero.pack()
                calls = []
                button = tk.Button(hero, text='Học tiếp', command=lambda: calls.append(True))
                button.place(x=12, y=30)
                greeting = tk.Label(hero, text='Chào bạn')
                greeting.place(x=12, y=4)
                ring = ProgressRing(hero, size=46)
                ring.place(x=400, y=20)
                panel = tk.Frame(root, width=300, height=80)
                panel.pack()
                title = tk.Label(panel, text='Nhiệm vụ')
                title.place(x=20, y=20)
                home._theme_hero(hero, button)
                home._theme_panel(panel)
                root.update()
                self.assertTrue(greeting.cget('image'))
                self.assertTrue(ring.find_withtag('theme-underlay'))
                self.assertTrue(title.cget('image'))
                self.assertEqual(hasattr(button, '_theme_frame'), not reduced)
                button.event_generate('<Enter>')
                self.assertEqual(str(button.cget('image')), str(
                    button._theme_photos['hover'] if reduced else button._theme_frame))
                button.focus_force()
                root.update()
                button.event_generate('<Return>')
                button.event_generate('<space>')
                self.assertEqual(calls, [True, True])
                hero.destroy()
                panel.destroy()
                root.update()
