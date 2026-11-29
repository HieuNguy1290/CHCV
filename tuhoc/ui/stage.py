"""Building blocks for the opt-in persistent Tk stage.

The stage is intentionally independent of App until its page lifecycle is
adapted: legacy clear() destroys root children and assumes page ownership.
"""
import time
import tkinter as tk
from pathlib import Path

from tuhoc.ui.ui_motion import ease_out_cubic

STAGE_TRANSITIONS_ENABLED = False


def ease_in_cubic(t):
    return t ** 3


def ease_in_out_cubic(t):
    return 4 * t ** 3 if t < .5 else 1 - (-2 * t + 2) ** 3 / 2


def interpolate(start, end, fraction):
    return tuple(a + (b - a) * fraction for a, b in zip(start, end))


def offstage_pos(bounds, viewport, direction):
    x, y, width, height = bounds
    w, h = viewport
    return {'left': (-width, y), 'right': (w, y),
            'top': (x, -height), 'bottom': (x, h)}[direction]


class Motion:
    def __init__(self, root, reduced=False, clock=time.monotonic):
        self.root, self.reduced, self.clock = root, reduced, clock
        self.token = 0
        self.pending = []
        self.job = None

    def cancel(self):
        self.token += 1
        self.pending.clear()
        if self.job is not None:
            try:
                self.root.after_cancel(self.job)
            except (tk.TclError, RuntimeError):
                pass
            self.job = None
        return self.token

    def tween(self, start, end, duration, update, done=None, delay=0,
              ease=ease_out_cubic, token=None):
        token = self.token if token is None else token
        if token != self.token:
            return
        if self.reduced or duration <= 0:
            update(end)
            if done:
                done()
            return
        self.pending.append((self.clock() + delay / 1000, duration / 1000,
                             start, end, update, done, ease, token))
        if self.job is None:
            self.job = self.root.after(16, self._tick)

    def _tick(self):
        self.job = None
        now = self.clock()
        current, self.pending = self.pending, []
        for start_time, duration, start, end, update, done, ease, token in current:
            if token != self.token:
                continue
            if now < start_time:
                self.pending.append((start_time, duration, start, end, update, done, ease, token))
                continue
            fraction = min(1., (now - start_time) / duration)
            update(interpolate(start, end, ease(fraction)))
            if token != self.token:
                continue
            if fraction < 1:
                self.pending.append((start_time, duration, start, end, update, done, ease, token))
            elif done:
                done()
        if self.pending and self.job is None:
            self.job = self.root.after(16, self._tick)


class Stage(tk.Canvas):
    def __init__(self, master, background, **kwargs):
        super().__init__(master, highlightthickness=0, bd=0, **kwargs)
        from PIL import Image
        self.original = Image.open(Path(background)).convert('RGB')
        self.photo = None
        self.bg_item = self.create_image(0, 0, anchor='nw', tags=('bg',))
        self.resize_job = None
        self.bind('<Configure>', self._resize, add='+')
        self.bind('<Destroy>', self._destroy, add='+')

    def _resize(self, event):
        if self.resize_job is not None:
            self.after_cancel(self.resize_job)
        self.resize_job = self.after(120, self._render_background)

    def _render_background(self):
        self.resize_job = None
        if not self.winfo_exists():
            return
        from PIL import ImageOps, ImageTk
        image = ImageOps.fit(self.original, (max(1, self.winfo_width()), max(1, self.winfo_height())))
        self.photo = ImageTk.PhotoImage(image, master=self)
        self.itemconfigure(self.bg_item, image=self.photo)
        self.tag_lower('bg')

    def clear_scene(self):
        for item in self.find_withtag('scene'):
            if self.type(item) == 'window':
                name = self.itemcget(item, 'window')
                if name:
                    try:
                        self.nametowidget(name).destroy()
                    except (KeyError, tk.TclError):
                        pass
        self.delete('scene')

    def _destroy(self, event):
        if event.widget is self and self.resize_job is not None:
            self.after_cancel(self.resize_job)
            self.resize_job = None


class Actor:
    """A window or canvas item positioned in stage coordinates."""
    def __init__(self, stage, motion, item, bounds, direction='bottom', delay=0):
        self.stage, self.motion, self.item = stage, motion, item
        self.bounds, self.direction, self.delay = bounds, direction, delay

    def position(self, pos):
        if self.stage.winfo_exists() and self.stage.type(self.item):
            self.stage.coords(self.item, *pos)

    def place_offstage(self):
        self.position(offstage_pos(self.bounds, (self.stage.winfo_width(),
                                                  self.stage.winfo_height()), self.direction))

    def tween_to(self, pos, duration, done=None, delay=0, ease=ease_out_cubic):
        start = tuple(self.stage.coords(self.item))
        self.motion.tween(start, pos, duration, self.position, done, delay, ease)


class Scene:
    def __init__(self, stage, motion):
        self.stage, self.motion = stage, motion
        self.actors = []

    def build(self):
        raise NotImplementedError

    def enter(self, done=None):
        if not self.actors:
            if done: done()
            return
        remaining = [len(self.actors)]
        def finished():
            remaining[0] -= 1
            if remaining[0] == 0 and done: done()
        for actor in self.actors:
            actor.place_offstage()
            actor.tween_to(actor.bounds[:2], 600, finished, actor.delay)

    def exit(self, done):
        if not self.actors:
            done()
            return
        remaining = [len(self.actors)]
        def finished():
            remaining[0] -= 1
            if remaining[0] == 0: done()
        for actor in self.actors:
            end = offstage_pos(actor.bounds, (self.stage.winfo_width(),
                                              self.stage.winfo_height()), 'top')
            actor.tween_to(end, 400, finished, actor.delay, ease_in_cubic)

    def destroy(self):
        self.stage.clear_scene()
        self.actors.clear()


class Navigator:
    """Ignore requests during a transition; callers may retry after completion."""
    def __init__(self, stage, motion):
        self.stage, self.motion = stage, motion
        self.scene = None
        self.transitioning = False

    def go(self, factory):
        if self.transitioning:
            return False
        self.transitioning = True
        self.motion.cancel()
        def build():
            if self.scene is not None:
                self.scene.destroy()
            self.scene = factory(self.stage, self.motion)
            self.scene.build()
            self.scene.enter(self._done)
        if self.scene is None:
            build()
        else:
            self.scene.exit(build)
        return True

    def _done(self):
        self.transitioning = False
        resize = getattr(self.scene, 'resize', None)
        if resize is not None and self.stage.winfo_exists():
            resize(self.stage.winfo_width(), self.stage.winfo_height())

    def clear(self):
        self.motion.cancel()
        if self.scene is not None:
            self.scene.destroy()
            self.scene = None
        self.transitioning = False


class PageScene(Scene):
    """Adapt a legacy page as one grouped actor without reparenting widgets."""
    def __init__(self, stage, motion, factory):
        super().__init__(stage, motion)
        self.factory = factory
        self.item = None

    def build(self):
        self.stage.update_idletasks()
        width, height = max(1, self.stage.winfo_width()), max(1, self.stage.winfo_height())
        page = self.factory(self.stage)
        page.root.pack_forget()
        self.item = self.stage.create_window(0, 0, anchor='nw', window=page.root,
                                             width=width, height=height, tags=('scene',))
        self.actors.append(Actor(self.stage, self.motion, self.item,
                                 (0, 0, width, height)))

    def resize(self, width, height):
        if self.item is None or not self.stage.type(self.item):
            return
        self.stage.itemconfigure(self.item, width=width, height=height)
        self.actors[0].bounds = (0, 0, width, height)
        self.actors[0].position((0, 0))
