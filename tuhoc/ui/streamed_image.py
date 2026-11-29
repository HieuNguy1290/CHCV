"""Decode animated annotations one frame ahead without creating UI objects."""
from concurrent.futures import ThreadPoolExecutor
from time import monotonic

from PIL import Image


_decoders = ThreadPoolExecutor(max_workers=2, thread_name_prefix='annotation-image')


def _frame(source, size):
    image = source.convert('RGBA')
    if image.size != size:
        image = image.resize(size, Image.Resampling.BILINEAR)
    return image, max(0.02, (source.info.get('duration') or 100) / 1000)


def _sequence(path, size):
    with Image.open(path) as source:
        index = 1
        while True:
            try:
                source.seek(index)
            except EOFError:
                source.seek(0)
                index = 0
            yield _frame(source, size)
            index += 1


class StreamedImage:
    def __init__(self, path, max_size):
        self.path = path
        with Image.open(path) as source:
            factor = min(1, max_size[0]/source.width, max_size[1]/source.height)
            self.size = tuple(max(1, round(value*factor)) for value in source.size)
            self.animated = getattr(source, 'is_animated', False)
            self._current, self._duration = _frame(source, self.size)
        self._sequence = self._pending = None
        self._deadline = 0

    def frame(self, *, visible=True):
        if not visible or not self.animated:
            return self._current
        now = monotonic()
        if self._sequence is None:
            self._sequence = _sequence(self.path, self.size)
            self._pending = _decoders.submit(next, self._sequence)
            self._deadline = now + self._duration
        elif now >= self._deadline and self._pending.done():
            try:
                self._current, self._duration = self._pending.result()
            except (OSError, ValueError, StopIteration):
                self.pause()
                self.animated = False
            else:
                self._deadline = now + self._duration
                self._pending = _decoders.submit(next, self._sequence)
        return self._current

    def pause(self):
        sequence, pending = self._sequence, self._pending
        self._sequence = self._pending = None
        if sequence is not None:
            if pending.cancel():
                sequence.close()
            else:
                pending.add_done_callback(lambda _: sequence.close())
