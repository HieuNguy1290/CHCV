"""Session timer and its fixed Pygame control."""
from contextvars import ContextVar
from math import ceil, pi, sin
from time import monotonic


DEFAULT_SECONDS = 30
DEFAULT_COLOR = '#F7B344'
TIMER_BACKGROUND = (152, 220, 197, 166)
ACTIVE_TIMER = ContextVar('exercise_cooldown', default=None)
TIME_EXPIRED = object()
READY_SECONDS = 3
SHAKE_SECONDS = .34
FLASH_SECONDS = .55
TIMED_PAUSE = 1


class QuestionTimeExpired(Exception):
    """Ask the SDL worker to finish this question without a submitted answer."""


def duration(value):
    try:
        return max(1, min(3599, int(value)))
    except (ValueError, TypeError, OverflowError):
        return DEFAULT_SECONDS


def format_remaining(seconds):
    if seconds < 60:
        return str(seconds)
    minutes, seconds = divmod(seconds, 60)
    return f'{minutes:02d}:{seconds:02d}'


class Cooldown:
    def __init__(self, settings, *, now=monotonic):
        self.seconds = duration(settings.get('cooldown_seconds'))
        color = str(settings.get('cooldown_color') or DEFAULT_COLOR)
        try:
            if len(color) != 7 or color[0] != '#':
                raise ValueError
            self.accent = tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))
        except ValueError:
            self.accent = (247, 179, 68)
        self.reduce_motion = bool(settings.get('reduce_motion', False))
        self.shake = bool(settings.get('cooldown_shake', True))
        self.flash = bool(settings.get('cooldown_flash', True))
        self.timed_questions = bool(settings.get('cooldown_per_question', False))
        self.now = now
        self.deadline = None
        self.ready_until = None
        self.hit = None
        self.offset = (0, 0)
        self.font = None
        self.ready_label = None
        self.tint = None
        self.labels = {}

    def begin_question(self):
        self.hit = None
        self.offset = (0, 0)
        if self.timed_questions:
            self.deadline = self.ready_until = None

    def blocks_answers(self):
        if not self.timed_questions:
            return False
        return self.deadline is None or not self.ready_until <= self.now() < self.deadline

    def handle(self, event):
        import pygame

        if self.hit is None or event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return False
        if not self.hit.collidepoint(event.pos):
            return False
        if not self.timed_questions and self.deadline is None:
            self.deadline = self.now() + self.seconds
        return True

    def _icon(self, surface, rect, scale=1):
        import pygame

        radius = max(2, round(11 * scale))
        x, y = rect.center
        ink = (34, 60, 86)
        pygame.draw.circle(surface, ink, (x, y + 1), radius, 2)
        pygame.draw.line(surface, ink, (x, y + 1), (x, y - round(radius * .55)), 2)
        pygame.draw.line(surface, ink, (x, y + 1), (x + round(radius * .5), y + 3), 2)
        pygame.draw.line(surface, ink, (x - 3, y - radius - 3), (x + 3, y - radius - 3), 2)

    def _number(self, surface, center, value, lift):
        import pygame

        text = format_remaining(value)
        if self.font is None:
            self.font = pygame.font.SysFont('arial', 32, bold=True)
        key = (text, value <= 3)
        if key not in self.labels:
            if len(self.labels) >= 8:
                self.labels.clear()
            self.labels[key] = tuple(self.font.render(text, True, color) for color in (
                (19, 38, 60), (53, 84, 110), self.accent if value <= 3 else (255, 255, 255)))
        back, edge, face = self.labels[key]
        pos = (center[0], center[1] - lift)
        rect = face.get_rect(center=pos)
        surface.blit(back, rect.move(2, 4))
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            surface.blit(edge, rect.move(dx, dy))
        surface.blit(face, rect)

    def draw(self, surface, badge):
        import pygame
        from tuhoc.exercises.exercise_gfx import draw_rect

        self.offset = (0, 0)
        now = self.now()
        if self.timed_questions and self.deadline is None:
            self.ready_until = now + READY_SECONDS
            self.deadline = self.ready_until + self.seconds
        if self.timed_questions and now < self.ready_until:
            self._draw_ready(surface, badge, self.ready_until - now)
            return
        if not self.timed_questions and self.deadline is not None and now - self.deadline >= .8:
            self.deadline = None
        active = self.deadline is not None
        rect = pygame.Rect(0, badge.bottom + 5, max(37, badge.width) if active else 37, 39 if active else 35)
        rect.centerx = badge.centerx
        self.hit = rect.copy()
        if not active:
            self._icon(surface, rect)
            return

        remaining = max(0, ceil(self.deadline - now))
        since_start = now - (self.deadline - self.seconds)
        since_tick = since_start if remaining == self.seconds else now - (self.deadline - remaining)
        if not self.timed_questions and since_start < .09 and not self.reduce_motion:
            self._icon(surface, rect, max(.15, 1 - since_start / .09))
        else:
            lift = 0
            if not self.reduce_motion:
                intro = .09 if remaining == self.seconds and not self.timed_questions else 0
                phase = max(0, min(1, (since_tick - intro) / .22))
                lift = round(7 * sin(pi * phase))
            draw_rect(surface, TIMER_BACKGROUND, rect, border_radius=9)
            self._number(surface, rect.center, remaining, lift)

        if remaining:
            return
        elapsed = now - self.deadline
        effect_duration = 0 if self.reduce_motion else max(
            SHAKE_SECONDS if self.shake else 0, FLASH_SECONDS if self.flash else 0)
        if self.timed_questions and elapsed >= effect_duration + TIMED_PAUSE:
            raise QuestionTimeExpired
        if self.reduce_motion:
            draw_rect(surface, self.accent, rect, width=2, border_radius=9)
            return
        if self.shake and elapsed < SHAKE_SECONDS:
            phase = elapsed / SHAKE_SECONDS
            self.offset = (round(6 * sin(phase * 4 * pi) * (1 - phase)), 0)
            if self.offset[0]:
                surface.blit(surface.copy(), self.offset)
                self.hit.move_ip(self.offset)
        if self.flash and elapsed < FLASH_SECONDS:
            if self.tint is None or self.tint.get_size() != surface.get_size():
                self.tint = pygame.Surface(surface.get_size())
                self.tint.fill(self.accent)
            self.tint.set_alpha(round(55 * sin(pi * elapsed / FLASH_SECONDS)))
            surface.blit(self.tint, (0, 0))

    def _draw_ready(self, surface, badge, remaining):
        import pygame
        from tuhoc.exercises.exercise_gfx import draw_rect

        if self.ready_label is None:
            from tuhoc.exercises.pygame_window_utils import vietnamese_font

            self.ready_label = vietnamese_font(pygame, 20, bold=True).render('Bắt đầu:', True, (21, 66, 53))
        number_width = 25
        content_width = self.ready_label.get_width() + 8 + number_width
        rect = pygame.Rect(0, badge.bottom + 5, max(badge.width, content_width + 22), 39)
        rect.centerx = badge.centerx
        self.hit = rect.copy()
        draw_rect(surface, TIMER_BACKGROUND, rect, border_radius=9)
        left = rect.centerx - content_width // 2
        surface.blit(self.ready_label, self.ready_label.get_rect(midleft=(left, rect.centery)))
        value = ceil(remaining)
        phase = min(1, (value - remaining) / .22)
        lift = 0 if self.reduce_motion else round(7 * sin(pi * phase))
        self._number(surface, (left + content_width - number_width // 2, rect.centery), value, lift)


def exercise_events():
    """Consume clock clicks before the current question gets them."""
    import pygame

    timer = ACTIVE_TIMER.get()
    for event in pygame.event.get():
        if timer is not None:
            if timer.blocks_answers():
                if event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP) and event.button in (1, 2, 3):
                    continue
                if event.type in (pygame.TEXTINPUT, pygame.TEXTEDITING):
                    continue
                if event.type in (pygame.KEYDOWN, pygame.KEYUP) and event.key != pygame.K_ESCAPE:
                    continue
            if timer.handle(event):
                continue
            if timer.offset != (0, 0) and hasattr(event, 'pos'):
                dx, dy = timer.offset
                attrs = {**event.dict, 'pos': (event.pos[0] - dx, event.pos[1] - dy)}
                event = pygame.event.Event(event.type, attrs)
        yield event
