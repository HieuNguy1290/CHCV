"""Whole-article dictation with the existing audio controls and word feedback."""
import queue
import sqlite3
import threading
import tkinter as tk
from tkinter import messagebox, ttk

from tuhoc.lessons.dictation_vi import ModernAudioControls, WaveformSeek
from tuhoc.library.audio import MP3Player, speak_article, waveform_peaks
from tuhoc.library.dictation_check import check_dictation
from tuhoc.library.models import LibraryError
from tuhoc.ui.ui_components import RoundedButton, RoundedCard
from tuhoc.ui.ui_tokens import COLORS, font_at


class AudioPanel(tk.Frame):
    def __init__(self, parent, app, path):
        super().__init__(parent, bg=COLORS['surface'], padx=10, pady=4)
        self.player = app.dictation_audio = MP3Player(allow_ogg=True)
        self.path = path
        self.repeat = 'once'
        self.wave = WaveformSeek(self, self.seek_fraction, bg=self.cget('bg'), style='exercise')
        self.wave.configure(height=62)
        self.wave.pack(fill='x', padx=8)
        controls_row = tk.Frame(self, bg=self.cget('bg'))
        controls_row.pack(fill='x')
        self.controls = ModernAudioControls(
            controls_row, lambda: self.skip(-5000), self.toggle,
            lambda: self.skip(5000), self.set_repeat, horizontal=True)
        self.controls.pack(fill='x')
        self.clock = app.label(controls_row, '00:00 / 00:00', 10)
        self.clock.place(relx=1, x=-8, rely=.5, anchor='e')

        def layout_controls(event):
            horizontal = event.width >= 565
            if self.controls.horizontal != horizontal:
                self.controls.horizontal = horizontal
                self.controls.configure(height=52 if horizontal else 108)
                self.controls.redraw()
            self.clock.place_configure(rely=.5 if horizontal else 1,
                                       y=0 if horizontal else -6,
                                       anchor='e' if horizontal else 'se')

        controls_row.bind('<Configure>', layout_controls, add='+')
        self.peaks = queue.SimpleQueue()
        threading.Thread(target=self.load_waveform, daemon=True).start()
        self.waiting_for_wave = True
        self.job = self.after(150, self.tick)
        self.bind('<Destroy>', self.cleanup, add='+')

    def load_waveform(self):
        try:
            peaks = waveform_peaks(self.path)
        except (OSError, ValueError):
            peaks = None
        self.peaks.put(peaks)

    def play_if_stopped(self):
        if not self.player.active:
            self.player.play(self.path)

    def toggle(self):
        try:
            if not self.player.active:
                self.play_if_stopped()
            elif self.player.paused:
                self.player.resume()
            else:
                self.player.pause()
        except (OSError, RuntimeError, ValueError) as exc:
            messagebox.showerror(title='Không phát được âm thanh', message=str(exc), parent=self)
        self.sync_controls()

    def seek(self, position):
        try:
            self.play_if_stopped()
            self.player.seek(position())
        except (OSError, RuntimeError, ValueError) as exc:
            messagebox.showerror(title='Không tua được âm thanh', message=str(exc), parent=self)
        self.sync_controls()

    def skip(self, delta):
        self.seek(lambda: self.player.position_ms() + delta)

    def seek_fraction(self, fraction):
        self.seek(lambda: self.player.duration_ms() * fraction)

    def set_repeat(self, repeat):
        self.repeat = repeat
        self.sync_controls()

    def sync_controls(self):
        self.controls.set_state(self.player.active and not self.player.paused, self.repeat)

    @staticmethod
    def format_time(milliseconds):
        seconds = milliseconds // 1000
        return f'{seconds // 60:02d}:{seconds % 60:02d}'

    def tick(self):
        if self.waiting_for_wave:
            try:
                self.wave.set_peaks(self.peaks.get_nowait())
            except queue.Empty:
                pass
            else:
                self.waiting_for_wave = False
        if self.player.is_finished():
            if self.repeat == 'loop':
                try:
                    self.player.play(self.path)
                except (RuntimeError, OSError, ValueError) as exc:
                    messagebox.showerror(title='Không lặp được âm thanh', message=str(exc), parent=self)
            else:
                self.player.stop()
        position, duration = self.player.position_ms(), self.player.duration_ms()
        self.wave.set_progress(position, duration)
        self.clock.configure(text=f'{self.format_time(position)} / {self.format_time(duration)}')
        self.sync_controls()
        self.job = self.after(150, self.tick)

    def cleanup(self, event):
        if event.widget is self:
            self.after_cancel(self.job)
            self.player.stop()


