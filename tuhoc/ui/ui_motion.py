"""Safe Tkinter micro-interactions and cancellable easing animations."""
import time
import tkinter as tk

from tuhoc.ui.ui_tokens import DURATION


def ease_out_cubic(t):
    return 1 - (1-t)**3


def animate_position(root, widget, start, end, duration=DURATION['slow'], on_complete=None):
    """Animate an already-placed widget; stale callbacks are ignored after destroy."""
    import time
    token = object()
    widget._motion_token = token
    if getattr(root,'reduce_motion',False) or duration<=0:
        widget.place_configure(x=end)
        if on_complete:on_complete()
        return
    started = time.monotonic()
    def frame():
        try:
            if not widget.winfo_exists() or getattr(widget, '_motion_token', None) is not token:
                return
            t = min(1., (time.monotonic()-started)/(duration/1000.))
            widget.place_configure(x=round(start+(end-start)*ease_out_cubic(t)))
            if t < 1: root.after(16, frame)
            elif on_complete: on_complete()
        except (tk.TclError, RuntimeError):
            pass
    frame()


def add_hover(widget, normal='#FFFFFF', hover='#EFF4FF', foreground=None):
    def change(bg):
        try:
            if widget.winfo_exists():
                widget.configure(bg=bg)
                if foreground is not None: widget.configure(fg=foreground)
        except tk.TclError: pass
    widget.bind('<Enter>', lambda _e=None: change(hover), add='+')
    widget.bind('<Leave>', lambda _e=None: change(normal), add='+')


def reveal(widget, root, duration=DURATION['normal']):
    """Short, non-blocking reveal via widget padding (no alpha flicker)."""
    import time
    token = object()
    widget._reveal_token = token
    if getattr(root,'reduce_motion',False) or duration<=0:
        widget.configure(pady=0)
        return
    start = time.monotonic()
    def frame():
        try:
            if not widget.winfo_exists() or getattr(widget,'_reveal_token',None) is not token: return
            t = min(1., (time.monotonic()-start)/(duration/1000.))
            widget.configure(pady=round(12*(1-ease_out_cubic(t))))
            if t<1: root.after(16,frame)
        except (tk.TclError,RuntimeError): pass
    frame()

def smoothstep(t):
    t=max(0.,min(1.,t));return t*t*(3-2*t)


def _double_buffer_windows(root):
    """Compose the client area's child HWNDs together during the slide."""
    if root.tk.call('tk', 'windowingsystem') != 'win32':
        return None

    import ctypes
    from ctypes import wintypes

    user32 = ctypes.WinDLL('user32', use_last_error=True)
    get_style = user32.GetWindowLongW
    set_style = user32.SetWindowLongW
    get_style.argtypes = (wintypes.HWND, ctypes.c_int)
    get_style.restype = wintypes.LONG
    set_style.argtypes = (wintypes.HWND, ctypes.c_int, wintypes.LONG)
    set_style.restype = wintypes.LONG
    hwnd = root.winfo_id()
    style_index = -20  # GWL_EXSTYLE
    composited = 0x02000000  # WS_EX_COMPOSITED
    ctypes.set_last_error(0)
    style = get_style(hwnd, style_index)
    if (not style and ctypes.get_last_error()) or style & composited:
        return None
    ctypes.set_last_error(0)
    if not set_style(hwnd, style_index, style | composited) and ctypes.get_last_error():
        return None

    def restore():
        # Preserve any other style flags changed since the slide began.
        current_style = get_style(hwnd, style_index)
        if current_style & composited:
            set_style(hwnd, style_index, current_style & ~composited)

    return restore


