"""Offscreen Pygame review embedded in a Tk Frame; no SDL display or worker."""
from tuhoc.exercises.question_prompt import display_prompt
import logging
import math
import os
import re
import tkinter as tk
from pathlib import Path
from time import monotonic
from tkinter import messagebox

LOG = Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / 'TuHoc' / 'loi_ung_dung.log'

INK = (35, 52, 78)
GREEN = (33, 145, 101)
RED = (190, 55, 70)
GRAY = (95, 107, 115)
GOLD = (245, 178, 31)
LINE = (215, 227, 236)
PALE_GREEN = (226, 246, 235)
PALE_RED = (253, 234, 236)


def report_error(exc):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(filename=str(LOG), level=logging.ERROR, encoding='utf-8')
    logging.exception('Lỗi màn hình tra đáp án: %s', exc)


def available():
    try:
        import pygame
        from PIL import Image, ImageTk
        return True
    except ImportError:
        return False


def show_review(master, payload, on_action, **kwargs):
    if not available():
        messagebox.showerror('Thiếu thư viện', 'Thiếu thư viện pygame, hãy cài bằng pip install pygame', parent=master)
        return None
    try:
        panel = ReviewPanel(master, payload, on_action, **kwargs)
        panel.pack(fill='both', expand=True)
        return panel
    except Exception as exc:
        report_error(exc)
        messagebox.showerror('Lỗi tra đáp án', f'Không thể hiển thị kết quả: {exc}\nChi tiết: {LOG}', parent=master)
        return None


