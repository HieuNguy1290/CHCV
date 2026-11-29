"""Safe resolution of JSON media references for optional SDL windows."""
from pathlib import Path
from bisect import bisect_right


def choose_annotation_picture():
    """Run the native file dialog outside the SDL and application Tk threads."""
    import json
    import subprocess
    import sys

    if getattr(sys, 'frozen', False):
        return ''
    script = """
import json
import tkinter as tk
from tkinter import filedialog
with_root = tk.Tk()
with_root.withdraw()
with_root.attributes('-topmost', True)
try:
    path = filedialog.askopenfilename(parent=with_root, title='Chọn hình',
        filetypes=[('Hình ảnh', '*.png *.jpg *.jpeg *.gif *.webp *.bmp')])
    print(json.dumps(path))
finally:
    with_root.destroy()
"""
    try:
        result = subprocess.run([sys.executable, '-c', script], capture_output=True,
                                check=True, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        return json.loads(result.stdout)
    except (OSError, ValueError, subprocess.CalledProcessError):
        return ''


class GifAnimation:
    def __init__(self, pygame, path, max_size, *, byte_limit=48 * 1024 * 1024):
        from PIL import Image, ImageSequence

        self.frames = []
        self.frame_ends = []
        elapsed = 0
        with Image.open(path) as source:
            width, height = pygame.Rect(0, 0, *source.size).fit(
                pygame.Rect(0, 0, *max_size)).size
            size = max(1, width), max(1, height)
            limit = min(300, max(1, byte_limit // (size[0] * size[1] * 4)))
            for frame in ImageSequence.Iterator(source):
                rgba = frame.convert('RGBA').resize(size, Image.Resampling.BILINEAR)
                self.frames.append(pygame.image.frombytes(rgba.tobytes(), size, 'RGBA').convert_alpha())
                elapsed += max(20, int(frame.info.get('duration') or 100))
                self.frame_ends.append(elapsed)
                if len(self.frames) >= limit:
                    break
        self.started = pygame.time.get_ticks()

    def frame_at(self, now):
        elapsed = (now - self.started) % self.frame_ends[-1]
        return self.frames[bisect_right(self.frame_ends, elapsed)]


class AnnotationPicture:
    def __init__(self, pygame, path, max_size):
        self.pg = pygame
        self.animation = None
        if Path(path).suffix.lower() == '.gif':
            self.animation = GifAnimation(pygame, path, max_size, byte_limit=2 * 1024 * 1024)
        self.original = self.animation.frames[0] if self.animation else load_image(pygame, path, max_size)
        if self.original is None:
            raise ValueError('Không thể mở ảnh')
        self.size = self.original.get_size()
        self._last_source = self._last_frame = None

    def frame(self, size):
        source = self.animation.frame_at(self.pg.time.get_ticks()) if self.animation else self.original
        if source.get_size() == size:
            return source
        if self._last_source is not source or self._last_frame.get_size() != size:
            self._last_frame = self.pg.transform.smoothscale(source, size)
            self._last_source = source
        return self._last_frame


def load_annotation_picture(pygame, path, max_size):
    if path:
        try:
            return AnnotationPicture(pygame, path, max_size)
        except (ImportError, OSError, ValueError, pygame.error):
            pass
    return None


def picture_handles(rect):
    for name, point in (('nw', rect.topleft), ('n', rect.midtop), ('ne', rect.topright),
                        ('e', rect.midright), ('se', rect.bottomright), ('s', rect.midbottom),
                        ('sw', rect.bottomleft), ('w', rect.midleft)):
        yield name, point


def draw_picture_controls(pygame, surface, rect):
    color = (38, 134, 219)
    pygame.draw.rect(surface, color, rect, 1)
    for _, (x, y) in picture_handles(rect):
        pygame.draw.rect(surface, color, (x-4, y-4, 9, 9))


def resize_picture(rect, handle, dx, dy):
    result = rect.copy()
    if 'w' in handle:
        result.width = max(24, min(1200, rect.width-dx))
        result.right = rect.right
    if 'e' in handle:
        result.width = max(24, min(1200, rect.width+dx))
    if 'n' in handle:
        result.height = max(24, min(900, rect.height-dy))
        result.bottom = rect.bottom
    if 's' in handle:
        result.height = max(24, min(900, rect.height+dy))
    return result

def resolve_media(root, reference):
    if not reference or not root:
        return None
    root = Path(root).resolve()
    ref = Path(str(reference))
    candidates = [root / ref, root / 'images' / ref, root / 'audio' / ref, root / 'media' / ref, root / 'content_library' / ref, root / 'games_media' / ref]
    for candidate in candidates:
        path = candidate.resolve()
        if path.is_relative_to(root) and path.is_file():
            return path
    return None

def load_image(pygame, path, max_size):
    if not path:
        return None
    try:
        image = pygame.image.load(str(path)).convert_alpha()
        rect = image.get_rect().fit(pygame.Rect(0, 0, *max_size))
        return pygame.transform.smoothscale(image, (max(1,rect.width),max(1,rect.height)))
    except (pygame.error, OSError, ValueError):
        return None
