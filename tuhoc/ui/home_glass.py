"""Composite the dashboard against the same image as its viewport."""
import math
import tkinter as tk
from functools import lru_cache
from time import perf_counter

from PIL import Image, ImageDraw, ImageFilter, ImageOps, ImageSequence, ImageTk

from tuhoc.ui.app_theme import ROOT, asset


@lru_cache(maxsize=2)
def _maya_frames(path, reduced):
    started = perf_counter()
    try:
        with Image.open(path) as image:
            if reduced:
                frame = next(ImageSequence.Iterator(image)).convert('RGBA')
                frame.thumbnail((640, 267), Image.Resampling.LANCZOS)
                return ((frame, 100),)
            frames = []
            for frame in ImageSequence.Iterator(image):
                layer = frame.convert('RGBA')
                layer.thumbnail((640, 267), Image.Resampling.LANCZOS)
                duration = max(20, frame.info.get('duration', 100))
                frames.append((layer, min(duration, 45)))
            return tuple(frames)
    finally:
        print(f'[theme] Maya animation decode {perf_counter()-started:.3f}s')


class HomeGlass:
    def __init__(self, body, viewport, panels, hero, blend_widget, *,
                 appearance='dark', heading=None, reduced=False):
        self.body = body
        self.viewport = viewport
        self.panels = set(panels)
        self.hero = hero
        self.blend_widget = blend_widget
        self.layers = {}
        self.job = None
        self.children = {}
        self._geometry = {}
        self._scene_key = None
        self._scene = None
        self.appearance = appearance
        self.heading = heading
        self.reduced = reduced
        self._heading_scene = None
        self._decoration_job = None
        self._decoration_index = 0
        self._decoration_view = None
        self._animation_photo = None
        self._animation_bounds = None
        self._animation_fit = None
        self._animation_frames = {}
        self._decoration = self._maya_frames() if appearance == 'light' and heading else []
        if self._decoration and hero is not None:
            self.animation_layer = tk.Label(hero, bd=0, highlightthickness=0)
            self.animation_layer._theme_overlay = True
            self.animation_layer.place_forget()
        else:
            self.animation_layer = None
        self._collect(body)
        viewport._theme_view_changed = self.schedule
        body.bind('<Destroy>', self.close, add='+')
        self.schedule()

    def _maya_frames(self):
        for path in (ROOT / 'chibi-pyramid-streak.webp', ROOT / 'light' / 'homepage-top.gif'):
            if not path.is_file():
                continue
            try:
                return _maya_frames(path, self.reduced)
            except OSError:
                continue

        # The source GIF is optional. Animate the packaged Maya artwork in its place.
        path = asset('light', 'planet_system_corner')
        if path is None:
            return []
        try:
            with Image.open(path) as image:
                sprite = image.convert('RGBA')
        except OSError:
            return []
        sprites = [ImageOps.contain(sprite, size) for size in ((57, 47), (80, 64), (108, 76))]
        frames = []
        for index in range(1 if self.reduced else 24):
            frame = Image.new('RGBA', (275, 88))
            for number, (x, pyramid) in enumerate(zip((0, 66, 154), sprites)):
                lift = round(5 * (1 + math.sin(index * math.tau / 24 - number)))
                frame.alpha_composite(pyramid, (x, 86 - pyramid.height - lift))
            frames.append((frame, 95))
        return frames

    def _paint_heading(self):
        if self._heading_scene is None or not self.heading.winfo_exists():
            return
        patch = self._heading_scene.copy()
        self.heading._theme_underlay = ImageTk.PhotoImage(patch, master=self.heading)
        self.heading.configure(image=self.heading._theme_underlay, compound='center', pady=0)

    def _paint_scene(self):
        scene = self._scene
        if not self._decoration:
            self._paint_frame(self.body, self.body, scene)
            return
        if self._decoration_view is None:
            self._paint_frame(self.body, self.body, scene)
        self._paint_animation_frame()

    def _paint_animation_frame(self):
        if self.animation_layer is None or not self.body.winfo_exists():
            return
        backdrop = getattr(self.hero, '_theme_backdrop', None)
        scene = getattr(backdrop, '_theme_frame', None)
        if scene is None:
            return
        y = 150
        bottom_gap = 12
        available_height = scene.height - y - bottom_gap
        if available_height <= 0:
            self.animation_layer.place_forget()
            return
        fit = min(640, scene.width), available_height
        if fit != self._animation_fit:
            self._animation_fit = fit
            self._animation_frames.clear()
        art = self._animation_frames.get(self._decoration_index)
        if art is None:
            source, _ = self._decoration[self._decoration_index]
            art = ImageOps.contain(source, fit, Image.Resampling.LANCZOS)
            self._animation_frames[self._decoration_index] = art
        x = max(0, min(scene.width - art.width, scene.width - 184 - art.width // 2))
        patch = scene.crop((x, y, x + art.width, y + art.height))
        patch.alpha_composite(art)
        photo = self._animation_photo
        if photo is None or (photo.width(), photo.height()) != patch.size:
            self._animation_photo = ImageTk.PhotoImage(patch, master=self.animation_layer)
            self.animation_layer.configure(image=self._animation_photo)
        else:
            photo.paste(patch)
        bounds = x, y, art.width, art.height
        if bounds != self._animation_bounds or not self.animation_layer.winfo_manager():
            self._animation_bounds = bounds
            self.animation_layer.place(x=x, y=y, width=art.width, height=art.height,
                                       bordermode='outside')
            self.animation_layer.lift(backdrop)

    def _animate_scene(self):
        self._decoration_job = None
        if not self.body.winfo_ismapped():
            return
        view = self.viewport.yview()
        if view == self._decoration_view:
            self._decoration_index = (self._decoration_index + 1) % len(self._decoration)
            self._paint_animation_frame()
        self._decoration_view = view
        self._schedule_decoration()

    def _schedule_decoration(self):
        if self.animation_layer is not None and len(self._decoration) > 1 and self._decoration_job is None:
            self._decoration_job = self.body.after(
                self._decoration[self._decoration_index][1], self._animate_scene)

    def _collect(self, frame):
        children = self.children[frame] = frame.winfo_children()
        # The hero owns its decorative scene and button animation.
        if frame is not self.hero:
            layer = self.layers[frame] = tk.Label(frame, bd=0, highlightthickness=0, padx=0, pady=0)
            layer.place(x=0, y=0, relwidth=1, relheight=1, bordermode='outside')
            layer.lower()
        frame.bind('<Configure>', self._configure, add='+')
        for child in children:
            if frame is not self.hero and isinstance(child, tk.Frame):
                self._collect(child)
            elif frame is not self.hero:
                child.bind('<Configure>', self._configure, add='+')
                if isinstance(child, tk.Button) and getattr(child, '_glass_text_only', False):
                    child.bind('<FocusIn>', self.schedule, add='+')
                    child.bind('<FocusOut>', self.schedule, add='+')

    def _configure(self, event):
        widget = event.widget
        size = event.width, event.height
        # Canvas scroll changes the embedded body's screen position only.
        geometry = size if widget is self.body else (*size, event.x, event.y)
        if self._geometry.get(widget) != geometry:
            self._geometry[widget] = geometry
            self.schedule()

    def schedule(self, _event=None):
        if self.job is None:
            self.job = self.body.after_idle(self.paint)

    def close(self, event):
        if event.widget is self.body:
            if self.job is not None:
                self.body.after_cancel(self.job)
                self.job = None
            if self._decoration_job is not None:
                self.body.after_cancel(self._decoration_job)
                self._decoration_job = None
            self._animation_frames.clear()
            self._animation_photo = None
            self.viewport._theme_view_changed = None

    def paint(self):
        self.job = None
        source = getattr(self.viewport, '_theme_backdrop_frame', None)
        if source is not None:
            size = self.body.winfo_width(), self.body.winfo_height()
            if min(size) <= 1:
                return
            key = source, size
            changed = self._scene_key is None or self._scene_key[0] is not source or self._scene_key[1] != size
            if changed:
                self._scene = ImageOps.fit(source, size, Image.Resampling.LANCZOS).convert('RGBA')
                self._scene_key = key
            self._paint_frame(self.body, self.body, self._scene)
            self._paint_animation_frame()
            self._schedule_decoration()

    def _paint_frame(self, frame, parent, source):
        if not frame.winfo_exists():
            return
        width, height = frame.winfo_width(), frame.winfo_height()
        if min(width, height) <= 1:
            return
        x = frame.winfo_rootx() - parent.winfo_rootx()
        y = frame.winfo_rooty() - parent.winfo_rooty()
        # Extend the scene below the viewport so offscreen content can scroll in.
        patch = Image.new('RGBA', (width, height), '#070d1f' if self.appearance == 'dark' else '#fbf5e4')
        left, top = max(0, x), max(0, y)
        right, bottom = min(source.width, x + width), min(source.height, y + height)
        if right > left and bottom > top:
            patch.alpha_composite(source.crop((left, top, right, bottom)), (left - x, top - y))
        if frame in self.panels and self.appearance == 'dark':
            glass = Image.alpha_composite(
                patch.filter(ImageFilter.GaussianBlur(8)),
                Image.new('RGBA', patch.size, (15, 25, 55, 89)))
            mask = Image.new('L', patch.size)
            bounds = (0, 0, width - 1, height - 1)
            ImageDraw.Draw(mask).rounded_rectangle(bounds, radius=14, fill=255)
            patch.paste(glass, mask=mask)
        if frame in self.panels:
            outline = (120, 160, 255, 128) if self.appearance == 'dark' else (142, 110, 63, 150)
            border = Image.new('RGBA', patch.size)
            ImageDraw.Draw(border).rounded_rectangle(
                (0, 0, width - 1, height - 1), radius=14, outline=outline)
            patch.alpha_composite(border)
        if frame is self.hero and hasattr(frame, '_theme_scene'):
            frame._theme_scene(patch)
            return
        layer = self.layers.get(frame)
        if layer is None:
            return
        layer._theme_photo = ImageTk.PhotoImage(patch, master=layer)
        layer.configure(image=layer._theme_photo)
        for child in self.children[frame]:
            if child in self.children:
                self._paint_frame(child, frame, patch)
            elif child is self.heading and child.winfo_width() > 1 and child.winfo_height() > 1:
                x, y = child.winfo_x(), child.winfo_y()
                self._heading_scene = patch.crop((x, y, x + child.winfo_width(),
                                                   y + child.winfo_height()))
                self._paint_heading()
            elif child.winfo_exists():
                self.blend_widget(child, patch)