class ReviewPanel(tk.Frame):
    def __init__(self, master, payload, on_action, on_audio=None, **kwargs):
        super().__init__(master, bg='#f0f7fb', **kwargs)
        import pygame
        from PIL import Image, ImageTk
        from tuhoc.exercises.pygame_window_utils import vietnamese_font
        self.pg, self.Image, self.ImageTk = pygame, Image, ImageTk
        self.font_factory = lambda size, bold=False: vietnamese_font(pygame, size, bold)
        self.payload, self.on_action, self.on_audio = payload, on_action, on_audio
        self.rows = payload.get('rows', [])
        self.index, self.scroll, self.confirming = None, 0, False
        self.max_scroll = 0
        self.alive, self.job, self.surface, self.photo = True, None, None, None
        self.buttons = []
        self.media_cache = {}
        self.font_cache = {}
        self._fit_jobs = []
        self._scroll_job = None
        self._scroll_target = 0.0
        self._scroll_position = 0.0
        self._scroll_at = 0.0
        self._document_key = self._viewport = None
        self._content_photo = self._content_surface = None
        self._document_buttons = self._fixed_buttons = []
        # width/height nhỏ để canvas ăn theo chỗ được chia, không giữ mặc định 10c x 7c
        self.canvas = tk.Canvas(self, bg='#f0f7fb', highlightthickness=0, takefocus=1, width=320, height=240)
        self.canvas.pack(fill='both', expand=True)
        self.image_id = self.canvas.create_image(0, 0, anchor='nw')
        self.content_canvas = tk.Canvas(self.canvas, bg='#f0f7fb', highlightthickness=0, bd=0, yscrollincrement=1)
        self.content_id = self.content_canvas.create_image(0, 0, anchor='nw')
        self.track_id = self.canvas.create_line(0, 0, 0, 0, width=5, capstyle='round', fill='#d7e3ec')
        self.thumb_id = self.canvas.create_line(0, 0, 0, 0, width=5, capstyle='round', fill='#7494a9')
        self.canvas.bind('<Configure>', self._resize)
        for canvas in (self.canvas, self.content_canvas):
            canvas.bind('<Button-1>', self._click)
            canvas.bind('<MouseWheel>', self._wheel)
            canvas.bind('<Button-4>', lambda e: self._wheel(e, 1))
            canvas.bind('<Button-5>', lambda e: self._wheel(e, -1))
        self.canvas.bind('<KeyPress>', self._key)
        self.bind('<Destroy>', self._destroy, add='+')
        self.canvas.focus_set()
        self._bind_target = self._bind_id = None
        self._expand_chain()
        self._fit_jobs = [self.after(delay, self._fit_to_window) for delay in (50, 300)]
        try:
            host, _ = self._host()
            self._bind_target = host or self.winfo_toplevel()
            self._bind_id = self._bind_target.bind('<Configure>', self._fit_to_window, add='+')
        except tk.TclError:
            pass
        self._request_render()

    # ------------------------------------------------------------------ layout
    def _expand_chain(self):
        """Bắt mọi frame cha (tới cửa sổ chính) chiếm hết chỗ trống."""
        top = self.winfo_toplevel()
        w = self.master
        while w is not None and w is not top:
            try:
                mgr = w.winfo_manager()
                if mgr == 'pack':
                    w.pack_configure(fill='both', expand=True)
                elif mgr == 'grid':
                    info = w.grid_info()
                    w.master.rowconfigure(info['row'], weight=1)
                    w.master.columnconfigure(info['column'], weight=1)
                    w.grid_configure(sticky='nsew')
            except tk.TclError:
                pass
            w = w.master

    def _host(self):
        """Canvas cuộn của trang đang chứa panel (main.layout) và widget con trực tiếp của nó."""
        top = self.winfo_toplevel()
        child, w = self, self.master
        while w is not None and w is not top:
            if isinstance(w, tk.Canvas):
                return w, child
            child, w = w, w.master
        return None, None

    def _fit_to_window(self, event=None):
        """Đặt chiều cao canvas pygame vừa đúng phần còn trống của trang, không dư (để nút không tụt xuống)."""
        if not self.alive or not self.winfo_exists():
            return
        try:
            host, child = self._host()
            if host is not None:
                if host.winfo_height() <= 1:
                    return
                # khoảng cách từ đỉnh trang tới panel (tiêu đề...) không đổi khi trang cuộn
                offset = self.canvas.winfo_rooty() - child.winfo_rooty()
                avail = host.winfo_height() - offset - 20  # 16px lề dưới của trang
            else:
                top = self.winfo_toplevel()
                if top.winfo_height() <= 1:
                    return
                bottom = min(top.winfo_rooty() + top.winfo_height(), self.winfo_screenheight() - 48)
                avail = bottom - self.canvas.winfo_rooty() - 12
            if avail > 240 and abs(self.canvas.winfo_height() - avail) > 2:
                self.canvas.configure(height=int(avail))
        except tk.TclError:
            pass

    def _resize(self, event):
        self._request_render()

    def _destroy(self, event):
        if event.widget is not self:
            return
        self.alive = False
        if self._bind_target is not None:
            try: self._bind_target.unbind('<Configure>', self._bind_id)
            except tk.TclError: pass
            self._bind_target = self._bind_id = None
        for job in (self.job, self._scroll_job, *self._fit_jobs):
            if job is not None:
                try: self.after_cancel(job)
                except tk.TclError: pass
        self.job = None
        self.surface = self.photo = None
        self._content_surface = self._content_photo = None

    def _request_render(self):
        if self.alive and self.job is None:
            self.job = self.after_idle(self._tick)

    def _tick(self):
        self.job = None
        if not self.alive or not self.winfo_exists(): return
        try:
            self.render()
        except Exception as exc:
            self.alive = False
            report_error(exc)
            messagebox.showerror('Lỗi tra đáp án', f'{exc}\nChi tiết: {LOG}', parent=self)
            return

    # ------------------------------------------------------------------ drawing helpers
    def _font(self, size=19, bold=False):
        key = (max(11, int(size)), bold)
        if key not in self.font_cache:
            self.font_cache[key] = self.font_factory(*key)
        return self.font_cache[key]

    def _lines(self, value, font, width):
        """Wrap text, including tokens longer than the available width."""
        result = []
        for paragraph in str(value).split('\n'):
            line = ''
            for word in paragraph.split():
                candidate = (line + ' ' + word).strip()
                if font.size(candidate)[0] <= width:
                    line = candidate
                    continue
                if line: result.append(line); line = ''
                for char in word:
                    if line and font.size(line + char)[0] > width:
                        result.append(line); line = ''
                    line += char
            result.append(line)
        return result

    def _text(self, value, x, y, width, size=19, color=INK, bold=False):
        font = self._font(size, bold)
        for line in self._lines(value, font, max(20, width)):
            if line: self.surface.blit(font.render(line, True, color), (int(x), int(y)))
            y += font.get_height() + 6
        return y

    def _icon(self, kind, x, y, size, color):
        """Vẽ biểu tượng bằng hình học, không phụ thuộc font (font tiếng Việt thiếu ✓ ✕ ⭐ 🔊)."""
        pg, s = self.pg, self.surface
        x, y, size = int(x), int(y), max(8, int(size))
        t = max(2, size // 6)
        if kind == 'ok':
            pg.draw.lines(s, color, False, [(x + size * .08, y + size * .55), (x + size * .38, y + size * .85), (x + size * .92, y + size * .15)], t)
        elif kind == 'no':
            pg.draw.line(s, color, (x + size * .15, y + size * .15), (x + size * .85, y + size * .85), t)
            pg.draw.line(s, color, (x + size * .85, y + size * .15), (x + size * .15, y + size * .85), t)
        elif kind == 'wait':
            pg.draw.circle(s, color, (x + size // 2, y + size // 2), max(3, size // 2 - 1), 2)
        elif kind == 'star':
            cx, cy, r = x + size / 2, y + size / 2, size / 2
            pts = [(cx + (r if i % 2 == 0 else r * .45) * math.cos(-math.pi / 2 + i * math.pi / 5),
                    cy + (r if i % 2 == 0 else r * .45) * math.sin(-math.pi / 2 + i * math.pi / 5)) for i in range(10)]
            pg.draw.polygon(s, color, pts)
        elif kind == 'sound':
            pg.draw.polygon(s, color, [(x, y + size * .35), (x + size * .3, y + size * .35), (x + size * .6, y + size * .1),
                                       (x + size * .6, y + size * .9), (x + size * .3, y + size * .65), (x, y + size * .65)])
            pg.draw.arc(s, color, (x + size * .45, y + size * .2, size * .5, size * .6), -1.0, 1.0, 2)

    def _marked(self, mark, value, x, y, width, size=19, color=INK, bold=False):
        """Dòng chữ có biểu tượng ở đầu; mark=None vẫn chừa chỗ để các dòng thẳng hàng."""
        box = self._font(size, bold).get_height()
        if mark: self._icon(mark, x, y + 3, box - 6, color)
        return self._text(value, x + box + 6, y, width - box - 6, size, color, bold)

    def _stars(self, count, x, y, size=34):
        for i in range(count):
            self._icon('star', x + i * (size + 8), y, size, GOLD)
        return y + size

    def _button(self, name, title, rect, disabled=False, icon=None):
        pg = self.pg
        r = pg.Rect(*(int(v) for v in rect))
        primary = name in ('review', 'next', 'confirm_back')
        fill = (237, 243, 247) if disabled else GREEN if primary else 'white'
        ink = (111, 130, 149) if disabled else 'white' if primary else INK
        self._card(r, fill, fill if primary and not disabled else LINE)
        size = 15
        font = self._font(size, True)
        while size > 11 and font.size(title)[0] > r.width - (26 if icon else 8):
            size -= 1
            font = self._font(size, True)
        label = font.render(title, True, ink)
        lr = label.get_rect(center=r.center)
        if icon:
            isz = font.get_height() - 2
            lr.centerx += (isz + 8) // 2
            self._icon(icon, lr.left - isz - 8, r.centery - isz // 2, isz, ink)
        self.surface.blit(label, lr)
        if not disabled: self.buttons.append((name, r))

    def _image(self, path, x, y, width, height):
        if not path:
            return False
        key = str(path), width, height
        if key not in self.media_cache:
            try:
                source = self.pg.image.load(str(path))
                size = source.get_rect().fit(self.pg.Rect(0, 0, width, height)).size
                image = self.pg.transform.smoothscale(source, tuple(max(1, n) for n in size))
            except (OSError, ValueError, self.pg.error):
                image = None
            if len(self.media_cache) >= 32:
                self.media_cache.pop(next(iter(self.media_cache)))
            self.media_cache[key] = image
        image = self.media_cache[key]
        if image is None:
            return False
        self.surface.blit(image, image.get_rect(center=(int(x + width / 2), int(y + height / 2))))
        return True

    def _card(self, rect, fill='white', border=LINE):
        self.pg.draw.rect(self.surface, fill, rect, border_radius=12)
        self.pg.draw.rect(self.surface, border, rect, 1, border_radius=12)

    def _answer_card(self, label, y, w, state=None, note=''):
        color = GREEN if state is True else RED if state is False else INK
        fill = PALE_GREEN if state is True else PALE_RED if state is False else 'white'
        size = 18
        rows = self._lines(label, self._font(size), w - 106)
        height = len(rows) * (self._font(size).get_height() + 6) + (23 if note else 0) + 20
        self._card(self.pg.Rect(29, y, w - 58, height), fill, color if state is not None else LINE)
        end = self._marked('ok' if state is True else 'no' if state is False else None,
                           label, 40, y + 9, w - 82, size, color)
        if note:
            self._text(note, 65, end, w - 94, 14, color, True)
        return y + height + 8

    def _matching_pair(self, q, pair, y, w, valid):
        color = GREEN if valid else RED
        half = (w - 106) // 2
        paths = q.get('_matching_images') or {}
        lines = [self._lines(token, self._font(18), half - 20) if not token.startswith('img:') else [] for token in pair]
        height = max([62, *(len(parts) * (self._font(18).get_height() + 6) + 24 for parts in lines)])
        if any(token.startswith('img:') for token in pair):
            height = max(height, 106)
        for token, x in zip(pair, (30, w - 30 - half)):
            self._card(self.pg.Rect(x, y, half, height), PALE_GREEN if valid else PALE_RED, color)
            if token.startswith('img:'):
                if not self._image(paths.get(token), x + 8, y + 8, half - 16, height - 16):
                    self._text('Ảnh chưa có', x + 10, y + 14, half - 20, 16, GRAY)
            else:
                self._text(token, x + 10, y + 10, half - 20, 18)
        self._icon('ok' if valid else 'no', w // 2 - 10, y + height // 2 - 10, 20, color)
        return y + height + 8

    def _draw_inline_answer(self, template, given, expected, y, w, *, exact=False):
        from tuhoc.exercises.image_sentence_extension import split_text

        pg = self.pg
        font = self._font(19)
        left, right = 44, w - 44
        line_h = font.get_height() + 17
        items, x, row = [], left, 0
        for kind, value in split_text(template):
            if kind == 'slot':
                value = int(value)
                label = str(given[value]).strip() if value < len(given) else ''
                target = str(expected[value]).strip() if value < len(expected) else ''
                valid = bool(label) and (label == target if exact else label.casefold() == target.casefold())
                tokens = [(label or '…', valid)]
            else:
                tokens = [(piece, None) for piece in re.findall(r'\n|[^\S\n]+|[^\s]+', value)]
            for label, valid in tokens:
                if label == '\n':
                    x, row = left, row + 1
                    continue
                padding = 24 if valid is not None else 0
                for part in self._lines(label, font, right - left - padding) if label.strip() else [label]:
                    width = font.size(part)[0] + padding
                    if x > left and x + width > right:
                        x, row = left, row + 1
                    if x == left and not part.strip():
                        continue
                    items.append((part, valid, x, row, width))
                    x += width + (4 if valid is not None else 0)
        height = (row + 1) * line_h + 16
        self._card(pg.Rect(29, y, w - 58, height))
        for part, valid, x, row, width in items:
            top = y + 8 + row * line_h
            color = INK
            if valid is not None:
                color = GREEN if valid else RED
                self._card(pg.Rect(x, top, width, line_h - 3), PALE_GREEN if valid else PALE_RED, color)
                x += 12
            self.surface.blit(font.render(part, True, color), (x, top + 4))
        return y + height + 8

    # ------------------------------------------------------------------ dạng "nghe và chọn hình"
    def _draw_image_options(self, q, answer, y, w):
        """Lưới hình đáp án: viền xanh = đáp án đúng, viền đỏ = hình bạn chọn sai."""
        pg = self.pg
        opts = []
        for opt in q.get('image_options') or []:
            ref = str(opt.get('image', '') if isinstance(opt, dict) else opt).strip()
            label = str(opt.get('label', '') or '').strip() if isinstance(opt, dict) else ''
            if ref: opts.append((ref, label))
        if not opts:
            return self._text('Bài làm: ' + str(answer or ''), 35, y, w - 70, 18) + 8
        accepted = q.get('accepted_answers') or [q.get('answer', '')]
        if isinstance(accepted, str): accepted = accepted.split('|')
        accepted = {str(a).strip() for a in accepted}
        picked = {str(x).strip() for x in answer} if isinstance(answer, (tuple, list, set)) else {str(answer or '').strip()}
        picked.discard('')
        files = q.get('_choice_images') or {}
        cols = min(3 if w >= 600 else 2, len(opts))
        gap, left = 12, 29
        cw = max(90, (w - 58 - gap * (cols - 1)) // cols)
        ih = 120
        label_font = self._font(16)
        label_height = max(len(self._lines(label, label_font, cw - 20)) for _, label in opts)
        ch = ih + label_height * (label_font.get_height() + 6) + 25
        for i, (ref, label) in enumerate(opts):
            r, c = divmod(i, cols)
            x, top = left + c * (cw + gap), int(y + r * (ch + gap))
            right, chosen = ref in accepted, ref in picked
            color = GREEN if right else RED if chosen else (200, 210, 222)
            box = pg.Rect(x, top, cw, ch)
            pg.draw.rect(self.surface, 'white', box, border_radius=12)
            pg.draw.rect(self.surface, color, box, 4 if (right or chosen) else 2, border_radius=12)
            path = files.get(ref) or (ref if Path(ref).is_file() else '')
            if path:
                self._image(path, x + 8, top + 8, cw - 16, ih)
            else:
                self._text('(không có hình)', x + 10, top + ih // 2, cw - 20, 15, GRAY)
            self._text(label or chr(65 + i), x + 10, top + ih + 12, cw - 20, 16, color if (right or chosen) else INK)
            if right:
                self._icon('ok', x + cw - 30, top + 8, 22, GREEN)
            elif chosen:
                self._icon('no', x + cw - 30, top + 8, 22, RED)
        rows = (len(opts) + cols - 1) // cols
        y = int(y + rows * (ch + gap)) + 4
        if not picked:
            y = self._text('Bạn chưa chọn hình nào.', 35, y, w - 70, 17, GRAY) + 6
        return y

    # ------------------------------------------------------------------ dạng "hoàn thành câu"
    def _draw_gaps(self, q, answer, y, w):
        """Vẽ câu/hội thoại/đoạn văn với bài làm của học sinh nằm trong từng ô trống
        (xanh = đúng, đỏ = sai) theo đúng cách tách từ của new_exercise_runtime."""
        from tuhoc.exercises.new_exercise_runtime import gaps, expected
        from tuhoc.exercises.review_normalize import normalize
        parts = gaps(q)
        exp = expected(q) or []
        if not exp:
            return None
        if isinstance(answer, (list, tuple)):
            given = [str(a).strip() for a in answer]
        elif answer:
            given = [p.strip() for p in str(answer).split('|')]
        else:
            given = []
        given += [''] * (len(exp) - len(given))
        oks = [bool(g) and normalize(g) == normalize(e) for g, e in zip(given, exp)]

        pg = self.pg
        font = self._font(21)
        fh = font.get_height()
        box_h, line_h = fh + 10, fh + 18
        card_x, card_w = 20, w - 40
        inner_w = card_w - 32
        space = font.size(' ')[0]
        dialogue = q.get('dialogue') or []
        items, cx, cy, slot = [], 0, 0, 0
        for j, (source, indices) in enumerate(parts):
            hidden = set(indices)
            if q.get('type') == 'conversation_gaps' and j < len(dialogue):
                prefix = str(dialogue[j].get('speaker', '')) + ': '
                items.append(('s', prefix, cx, cy, font.size(prefix)[0], None))
                cx += font.size(prefix)[0]
            for i, m in enumerate(re.finditer(r'\S+', source)):
                token = m.group()
                if i in hidden and slot < len(exp):
                    label = given[slot] or '—'
                    for part in self._lines(label, font, inner_w - 24):
                        bw = max(64, font.size(part)[0] + 24)
                        if cx and cx + bw > inner_w: cx, cy = 0, cy + line_h
                        items.append(('b', part, cx, cy, bw, oks[slot]))
                        cx += bw + 8
                    slot += 1
                else:
                    for part in self._lines(token, font, inner_w):
                        ww = font.size(part)[0]
                        if cx and cx + ww > inner_w: cx, cy = 0, cy + line_h
                        items.append(('t', part, cx, cy, ww, None))
                        cx += ww + space
            if j < len(parts) - 1:
                cx, cy = 0, cy + line_h + (6 if q.get('type') == 'conversation_gaps' else 0)
        info = '' if all(oks) else 'Đáp án đúng: ' + ' | '.join(exp)
        small = self._font(17)
        info_lines = self._lines(info, small, inner_w) if info else []
        card_h = cy + line_h + 16 + (len(info_lines) * (small.get_height() + 6) + 4 if info_lines else 0)

        pg.draw.rect(self.surface, (255, 255, 255), (card_x, int(y), card_w, int(card_h)), border_radius=14)
        ox, oy = card_x + 16, int(y) + 14
        for kind, label, ix, iy, bw, ok in items:
            if kind in ('t', 's'):
                color = (33, 104, 176) if kind == 's' else INK
                self.surface.blit(font.render(label, True, color), (ox + ix, oy + iy + (box_h - fh) // 2))
            else:
                col = GREEN if ok else RED
                r = pg.Rect(ox + ix, oy + iy, bw, box_h)
                pg.draw.rect(self.surface, (222, 243, 231) if ok else (251, 226, 229), r, border_radius=8)
                pg.draw.rect(self.surface, col, r, width=2, border_radius=8)
                img = font.render(label, True, col)
                self.surface.blit(img, img.get_rect(center=r.center))
        if info_lines:
            self._text(info, ox, oy + cy + line_h + 2, inner_w, 17, GREEN)
        return y + card_h + 12

    def _draw_summary(self, y, w, viewport):
        pg = self.pg
        total = int(self.payload.get('total', 0))
        correct = int(self.payload.get('correct', 0))
        pending = sum(row.get('correct') is None for row in self.rows)
        wrong = max(0, total - correct - pending)
        stars = int(self.payload.get('stars', 0) or 0)
        percent = correct / max(total, 1)
        self._card(pg.Rect(22, y, w - 44, 108), (34, 58, 87))
        self._text(f'{percent:.0%}', 38, y + 13, w - 76, 35, 'white', True)
        self._text(f'{correct}/{total} câu đúng', 40, y + 61, w - 80, 18, (213, 231, 244))
        if stars:
            self._stars(stars, w - 42 - stars * 30, y + 27, 22)
        track = pg.Rect(40, y + 92, w - 80, 6)
        pg.draw.rect(self.surface, (81, 104, 130), track, border_radius=3)
        for start, count, color in ((0, correct, GREEN), (correct, wrong, RED)):
            left = round(track.width * start / max(total, 1))
            end = round(track.width * (start + count) / max(total, 1))
            if end > left:
                pg.draw.rect(self.surface, color, (track.x + left, track.y, end - left, track.height))
        y += 122
        metrics = [('Câu đúng', str(correct), GREEN), ('Câu sai', str(wrong), RED),
                   ('Thời gian', str(self.payload.get('duration') or '—'), INK),
                   ('Sao đạt được', str(stars), INK)]
        if pending:
            metrics.append(('Chờ đánh giá', str(pending), GRAY))
        cols = 4 if w >= 590 else 2
        cell_width = (w - 44 - (cols - 1) * 8) // cols
        for i, (label, value, color) in enumerate(metrics):
            row, col = divmod(i, cols)
            x, top = 22 + col * (cell_width + 8), y + row * 77
            self._card(pg.Rect(x, top, cell_width, 69))
            self._text(label, x + 10, top + 8, cell_width - 20, 14, GRAY)
            self._text(value, x + 10, top + 29, cell_width - 20, 21, color, True)
        y += ((len(metrics) + cols - 1) // cols) * 77 + 8

        wrong_indices = [i for i, row in enumerate(self.rows) if row.get('correct') is not None and not row['correct']]
        if wrong_indices:
            y = self._text('Câu cần ôn lại', 30, y, w - 60, 20, INK, True) + 8
            columns = max(1, (w - 60) // 54)
            for j, i in enumerate(wrong_indices):
                row, col = divmod(j, columns)
                rect = pg.Rect(30 + col * 54, y + row * 42, 46, 35)
                self._card(rect, PALE_RED, RED)
                label = self._font(16, True).render(str(i + 1), True, RED)
                self.surface.blit(label, label.get_rect(center=rect.center))
                hit = rect.clip(viewport)
                if hit.width and hit.height:
                    self.buttons.append((('jump', i), hit))
            y += ((len(wrong_indices) + columns - 1) // columns) * 42 + 10
        insights = self.payload.get('insights') or {}
        by_type = insights.get('by_type') or []
        if by_type:
            y = self._text('Kết quả theo dạng bài', 30, y, w - 60, 20, INK, True) + 4
            for item in by_type:
                n = max(0, int(item.get('total', 0)))
                good = max(0, min(n, int(item.get('correct', 0))))
                label_end = self._text(f"{item.get('name', '')} · {good}/{n}", 39, y + 8, w - 78, 16)
                bar = pg.Rect(40, label_end + 2, w - 80, 7)
                pg.draw.rect(self.surface, LINE, bar, border_radius=3)
                progress = round(bar.width * good / max(1, n))
                if progress:
                    pg.draw.rect(self.surface, GREEN, (bar.x, bar.y, progress, bar.height), border_radius=3)
                y = bar.bottom + 9
            y += 12

        for value in (self.payload.get('message'), self.payload.get('unlock')):
            if value:
                y = self._text(value, 30, y, w - 60, 16, GRAY) + 7
        return y

    def _draw_question(self, y, w, h, viewport):
        pg = self.pg
        row = self.rows[self.index]
        q = row.get('question') or {}
        answer = row.get('answer')
        ok = row.get('correct')

        state = 'Chờ đánh giá' if ok is None else 'ĐÚNG' if ok else 'SAI'
        if not ok and 'response' in row and row['response'] is None:
            state = 'HẾT GIỜ'
        mark = 'wait' if ok is None else 'ok' if ok else 'no'
        color = GRAY if ok is None else GREEN if ok else RED
        self._card(pg.Rect(29, y, w - 58, 43), PALE_GREEN if ok else PALE_RED if ok is not None else 'white')
        y = self._marked(mark, state, 41, y + 9, w - 82, 19, color, True) + 16
        y = self._text(display_prompt(q), 29, y, w - 58, 23, bold=True) + 10
        if q.get('passage'):
            y = self._text(q['passage'], 29, y, w - 58, 19) + 12

        image = q.get('_pygame_image') or q.get('image')
        if image:
            ih = min(360, max(160, (w - 58) // 2))
            if self._image(image, 29, y, w - 58, ih):
                y += ih + 12
            else:
                y = self._text('Ảnh câu hỏi chưa có', 29, y, w - 58, 16, GRAY) + 8

        if q.get('audio') and self.on_audio:
            self._button('audio', 'NGHE LẠI', (29, y, min(160, w - 58), 39), icon='sound')
            action, rect = self.buttons.pop()
            if rect.colliderect(viewport):
                self.buttons.append((action, rect.clip(viewport)))
            y += 50

        kind = q.get('type', '')
        if kind == 'matching':
            from tuhoc.exercises.matching_widget import parse_pairs
            opts = q.get('options') or []
            if isinstance(opts, str):
                opts = [v.strip() for v in opts.split('|') if v.strip()]
            pairs = parse_pairs(opts)
            actual = row.get('response', answer)
            actual = actual if isinstance(actual, dict) else {}
            for i, (left, right) in enumerate(pairs):
                picked = actual.get(i, actual.get(str(i)))
                if isinstance(picked, int) and 0 <= picked < len(pairs):
                    y = self._matching_pair(q, (left, pairs[picked][1]), y, w, picked == i)
                if picked != i:
                    y = self._text('Cặp đúng', 35, y, w - 70, 15, GREEN, True)
                    y = self._matching_pair(q, (left, right), y, w, True)
            if not pairs:
                y = self._text('Không có cặp nối.', 35, y, w - 70)
        elif kind in ('listening_image_choice', 'image_multi_choice'):
            y = self._draw_image_options(q, row.get('response', answer), y, w)
        elif kind in ('sentence_gaps', 'conversation_gaps', 'passage_gaps'):
            new_y = None
            if kind in ('sentence_gaps', 'conversation_gaps', 'passage_gaps'):
                try:
                    new_y = self._draw_gaps(q, answer, y, w)
                except Exception as exc:  # không để lỗi riêng dạng này làm sập cả màn hình
                    report_error(exc)
            if new_y is not None:
                y = new_y
            else:
                from tuhoc.exercises.new_exercise_review import draw
                content_height = max(200, h // 2)
                draw(self.surface, q, answer, y=int(y), height=content_height, scroll=0, area=pg.Rect(20, int(y), w - 40, content_height))
                y += content_height + 12
        else:
            opts = q.get('options') or []
            shown_correct_choice = False
            if isinstance(opts, str):
                opts = [v.strip() for v in opts.split('|') if v.strip()]
            choice_kinds = ('choice', 'true_false', 'listening', 'listening_choice', 'picture_choice',
                            'text_multi_select', 'image_multi_select', 'audio_multi_select', 'image_underline_choice',
                            'dropdown_fill_blank')
            if kind in choice_kinds and opts and not q.get('blank_answers'):
                from tuhoc.exercises.review_normalize import normalize
                accepted = q.get('answers') or q.get('accepted_answers') or [q.get('answer', '')]
                if isinstance(accepted, str):
                    accepted = accepted.split('|')
                response = row.get('response', answer)
                values = response if isinstance(response, (list, tuple, set)) else [response]
                exact = kind in ('text_multi_select', 'image_multi_select', 'audio_multi_select',
                                 'image_underline_choice', 'dropdown_fill_blank')
                key = (lambda value: str(value).strip()) if exact else normalize
                correct_values, selected_values = set(map(key, accepted)), set(map(key, values))
                for i, opt in enumerate(opts):
                    right = key(opt) in correct_values
                    chosen = key(opt) in selected_values
                    shown_correct_choice |= right
                    y = self._answer_card(f'{chr(65 + i)}. {opt}', y, w, True if right else False if chosen else None,
                                          'Bạn đã chọn' if chosen else 'Đáp án đúng' if right else '')
            elif kind == 'multi_fill_blanks':
                import re as _re
                def _mfb(values):
                    return _re.sub(r'\[\[(\d+)\]\]', lambda m: (str(values[int(m.group(1)) - 1]).strip() or '....') if 0 < int(m.group(1)) <= len(values) else '....', str(q.get('blank_text', ''))).replace('\n', '  /  ')
                given = [x.strip() for x in str(answer or '').split(' | ')] if answer else []
                y = self._answer_card('Bài làm: ' + _mfb(given), y, w, ok)
                if ok is False:
                    y = self._text('Đáp án đúng: ' + _mfb(q.get('blank_answers') or []), 35, y, w - 70, 18, GREEN) + 8
            elif kind in ('image_sentence_fill', 'image_letter_pick', 'inline_dropdown_fill') or (
                    kind == 'dropdown_fill_blank' and q.get('blank_answers')):
                from tuhoc.exercises.image_sentence_extension import fill_text, expected as isf_expected
                response = row.get('response', answer)
                given = response if isinstance(response, (list, tuple)) else str(answer or '').split(' | ')
                template = q
                if kind == 'dropdown_fill_blank' and not q.get('blank_text'):
                    from tuhoc.exercises.dropdown_inline_logic import display_text
                    template = {**q, 'blank_text': display_text(q.get('prompt'))}
                correct = isf_expected(q)
                y = self._text('Bài làm', 35, y, w - 70, 17, INK, True)
                y = self._draw_inline_answer(fill_text(template, []), given, correct, y, w,
                                             exact=kind == 'dropdown_fill_blank')
                if ok is False:
                    y = self._answer_card('Đáp án đúng: ' + fill_text(template, correct), y, w, True)
                for i, options in enumerate(q.get('blank_options') or []):
                    y = self._text(f'Ô {i + 1}: ' + ' · '.join(map(str, options)), 35, y, w - 70, 16, GRAY) + 4
                if q.get('distractors'):
                    y = self._text('Từ có thể chọn: ' + ' · '.join(map(str, q['distractors'])), 35, y, w - 70, 16, GRAY) + 4
            elif kind == 'picture_missing_letters':
                word = str(q.get('answer', ''))
                given = str(answer or '')
                hidden = {i for i in q.get('hidden_indices', []) if isinstance(i, int)}
                template = ' '.join('....' if i in hidden else letter for i, letter in enumerate(word))
                y = self._draw_inline_answer(template,
                                             [given[i] if i < len(given) else '' for i in range(len(word)) if i in hidden],
                                             [letter for i, letter in enumerate(word) if i in hidden], y, w)
            elif kind == 'sentence_underline_words':
                response = row.get('response')
                if isinstance(response, (list, tuple, set)):
                    from tuhoc.exercises.underline_extension import TOKEN, expected
                    source = str(q.get('source_text', ''))
                    indices = set(expected(q))
                    selected = set(response)
                    words = TOKEN.findall(source)
                    y = self._text(source, 35, y, w - 70, 19) + 8
                    for i in sorted(indices | selected):
                        if 0 <= i < len(words):
                            y = self._answer_card(f'Từ {i + 1} · {words[i]}', y, w, i in indices,
                                                  'Bạn đã chọn' if i in selected else 'Đáp án đúng')
                else:
                    y = self._answer_card('Bài làm: ' + str(answer or 'Chưa trả lời'), y, w, ok)
            else:
                if opts:
                    y = self._text('Các lựa chọn: ' + ' · '.join(map(str, opts)), 35, y, w - 70, 17) + 8
                if q.get('source_text'):
                    y = self._text(q['source_text'], 35, y, w - 70, 19) + 8
                y = self._answer_card('Bài làm: ' + str(answer if answer not in (None, '') else 'Chưa trả lời'), y, w, ok)
            if ok is False and not shown_correct_choice and kind not in ('image_sentence_fill', 'image_letter_pick', 'inline_dropdown_fill',
                                            'multi_fill_blanks', 'sentence_underline_words') and not (
                    kind == 'dropdown_fill_blank' and q.get('blank_answers')):
                expected_value = str(q.get('answer', ''))
                if kind == 'order' and '|' in expected_value:
                    parts = [v.strip() for v in expected_value.split('|') if v.strip()]
                    tiles = q.get('options') or []
                    if isinstance(tiles, str):
                        tiles = [v.strip() for v in tiles.split('|') if v.strip()]
                    expected_value = (''.join(parts) if tiles and all(len(str(v).strip()) == 1 for v in tiles)
                                      else ' '.join(parts))
                y = self._answer_card('Đáp án đúng: ' + expected_value, y, w, True)

        return y + 12

    def _to_photo(self, surface):
        image = self.Image.frombytes('RGB', surface.get_size(), self.pg.image.tobytes(surface, 'RGB'))
        return self.ImageTk.PhotoImage(image, master=self.canvas)

    def _paint_document(self, w, h, height, offset=0):
        previous_surface, previous_buttons = self.surface, self.buttons
        surface = self.pg.Surface((w, height))
        self.surface, self.buttons = surface, []
        try:
            surface.fill((240, 247, 251))
            margin = 20 if self.index is None else 15
            clip = self.pg.Rect(margin, 0, w - 2 * margin, height)
            surface.set_clip(clip)
            if self.index is None:
                end = self._draw_summary(-offset, w, clip)
            else:
                end = self._draw_question(10 - offset, w, h, clip)
            surface.set_clip(None)
            return surface, self.buttons, end + offset
        finally:
            self.surface, self.buttons = previous_surface, previous_buttons

    def _build_document(self, w, h):
        key = self.index, w, h
        if key == self._document_key:
            return
        view_h = self._viewport.height
        surface, buttons, end = self._paint_document(w, h, view_h)
        height = max(view_h, int(end))
        self.max_scroll = height - view_h
        # Long imported passages should not allocate an unbounded Tk image.
        self._overflow = w * height > 8_000_000
        if height > view_h and not self._overflow:
            surface, buttons, _ = self._paint_document(w, h, height)
        self._content_height = height
        self._content_surface, self._document_buttons = surface, buttons
        self._content_photo = self._to_photo(surface)
        self.content_canvas.itemconfigure(self.content_id, image=self._content_photo)
        self.content_canvas.coords(self.content_id, 0, 0)
        self.content_canvas.configure(scrollregion=(0, 0, w, height))
        self._document_key = key

    def _sync_scroll(self):
        if self._viewport is None or self.confirming:
            return
        view = self._viewport
        self.scroll = max(0, min(self.max_scroll, int(self.scroll)))
        offset = self.scroll
        if self._overflow:
            w, h = self._document_key[1:]
            surface, self._document_buttons, _ = self._paint_document(w, h, view.height, offset)
            self._content_surface = surface
            self._content_photo = self._to_photo(surface)
            self.content_canvas.itemconfigure(self.content_id, image=self._content_photo)
            self.content_canvas.coords(self.content_id, 0, offset)
            offset = 0
        self.content_canvas.yview_moveto(self.scroll / self._content_height)
        self.buttons = list(self._fixed_buttons)
        for action, rect in self._document_buttons:
            hit = rect.move(0, view.top - offset).clip(view)
            if hit.width and hit.height:
                self.buttons.append((action, hit))
        show_track = self.max_scroll > 0 and view.height > 20
        for item in (self.track_id, self.thumb_id):
            self.canvas.itemconfigure(item, state='normal' if show_track else 'hidden')
        if show_track:
            x = view.right - 10
            thumb_h = max(18, round(view.height ** 2 / self._content_height))
            top = view.top + round((view.height - thumb_h) * self.scroll / self.max_scroll)
            self.canvas.coords(self.track_id, x, view.top + 3, x, view.bottom - 3)
            self.canvas.coords(self.thumb_id, x, top + 3, x, top + thumb_h - 3)

    # ------------------------------------------------------------------ render
    def render(self):
        pg = self.pg
        w, h = max(320, self.canvas.winfo_width()), max(240, self.canvas.winfo_height())
        viewport = pg.Rect(0, 105 if self.index is None else 96, w, 1)
        viewport.height = max(1, h - 88 - viewport.top)
        self._viewport = viewport
        self._build_document(w, h)
        self.surface = pg.Surface((w, h))
        self.surface.fill((240, 247, 251))
        self.buttons = []
        pg.draw.rect(self.surface, (35, 52, 78), (0, 0, w, 83))
        title = 'KẾT QUẢ LEVEL' if self.index is None else f'TRA ĐÁP ÁN  •  Câu {self.index+1}/{len(self.rows)}'
        self._text(title, 24, 19, w - 48, min(28, max(18, w // 32)), 'white', True)

        # Cố định vị trí thanh nút ở đáy màn hình
        btn_height = 48
        btn_y = h - btn_height - 24

        if self.index is None:
            names = [('review', 'TRA ĐÁP ÁN'), ('back', 'VỀ BÀI HỌC'), ('retry', 'LÀM LẠI')]
            bw = max(80, (w - 48 - 16 * (len(names) - 1)) // len(names))
            for i, (name, label) in enumerate(names):
                self._button(name, label, (24 + i * (bw + 16), btn_y, bw, btn_height), name == 'review' and not self.rows)
        else:
            labels = [('prev', '← TRƯỚC'), ('summary', 'TỔNG KẾT'), ('next', 'TIẾP →'), ('back', 'VỀ BÀI HỌC')]
            bw = max(65, (w - 32 - 8 * 3) // 4)
            for i, (name, label) in enumerate(labels):
                self._button(name, label, (16 + i * (bw + 8), btn_y, bw, btn_height), (name == 'prev' and self.index == 0) or (name == 'next' and self.index == len(self.rows) - 1))

        self._fixed_buttons = list(self.buttons)
        if self.confirming:
            self.content_canvas.place_forget()
            self.canvas.itemconfigure(self.track_id, state='hidden')
            self.canvas.itemconfigure(self.thumb_id, state='hidden')
            offset = 0 if self._overflow else min(self.scroll, self.max_scroll)
            self.surface.blit(self._content_surface, viewport.topleft,
                              (0, offset, viewport.width, viewport.height))
        else:
            self.content_canvas.place(x=viewport.x, y=viewport.y, width=viewport.width - 15, height=viewport.height)
            self._sync_scroll()

        if self.confirming:
            overlay = pg.Surface((w, h), pg.SRCALPHA)
            overlay.fill((15, 25, 40, 170))
            self.surface.blit(overlay, (0, 0))
            rect = pg.Rect(max(8, w // 2 - 220), max(10, h // 2 - 100), min(440, w - 16), 200)
            pg.draw.rect(self.surface, 'white', rect, border_radius=15)
            self._text('Bạn muốn về bài học?', rect.x + 18, rect.y + 30, rect.width - 36, 22, bold=True)
            self.buttons = []
            self._button('cancel', 'Ở LẠI', (rect.x + 18, rect.bottom - 68, (rect.width - 48) // 2, 48))
            self._button('confirm_back', 'VỀ BÀI HỌC', (rect.centerx + 6, rect.bottom - 68, (rect.width - 48) // 2, 48))

        self.photo = self._to_photo(self.surface)
        self.canvas.itemconfigure(self.image_id, image=self.photo)

    # ------------------------------------------------------------------ input
    def _stop_scroll(self):
        if self._scroll_job is not None:
            self.after_cancel(self._scroll_job)
            self._scroll_job = None
        self._scroll_position = self._scroll_target = float(self.scroll)

    def _animate_scroll(self):
        self._scroll_job = None
        if not self.alive or self.confirming:
            return
        now = monotonic()
        self._scroll_target = min(self._scroll_target, self.max_scroll)
        delta = self._scroll_target - self._scroll_position
        if abs(delta) < 1 or self._overflow:
            self._scroll_position = self._scroll_target
        else:
            self._scroll_position += delta * (1 - math.exp(-24 * (now - self._scroll_at)))
        self._scroll_at = now
        next_scroll = round(self._scroll_position)
        if next_scroll != self.scroll:
            self.scroll = next_scroll
            self._sync_scroll()
        if self._scroll_position != self._scroll_target:
            self._scroll_job = self.after(16, self._animate_scroll)

    def _scroll_by(self, amount):
        if self.confirming or not self.max_scroll:
            return
        if self._scroll_job is None:
            self._scroll_position = self._scroll_target = float(self.scroll)
        self._scroll_target = max(0, min(self.max_scroll, self._scroll_target + amount))
        if getattr(self.winfo_toplevel(), 'reduce_motion', False):
            self.scroll = round(self._scroll_target)
            self._stop_scroll()
            self._sync_scroll()
        elif self._scroll_job is None:
            self._scroll_at = monotonic()
            self._scroll_job = self.after(0, self._animate_scroll)

    def dispatch(self, event):
        """Accept synthetic pygame events (also used by Tk event adapters)."""
        pg = self.pg
        if event.type == pg.KEYDOWN:
            if event.key == pg.K_ESCAPE:
                self.confirming = not self.confirming
                self._stop_scroll()
                self._request_render()
            elif not self.confirming and event.key == pg.K_LEFT:
                self._action('prev')
            elif not self.confirming and event.key == pg.K_RIGHT:
                self._action('next')
            elif not self.confirming and event.key == pg.K_RETURN:
                self._action('summary' if self.index is not None else 'review')
        elif event.type == pg.MOUSEWHEEL and not self.confirming:
            self._scroll_by(-event.y * 45)
        elif event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
            for name, rect in reversed(self.buttons):
                if rect.collidepoint(event.pos):
                    self._action(name)
                    break

    def _action(self, action):
        old_state = self.index, self.scroll, self.confirming
        if action == 'cancel':
            self.confirming = False
        elif action == 'confirm_back':
            self.confirming = False
            self.on_action('back')
        elif action == 'back':
            self.confirming = True
        elif action == 'review' and self.rows:
            self.index = 0
            self.scroll = 0
        elif isinstance(action, tuple) and action[0] == 'jump':
            self.index = action[1]
            self.scroll = 0
        elif action == 'summary':
            self.index = None
            self.scroll = 0
        elif action == 'prev' and self.index is not None:
            self.index = max(0, self.index - 1)
            self.scroll = 0
        elif action == 'next' and self.index is not None:
            self.index = min(len(self.rows) - 1, self.index + 1)
            self.scroll = 0
        elif action == 'retry':
            self.on_action('retry')
        elif action == 'audio' and self.on_audio and self.index is not None:
            self.on_audio(self.rows[self.index]['question'])
        if old_state != (self.index, self.scroll, self.confirming):
            self._stop_scroll()
            self._request_render()

    def _click(self, event):
        self.canvas.focus_set()
        pos = (event.x_root - self.canvas.winfo_rootx(), event.y_root - self.canvas.winfo_rooty())
        self.dispatch(self.pg.event.Event(self.pg.MOUSEBUTTONDOWN, button=1, pos=pos))

    def _wheel(self, event, override=None):
        delta = override if override is not None else event.delta / 120
        self._scroll_by(-delta * 45)
        return 'break'

    def _key(self, event):
        keys = {'Escape': self.pg.K_ESCAPE, 'Left': self.pg.K_LEFT, 'Right': self.pg.K_RIGHT, 'Return': self.pg.K_RETURN, 'KP_Enter': self.pg.K_RETURN}
        if event.keysym in keys:
            self.dispatch(self.pg.event.Event(self.pg.KEYDOWN, key=keys[event.keysym]))
            return 'break'
