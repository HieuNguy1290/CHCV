"""Pillow rendering for decorative desktop theme layers."""
import math

from PIL import Image


def nine_slice(source, size, inset):
    width, height = size
    sw, sh = source.size
    inset = min(inset, (sw - 1) // 2, (sh - 1) // 2)
    x, y = min(inset, (width - 1) // 2), min(inset, (height - 1) // 2)
    sx, sy = (0, inset, sw - inset, sw), (0, inset, sh - inset, sh)
    dx, dy = (0, x, width - x, width), (0, y, height - y, height)
    image = Image.new('RGBA', size)
    for row in range(3):
        for col in range(3):
            w, h = dx[col + 1] - dx[col], dy[row + 1] - dy[row]
            if w and h:
                tile = source.crop((sx[col], sy[row], sx[col + 1], sy[row + 1]))
                image.paste(tile.resize((w, h), Image.Resampling.LANCZOS), (dx[col], dy[row]))
    return image


def button_frame(base, theme, state, motion, deco, elapsed):
    """Composite one frame in the README's 480 × 144 coordinate space."""
    states = motion['states']
    hovered = state == 'hover'
    timing = states['hover']['then_loop'] if hovered else states['idle']
    wave = (1 - math.cos(2 * math.pi * elapsed / timing['duration_ms'])) / 2
    frame = base.copy()

    def sprite(image, spec, opacity=1, scale=(1, 1), dy=0, angle=0):
        size = tuple(max(1, round(length * factor)) for length, factor in zip(spec['size'], scale))
        layer = image.resize(size, Image.Resampling.LANCZOS)
        if angle:
            layer = layer.rotate(angle, Image.Resampling.BICUBIC, expand=True)
        if opacity < 1:
            layer.putalpha(layer.getchannel('A').point(lambda alpha: round(alpha * opacity)))
        x, y = spec['center']
        frame.alpha_composite(layer, (round(x - layer.width / 2), round(y + dy - layer.height / 2)))

    def blend(bounds):
        start, end = bounds
        return start + (end - start) * wave

    pressed = state == 'pressed'
    if theme == 'dark':
        star = timing['star']
        scale = states['pressed']['star']['scale_to'] if pressed else blend(star['scale'])
        glow = states['hover']['glow']['opacity_to'] if hovered else blend(states['idle']['glow']['opacity'])
        sprite(deco[1], motion['glow'], glow)
        angle = -states['hover']['star']['rotate_deg'] if hovered else 0
        sprite(deco[0], motion['star'], blend(star['opacity']), (scale, scale), angle=angle)
    else:
        shadow = states['idle']['shadow']
        sx = (states['pressed']['shadow']['scale_x_to'] if pressed else
              states['hover']['shadow']['scale_x_to'] if hovered else blend(shadow['scale_x']))
        opacity = states['hover']['shadow']['opacity_to'] if hovered else blend(shadow['opacity'])
        dy = (states['pressed']['pyramid']['translate_y_to_px'] if pressed else
              blend(timing['pyramid']['translate_y_px']))
        sprite(deco[1], motion['shadow'], opacity, (sx, 1))
        sprite(deco[0], motion['pyramid'], dy=dy)
    return frame
