"""Two-column Writing practice using the shared reader and a native text editor."""

import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk
from tkinter.scrolledtext import ScrolledText
from time import monotonic

from tuhoc.library.audio import speak_article
from tuhoc.library.reading_view import PALETTES
from tuhoc.library.writing_store import PROMPTS, WritingStore, cambridge_collections, word_count
from tuhoc.lessons.pygame_embedded_reader import EmbeddedReader, available
from tuhoc.ui.ui_tokens import COLORS, font_at


def format_time(seconds):
    minutes, seconds = divmod(seconds, 60)
    return f'{minutes:02d}:{seconds:02d}'


def show_writing(app, mode='read'):
    WritingLibrary(app, mode)


class WritingLibrary:
    def __init__(self, app, mode):
        self.app = app
        subject = app.lang
        self.name = 'Viết' if subject == 'vi' else 'Writing'
        body = app.layout(self.name)
        self.page = tk.Frame(body, bg=body.cget('bg'))
        self.page.pack(fill='x')
        self.canvas = getattr(app, 'active_scroll_canvas', None)
        self.leave = lambda: app.library_page(mode)
        self.error = ''
        self.collections = []
        self.active = None
        if not app.student:
            self.back_button('← Luyện tập', self.leave)
            app.label(self.page, 'Hãy chọn hồ sơ để lưu bài viết.').pack(anchor='w')
            return
        self.store = WritingStore(app.db.conn, app.student['id'], subject)
        if subject == 'en':
            try:
                self.collections.extend(cambridge_collections(app.data_dir))
            except (OSError, ValueError, KeyError, TypeError) as exc:
                self.error = f'Không tải được bộ đề Cambridge. {exc}'
        self.collections.append(('Đề luyện tập · Tự Học', PROMPTS.get(subject, ())))
        self.shelf()

    def clear(self, *, go_top):
        for item in self.page.winfo_children():
            item.destroy()
        if go_top and self.canvas is not None:
            self.canvas.yview_moveto(0)

    def back_button(self, text, command):
        button = ttk.Button(self.page, text=text, command=command)
        button.pack(anchor='w', pady=(0, 8))
        return button

    @staticmethod
    def groups(prompts):
        groups = {}
        for prompt in prompts:
            groups.setdefault(prompt.test, []).append(prompt)
        return groups

    def grid(self, cards, parent):
        columns = None

        def resize(event):
            nonlocal columns
            count = 2 if len(cards) > 1 and event.width >= 660 else 1
            if count == columns:
                return
            columns = count
            for column in range(2):
                parent.columnconfigure(column, weight=int(column < count), uniform='writing')
            for index, card in enumerate(cards):
                card.grid(row=index//count, column=index%count, sticky='nsew', padx=5, pady=5)

        parent.bind('<Configure>', resize)
        for index, card in enumerate(cards):
            card.grid(row=index, column=0, sticky='nsew', padx=5, pady=5)
        parent.columnconfigure(0, weight=1)

    def card_grid(self):
        frame = tk.Frame(self.page, bg=self.page.cget('bg'))
        frame.pack(fill='x')
        return frame

    def card(self, parent, title):
        panel = tk.Frame(parent, bg=COLORS['surface'], highlightthickness=1,
                         highlightbackground=COLORS['border'])
        cover = tk.Frame(panel, bg=COLORS['tint'], padx=10, pady=7)
        cover.pack(fill='x')
        self.app.label(cover, title, 14, True).pack(anchor='w')
        content = tk.Frame(panel, bg=COLORS['surface'], padx=10, pady=8)
        content.pack(fill='both', expand=True)
        return panel, content

    def shelf(self, focus_index=None):
        self.active = None
        self.clear(go_top=True)
        self.back_button('← Luyện tập', self.leave)
        self.app.label(self.page, f'Bộ đề {self.name}', 15, True).pack(anchor='w', pady=(0, 5))
        if self.error:
            self.app.label(self.page, self.error, 11).pack(anchor='w')
        frame = self.card_grid()
        cards = []
        for index, (title, prompts) in enumerate(self.collections):
            panel, content = self.card(frame, title.removesuffix(' · Writing'))
            test_count = sum(test is not None for test in self.groups(prompts))
            caption = f'{test_count} Test · ' if test_count else ''
            self.app.label(content, f'{caption}{len(prompts)} đề', 11).pack(anchor='w', pady=(0, 5))
            button = self.app.action_button(content, 'Mở bộ đề →', lambda value=index: self.open_collection(value))
            button.pack(anchor='w')
            if focus_index == index:
                button.focus_set()
            cards.append(panel)
        self.grid(cards, frame)

    def open_collection(self, index, *, refresh=False):
        self.active = index
        self.clear(go_top=not refresh)
        back = self.back_button('← Tất cả bộ đề', lambda: self.shelf(index))
        if not refresh:
            back.focus_set()
        title, prompts = self.collections[index]
        self.app.label(self.page, title.removesuffix(' · Writing'), 15, True).pack(anchor='w')
        groups = self.groups(prompts)
        test_count = sum(test is not None for test in groups)
        self.app.label(self.page, (f'{test_count} Test · ' if test_count else '') + f'{len(prompts)} đề',
                       11).pack(anchor='w', pady=(0, 5))
        frame = self.card_grid()
        cards = []
        for test, tasks in groups.items():
            if test is None:
                for task in tasks:
                    panel, content = self.card(frame, task.title)
                    self.draw_prompt(content, task, index, show_title=False)
                    cards.append(panel)
            else:
                panel, content = self.card(frame, f'Test {test}')
                for offset, task in enumerate(tasks):
                    if offset:
                        ttk.Separator(content).pack(fill='x', pady=7)
                    self.draw_prompt(content, task, index)
                cards.append(panel)
        self.grid(cards, frame)

    def draw_prompt(self, parent, prompt, index, *, show_title=True):
        if show_title:
            self.app.label(parent, prompt.title.partition(' · ')[2], 12, True).pack(anchor='w')
        draft = self.store.draft(prompt.id)
        saved = self.store.has_submission(prompt.id)
        caption = f'{prompt.target} từ · {prompt.minutes} phút'
        if prompt.image_path is not None:
            caption += ' · Có hình'
        self.app.label(parent, caption, 10).pack(anchor='w')
        status = 'Có bản nháp' if draft else 'Đã hoàn thành' if saved else 'Chưa làm'
        self.app.label(parent, status, 10, color=COLORS['primary_text'] if draft or saved else COLORS['muted']).pack(
            anchor='w', pady=(0, 4))
        actions = tk.Frame(parent, bg=parent.cget('bg'))
        actions.pack(fill='x')

        def refresh():
            if self.page.winfo_exists() and self.active == index:
                self.open_collection(index, refresh=True)

        def start():
            open_workspace(self.app, self.store, prompt, self.name, refresh)

        if saved:
            ttk.Button(actions, text='Xem bài đã lưu', command=lambda: show_submissions(
                self.app, self.store, prompt, self.name)).pack(side='left', padx=(0, 5))
        label = 'Tiếp tục' if draft else 'Viết lại' if saved else 'Mở đề'
        self.app.action_button(actions, label, start).pack(side='left')


def show_submissions(app, store, prompt, name):
    window = tk.Toplevel(app)
    window.title(f'{name} · Bài đã lưu')
    window.geometry('730x500')
    window.transient(app)
    records = store.submissions(prompt.id)
    selected = tk.StringVar(window)
    labels = [f'Bài {number} · {stamp} · {word_count(text)} từ · {format_time(seconds)}'
              for number, (text, seconds, stamp) in enumerate(records, 1)]
    picker = ttk.Combobox(window, textvariable=selected, values=labels,
                          state='readonly', width=52)
    picker.pack(anchor='w', padx=12, pady=12)
    content = ScrolledText(window, wrap='word', font=font_at(14), padx=12, pady=10)
    content.pack(fill='both', expand=True, padx=12, pady=(0, 12))

    def select(_event=None):
        index = picker.current()
        if index < 0:
            return
        content.configure(state='normal')
        content.delete('1.0', 'end')
        content.insert('1.0', records[index][0])
        content.configure(state='disabled')

    if records:
        picker.current(0)
        select()
    picker.bind('<<ComboboxSelected>>', select)


def open_workspace(app, store, prompt, name, on_close):
    existing = getattr(app, '_writing_workspace', None)
    if existing is not None and existing.winfo_exists():
        existing.lift()
        existing.focus_set()
        return existing
    workspace = WritingWorkspace(app, store, prompt, name, on_close)
    app._writing_workspace = workspace
    return workspace


class WritingWorkspace(tk.Toplevel):
    def __init__(self, app, store, prompt, name, on_close):
        super().__init__(app)
        self.title(f'Tự Học · {name}')
        self.transient(app)
        self.minsize(710, 470)
        width = min(1160, self.winfo_screenwidth() - 80)
        height = min(760, self.winfo_screenheight() - 100)
        self.geometry(f'{width}x{height}')
        self.configure(bg=COLORS['background'])
        self.store, self.prompt, self.on_close = store, prompt, on_close
        self.started = monotonic()
        draft = store.draft(prompt.id)
        self.original, self.carried = draft if draft else ('', 0)
        self.saved_text = self.original
        self.saved_seconds = self.carried
        self.timer_job = self.save_job = None
        self.image_window = None
        self.status = tk.StringVar(self, 'Đã mở bản nháp' if draft else '')
        self.time_text = tk.StringVar(self)
        self.count_text = tk.StringVar(self)

        header = tk.Frame(self, bg=COLORS['surface'], padx=12, pady=8)
        header.pack(fill='x')
        header.columnconfigure((0, 2), weight=1, uniform='timer')
        ttk.Button(header, text='← Về danh sách', command=self.close).grid(row=0, column=0, sticky='w')
        tk.Label(header, textvariable=self.time_text, bg=COLORS['surface'], fg=COLORS['text'],
                 font=font_at(18, 'bold')).grid(row=0, column=1)
        tk.Label(header, text=f'Gợi ý {prompt.minutes} phút', bg=COLORS['surface'],
                 fg=COLORS['muted'], font=font_at(11)).grid(row=0, column=2, sticky='e')

        panes = ttk.Panedwindow(self, orient='horizontal')
        panes.pack(fill='both', expand=True, padx=12, pady=8)
        left = tk.Frame(panes, bg=COLORS['surface'], width=400)
        right = tk.Frame(panes, bg=COLORS['surface'], width=570)
        panes.add(left, weight=2)
        panes.add(right, weight=3)
        self.build_prompt(left, app)

        tk.Label(right, text='Bài viết', bg=COLORS['surface'], fg=COLORS['text'],
                 font=font_at(14, 'bold')).pack(anchor='w', padx=12, pady=(8, 4))
        self.field = ScrolledText(right, wrap='word', undo=True, autoseparators=True,
                                  font=font_at(15), bg=COLORS['surface'], fg=COLORS['text'],
                                  insertbackground=COLORS['text'], padx=12, pady=10, width=36, height=12)
        self.field.pack(fill='both', expand=True, padx=8, pady=(0, 8))
        self.field.insert('1.0', self.original)
        self.field.mark_set('insert', 'end-1c')
        self.field.edit_reset()
        self.field.edit_modified(False)
        self.field.bind('<<Modified>>', self.changed)
        self.field.bind('<Control-s>', self.save_shortcut)

        footer = tk.Frame(self, bg=COLORS['surface'], padx=12, pady=8)
        footer.pack(fill='x')
        tk.Label(footer, textvariable=self.count_text, bg=COLORS['surface'],
                 fg=COLORS['text'], font=font_at(11, 'bold')).pack(side='left')
        tk.Label(footer, textvariable=self.status, bg=COLORS['surface'],
                 fg=COLORS['muted'], font=font_at(10)).pack(side='left', padx=10)
        app.action_button(footer, 'Hoàn thành', self.complete).pack(side='right')
        ttk.Button(footer, text='Lưu nháp', command=self.save).pack(side='right', padx=8)
        self.protocol('WM_DELETE_WINDOW', self.close)
        self.bind('<Destroy>', self.cancel_jobs, add='+')
        self.update_count()
        self.tick()
        self.field.focus_set()

    def build_prompt(self, parent, app):
        bar = tk.Frame(parent, bg=COLORS['surface'], padx=8, pady=6)
        bar.pack(fill='x')
        tools = tk.Frame(parent, bg=COLORS['surface'])
        image = self.prompt.image_path
        if image is not None and image.is_file():
            ttk.Button(bar, text='Phóng ảnh', command=self.zoom_image).pack(side='right')
        if not available():
            text = ScrolledText(parent, wrap='word', width=30, font=font_at(13))
            text.pack(fill='both', expand=True)
            text.insert('1.0', self.prompt.title + '\n\n' + self.prompt.content)
            text.configure(state='disabled')
            return
        palette = PALETTES['dark' if getattr(app, '_dark_appearance', False) else 'light']
        item = {'title': self.prompt.title, 'content': self.prompt.content}
        article = {'subject': 'tieng_viet' if self.store.subject == 'vi' else 'tieng_anh'}
        reader = EmbeddedReader(parent, item, speak=lambda text: speak_article(app, article, text),
                                image_file=image, external_dock=True, reading_palette=palette)
        reader.pack(fill='both', expand=True)
        actions = (
            ('Chọn (V)', reader.select_tool), ('Cuộn', lambda: reader.set_mode('read')),
            ('Tô chữ', lambda: reader.set_mode('highlight')), ('Gạch chân', lambda: reader.set_mode('underline')),
            ('Vẽ', lambda: reader.set_mode('draw')), ('Tô vùng', lambda: reader.set_mode('fill')),
            ('Ghi chú', lambda: reader.set_mode('note')), ('Hộp chữ', lambda: reader.set_mode('textbox')),
            ('Chèn ảnh', reader.add_picture), ('Màu', reader.choose_color),
            ('Bút +', lambda: reader.set_width(2)), ('Bút −', lambda: reader.set_width(-2)),
            ('Tẩy', lambda: reader.set_mode('erase')), ('Xóa đánh dấu', reader.clear),
            ('Hoàn tác', reader.undo), ('Làm lại', reader.redo_action),
            ('A−', lambda: reader.set_zoom(-.1)), ('A+', lambda: reader.set_zoom(.1)),
            ('Đọc', reader.read_aloud),
        )
        for index, (label, command) in enumerate(actions):
            ttk.Button(tools, text=label, command=command).grid(
                row=index//4, column=index%4, sticky='ew', padx=1, pady=1)
        tools.columnconfigure(tuple(range(4)), weight=1)

        def toggle():
            if tools.winfo_manager():
                tools.pack_forget()
            else:
                tools.pack(fill='x', before=reader, padx=6, pady=(0, 6))

        ttk.Button(bar, text='Công cụ', command=toggle).pack(side='left')

    def zoom_image(self):
        if self.image_window is not None and self.image_window.winfo_exists():
            self.image_window.lift()
            return
        from PIL import Image, ImageTk

        try:
            with Image.open(self.prompt.image_path) as source:
                image = source.copy()
        except OSError as exc:
            messagebox.showerror('Ảnh đề bài', str(exc), parent=self)
            return
        image.thumbnail((self.winfo_screenwidth()-90, self.winfo_screenheight()-160))
        window = self.image_window = tk.Toplevel(self)
        window.title('Ảnh đề bài')
        window.transient(self)
        photo = ImageTk.PhotoImage(image, master=window)
        label = ttk.Label(window, image=photo)
        label.image = photo
        label.pack(padx=10, pady=10)
        def dismiss(_event=None):
            window.destroy()
            self.field.focus_set()
        ttk.Button(window, text='Đóng', command=dismiss).pack(pady=(0, 8))
        window.bind('<Escape>', dismiss)
        window.protocol('WM_DELETE_WINDOW', dismiss)

    def text(self):
        return self.field.get('1.0', 'end-1c')

    def elapsed(self):
        return self.carried + int(monotonic() - self.started)

    def tick(self):
        seconds = self.elapsed()
        self.time_text.set('Thời gian  ' + format_time(seconds))
        if seconds - self.saved_seconds >= 20 and self.saved_text.strip():
            self.save(quiet=True)
        self.timer_job = self.after(1000, self.tick)

    def update_count(self):
        self.count_text.set(f'{word_count(self.text())} / {self.prompt.target} từ')

    def changed(self, _event=None):
        if not self.field.edit_modified():
            return
        self.field.edit_modified(False)
        self.update_count()
        self.status.set('Chưa lưu nháp')
        if self.save_job is not None:
            self.after_cancel(self.save_job)
        self.save_job = self.after(750, self.auto_save)

    def auto_save(self):
        self.save_job = None
        self.save(quiet=True)

    def save_shortcut(self, _event):
        self.save()
        return 'break'

    def save(self, *, quiet=False):
        text, seconds = self.text(), self.elapsed()
        if text == self.original == self.saved_text == '':
            return True
        try:
            self.store.save_draft(self.prompt.id, text, seconds)
        except sqlite3.Error as exc:
            self.status.set('Chưa lưu được bản nháp')
            if not quiet:
                messagebox.showerror('Lưu nháp', str(exc), parent=self)
            return False
        self.saved_text, self.saved_seconds = text, seconds
        self.status.set('Đã lưu nháp')
        return True

    def close(self):
        if self.save():
            self.destroy()
            self.on_close()

    def complete(self):
        text = self.text()
        if not text.strip():
            messagebox.showwarning('Hoàn thành', 'Hãy viết nội dung trước khi hoàn thành.', parent=self)
            self.field.focus_set()
            return
        if not messagebox.askyesno('Hoàn thành', 'Lưu bài này vào danh sách bài đã hoàn thành?', parent=self):
            return
        try:
            self.store.complete(self.prompt.id, text, self.elapsed())
        except sqlite3.Error as exc:
            messagebox.showerror('Hoàn thành', str(exc), parent=self)
            return
        self.destroy()
        self.on_close()

    def cancel_jobs(self, event):
        if event.widget is self:
            for job in (self.timer_job, self.save_job):
                if job is not None:
                    self.after_cancel(job)
