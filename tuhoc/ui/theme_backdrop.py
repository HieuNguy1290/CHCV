"""Shared background for the themed Tk page viewports."""
from functools import lru_cache
import tkinter as tk

from PIL import Image, ImageOps, ImageTk

from tuhoc.ui.app_theme import asset
from tuhoc.ui.ui_tokens import COLORS


@lru_cache(maxsize=2)
def _scene(path):
    with Image.open(path) as source:
        image = source.convert('RGB')
    return image


def install_backdrop(widget, app, *, gutter=True):
    """Paint behind the page and return the themed gutter in pixels."""
    path = asset(getattr(app, '_display_settings', {}).get('ui_appearance'), 'background')
    if path is None:
        return 0
    try:
        source = _scene(path)
    except OSError:
        return 0
    if isinstance(widget, tk.Canvas):
        item = widget.create_image(0, 0, anchor='nw')
        widget.tag_lower(item)
    else:
        label = tk.Label(widget, borderwidth=0, highlightthickness=0)
        label.place(x=0, y=0, relwidth=1, relheight=1)
        label.lower()
    size = None

    def paint(event=None):
        nonlocal size
        if event is not None and event.widget is not widget:
            return
        bounds = widget.winfo_width(), widget.winfo_height()
        resized = bounds != size and min(bounds) > 1
        if resized:
            size = bounds
            frame = ImageOps.fit(source, size, Image.Resampling.LANCZOS)
            veil = Image.new('RGB', size, COLORS['background'])
            widget._theme_backdrop_frame = Image.blend(frame, veil, .28)
            widget._theme_backdrop_photo = ImageTk.PhotoImage(
                widget._theme_backdrop_frame, master=widget)
            if isinstance(widget, tk.Canvas):
                widget.itemconfigure(item, image=widget._theme_backdrop_photo)
            else:
                label.configure(image=widget._theme_backdrop_photo)
        if isinstance(widget, tk.Canvas):
            widget.coords(item, widget.canvasx(0), widget.canvasy(0))
            if resized and (callback := getattr(widget, '_theme_view_changed', None)):
                callback()

    binding = widget.bind('<Configure>', paint, add='+')
    if not isinstance(widget, tk.Canvas):
        label.bind('<Destroy>', lambda _event: widget.unbind('<Configure>', binding), add='+')
    if isinstance(widget, tk.Canvas):
        scroll = widget.cget('yscrollcommand')

        def sync(first, last):
            if scroll:
                widget.tk.call(*widget.tk.splitlist(scroll), first, last)
            paint()

        widget.configure(yscrollcommand=sync)
    paint()
    return 24 if gutter else 0