class PageSlide:
    """Slide an incoming full-window frame over an optional stationary backdrop."""

    def __init__(self, root):
        self.root = root
        self.jobs = MotionJobs(root)
        self.widget = None
        self.backdrop = None
        self.on_complete = None
        self.restore_paint = None

    @property
    def active(self):
        return self.widget is not None

    def show_backdrop(self, background):
        """Cover the outgoing page before the incoming page is built."""
        backdrop = tk.Frame(self.root, bg=background)
        backdrop.place(x=0, y=0, relwidth=1, relheight=1)
        backdrop.lift()
        backdrop.update_idletasks()
        return backdrop

    def cover_home(self, widget, backdrop, on_complete=None):
        """Slide Home in front of the completed subject loading screen."""
        self.finish()
        self.widget, self.backdrop, self.on_complete = widget, backdrop, on_complete
        widget.place(x=0, y=0, relx=1, relwidth=1, relheight=1)
        widget.lower(backdrop)
        if getattr(self.root, 'reduce_motion', False) or getattr(self.root, 'reduced_motion', False):
            widget.lift()
            self.finish()
            return

        started = None

        def tick():
            nonlocal started
            if not widget.winfo_exists() or not backdrop.winfo_exists():
                self.finish()
                return
            if started is None:
                # Tk defers place geometry until idle. Keep Home under the cover
                # until it has actually moved offscreen.
                widget.update_idletasks()
                widget.lift()
                started = time.monotonic()
                self.jobs.schedule(tick)
                return
            progress = min(1., (time.monotonic() - started) / .36)
            if progress >= 1:
                self.finish()
                return
            widget.place_configure(relx=1 - smoothstep(progress))
            self.jobs.schedule(tick)

        # Let the shell lay out before moving it, without native compositing.
        self.jobs.schedule(tick)

    def start(self, widget, direction, on_complete=None, *, backdrop=None):
        self.finish()
        if widget.winfo_manager() == 'pack':
            widget.pack_forget()
        reduced = (getattr(self.root, 'reduce_motion', False) or
                   getattr(self.root, 'reduced_motion', False))
        offset = 0 if reduced else 200 * direction
        self.widget = widget
        self.backdrop = backdrop
        self.on_complete = on_complete
        if not offset:
            widget.place(x=0, y=0, relwidth=1, relheight=1)
            widget.lift()
            self.finish()
            return

        if backdrop is None:
            widget.place(x=offset, y=0, relwidth=1, relheight=1)
            widget.lift()
        else:
            # Build and lay out at full size while the stationary cover is on top.
            widget.place(x=0, y=0, relwidth=1, relheight=1)
            widget.lower(backdrop)
            widget.update_idletasks()

        started = time.monotonic() if backdrop is None else None

        def tick():
            nonlocal started
            if not widget.winfo_exists():
                self.finish()
                return
            if started is None:
                self.restore_paint = _double_buffer_windows(self.root)
                widget.place_configure(x=offset)
                widget.update_idletasks()
                widget.lift()
                started = time.monotonic()
                self.jobs.schedule(tick)
                return
            progress = min(1., (time.monotonic() - started) / .5)
            if progress >= 1:
                self.finish()
                return
            widget.place_configure(x=round(offset * (1 - smoothstep(progress))))
            self.jobs.schedule(tick)

        self.jobs.schedule(tick)

    def finish(self):
        self.jobs.cancel_all()
        widget, backdrop, callback = self.widget, self.backdrop, self.on_complete
        restore_paint, self.restore_paint = self.restore_paint, None
        self.widget = self.backdrop = self.on_complete = None
        if widget is not None and widget.winfo_exists():
            widget.place_configure(x=0, relx=0)
        if backdrop is not None and backdrop.winfo_exists():
            backdrop.destroy()
        if restore_paint is not None:
            restore_paint()
        if callback is not None:
            callback()


def interpolate_color(widget,a,b,t):
    a=widget.winfo_rgb(a);b=widget.winfo_rgb(b)
    return '#%02x%02x%02x'%tuple(round((x+(y-x)*smoothstep(t))/257) for x,y in zip(a,b))

class MotionJobs:
    def __init__(self,root,reduced=False):self.root=root;self.reduced=reduced;self.jobs=set()
    def schedule(self,callback,delay=16):
        if self.reduced:return None
        token=[None]
        def run():
            self.jobs.discard(token[0]);callback()
        token[0]=self.root.after(delay,run);self.jobs.add(token[0]);return token[0]
    def cancel_all(self):
        for job in tuple(self.jobs):
            try:self.root.after_cancel(job)
            except Exception:pass
        self.jobs.clear()