def open_dictation(app, store, article, back, next_article=None):
    path = store.resolve_media(article['audio'], 'audio')
    body = app.layout(f"Chép chính tả · {article['title']}")
    morph=getattr(app,'morph',None)
    if morph:
        morph.arrive(f"practice:{article['id']}",app._page_heading)
    app.label(body, 'Nghe và chép lại nội dung bài.', 12).pack(anchor='w', pady=(0, 8))
    audio_card = RoundedCard(body, padx=8, pady=4)
    audio_card.pack(fill='x', pady=(0, 12))
    if path:
        AudioPanel(audio_card.content, app, path).pack(fill='x')
    else:
        app.action_button(audio_card.content, '🔊 Đọc bài bằng giọng máy',
                          lambda: speak_article(app, article)).pack(anchor='w', pady=6)
    writing_card = RoundedCard(body)
    writing_card.pack(fill='x')
    writing = writing_card.content
    app.label(writing, 'Bài chép của em', 13, True).pack(anchor='w', pady=(10, 5))
    paper_card = RoundedCard(writing, padx=0, pady=0)
    paper_card.itemconfigure(paper_card.shape, fill='#FFFDF5', outline='#D6CDB7')
    paper_card.pack(fill='x')
    paper = paper_card.content
    paper.configure(bg='#FFFDF5')
    margin = tk.Frame(paper, bg='#FFFDF5', width=31)
    margin.pack(side='left', fill='y')
    tk.Frame(margin, bg='#E49A91', width=1).pack(side='right', fill='y')
    field = tk.Text(paper, height=11, font=font_at(14), wrap='word', undo=True,
                    bg='#FFFDF5', fg='#25372D', insertbackground='#25372D',
                    padx=8, pady=8, spacing1=2, spacing2=8, spacing3=6,
                    relief='flat', bd=0, highlightthickness=0)
    scrollbar = ttk.Scrollbar(paper, orient='vertical', command=field.yview)
    scrollbar.pack(side='right', fill='y')
    field.pack(fill='both', expand=True)
    field.configure(yscrollcommand=scrollbar.set)
    field.after_idle(field.focus_set)

    # Each rule occupies one pixel below its text baseline. Forward clicks
    # on that pixel to the same character position in the editor.
    def select_line(event):
        field.mark_set('insert', f'@{event.x},{event.widget.winfo_y()-2}')
        field.focus_set()

    rules = []
    def draw_rules(event=None):
        font_height = int(field.tk.call('font', 'metrics', field.cget('font'), '-linespace'))
        step = font_height + 8
        first = field.dlineinfo('@0,0')
        top = first[1] if first else 8
        y = top + (first[4] if first else font_height) + 2
        positions = range(y, field.winfo_height(), step)
        while len(rules) < len(positions):
            rule = tk.Frame(field, bg='#B9D8EE', cursor='xterm')
            rule.bind('<Button-1>', select_line)
            rules.append(rule)
        for rule, pos in zip(rules, positions):
            rule.place(x=0, y=pos, relwidth=1, height=1)
        for rule in rules[len(positions):]:
            rule.place_forget()

    def scrolled(first, last):
        scrollbar.set(first, last)
        draw_rules()

    field.configure(yscrollcommand=scrolled)
    field.bind('<Configure>', draw_rules, add='+')
    feedback = tk.Frame(body, bg=body.cget('bg'))
    feedback.pack(fill='x', pady=8)
    settings = article['dictation']

    def check():
        entered = field.get('1.0', 'end-1c').strip()
        if not entered:
            messagebox.showwarning(title='Chưa có đáp án',
                                   message='Em hãy nghe và chép nội dung trước khi kiểm tra.', parent=app)
            return
        result = check_dictation(article['body'], entered, settings['accepted_variants'],
                                 settings['equivalences'])
        for widget in feedback.winfo_children():
            widget.destroy()
        score = result['score']
        app.label(feedback, f"Kết quả: {score:g}% · Đúng {result['matched']}/{result['total']} từ", 15,
                  True, color=COLORS['success' if result['passed'] else 'warning']).pack(anchor='w')
        if result['passed']:
            app.label(feedback, 'Chính xác! Em đã chép đúng toàn bộ từ và dấu.', 12).pack(anchor='w')
        else:
            app.label(feedback, 'Cần sửa (đáp án → bài em chép)', 12, True).pack(anchor='w')
            for issue in result['issues'][:20]:
                expected = issue['expected'] or '(không có)'
                written = issue['written'] or '(thiếu)'
                app.label(feedback, f'• {expected} → {written}', 11).pack(anchor='w')
            app.action_button(feedback, 'Xem đáp án gốc', lambda: messagebox.showinfo(
                title='Đáp án chính tả', message='\n\n'.join([article['body'], *settings['accepted_variants']]),
                parent=app,
            )).pack(anchor='w', pady=4)
        if app.student:
            try:
                app.db.save_library_result(app.student['id'], article['id'], 'dictation', score, result['passed'])
            except (LibraryError, sqlite3.Error) as exc:
                messagebox.showerror(title='Không lưu được tiến trình', message=str(exc), parent=app)

    actions = tk.Frame(writing, bg=writing.cget('bg'))
    actions.pack(fill='x', pady=(10, 0))
    RoundedButton(actions, 'Kiểm tra đáp án', check, width=178).pack(side='right')
    app.button(actions, '← Về danh sách', back).pack(side='left', padx=(0, 6))
    picture_window = None

    def open_picture_tools():
        nonlocal picture_window
        if picture_window is not None and picture_window.winfo_exists():
            picture_window.lift()
            return
        from tuhoc.lessons.pygame_embedded_reader import EmbeddedReader, available
        if not available():
            messagebox.showerror('Công cụ hình', 'Cần Pygame và Pillow.', parent=app)
            return
        picture_window = tk.Toplevel(body)
        picture_window.title('Hình ghi chú · Chép chính tả')
        picture_window.geometry('800x540')
        reader = EmbeddedReader(picture_window, {'title': 'Hình ghi chú', 'content': ''})
        app.button(picture_window, 'Thêm hình', reader.add_picture).pack(anchor='w', padx=8, pady=6)
        reader.pack(fill='both', expand=True)

    app.button(actions, 'Công cụ hình', open_picture_tools).pack(side='left', padx=(0, 6))
    if next_article:
        app.button(actions, 'Bài tiếp theo →', next_article).pack(side='left')
    return body
