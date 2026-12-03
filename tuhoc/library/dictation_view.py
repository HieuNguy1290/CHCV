"""Whole-article dictation with the existing audio controls and word feedback."""
import queue
import sqlite3
import threading
import tkinter as tk
from tkinter import colorchooser, messagebox, ttk
from tkinter.font import Font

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
        self.controls_row = controls_row = tk.Frame(self, bg=self.cget('bg'))
        self.controls = ModernAudioControls(
            controls_row, lambda: self.skip(-5000), self.toggle,
            lambda: self.skip(5000), self.set_repeat, horizontal=True)
        self.controls.pack(fill='x')
        self.clock = app.label(controls_row, '00:00 / 00:00', 10)
        self.clock.place(relx=1, x=-8, rely=.5, anchor='e')
        self.mini_controls = tk.Frame(self, bg=self.cget('bg'))
        self.mini_clock = ttk.Label(self.mini_controls, style='Dictation.TLabel')
        self.mini_clock.pack(side='left', padx=(4, 8))
        self.mini_play = ttk.Button(self.mini_controls, width=4, command=self.toggle,
                                    style='Dictation.TButton')
        for label, command in (('↶ 5s', lambda: self.skip(-5000)), ('▶', self.toggle),
                               ('5s ↷', lambda: self.skip(5000))):
            button = self.mini_play if label == '▶' else ttk.Button(
                self.mini_controls, width=5, command=command, style='Dictation.TButton')
            button.configure(text=label)
            button.pack(side='left', padx=2)
        self.mini_repeat = ttk.Button(self, command=lambda: self.set_repeat(
            'loop' if self.repeat == 'once' else 'once'), style='Dictation.TButton')
        self.set_compact(False)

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
        playing = self.player.active and not self.player.paused
        self.controls.set_state(playing, self.repeat)
        self.mini_play.configure(text='Ⅱ' if playing else '▶')
        self.mini_repeat.configure(text='Lặp liên tục' if self.repeat == 'loop' else 'Phát 1 lần')

    def set_compact(self, compact):
        for widget in (self.wave, self.controls_row, self.mini_repeat, self.mini_controls):
            widget.pack_forget()
        self.wave.wave_style = 'mini' if compact else 'exercise'
        self.wave.configure(height=22 if compact else 62)
        if compact:
            self.mini_controls.pack(side='right', padx=(4, 0))
            self.mini_repeat.pack(side='left', padx=(0, 4))
            self.wave.pack(side='left', fill='x', expand=True)
        else:
            self.wave.pack(fill='x', padx=8)
            self.controls_row.pack(fill='x')
        self.sync_controls()

    def set_colors(self, surface, ink, *, dark):
        for widget in (self, self.controls_row, self.controls, self.wave, self.mini_controls):
            widget.configure(bg=surface)
        self.clock.configure(bg=surface, fg=ink)
        self.controls.dark = dark
        self.controls.redraw()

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
        time_label = f'{self.format_time(position)} / {self.format_time(duration)}'
        self.clock.configure(text=time_label)
        self.mini_clock.configure(text=time_label)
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
    intro = app.label(body, 'Nghe và chép lại nội dung bài.', 12)
    intro.pack(anchor='w', pady=(0, 8))
    workspace = tk.Frame(body, bg=body.cget('bg'))
    workspace.pack(fill='x', after=intro)
    audio_card = RoundedCard(workspace, padx=8, pady=4)
    audio_card.pack(fill='x', pady=(0, 12))
    audio_panel = None
    if path:
        audio_panel = AudioPanel(audio_card.content, app, path)
        audio_panel.pack(fill='x')
    else:
        app.action_button(audio_card.content, '🔊 Đọc bài bằng giọng máy',
                          lambda: speak_article(app, article)).pack(anchor='w', pady=6)
    writing = tk.Frame(workspace, bg=COLORS['surface'], padx=12, pady=8)
    writing.pack(fill='both', expand=True)
    heading = tk.Frame(writing, bg=writing.cget('bg'))
    heading.pack(fill='x', pady=(0, 6))
    heading_text = app.label(heading, 'Bài chép của em', 13, True)
    heading_text.pack(side='left')
    actions = tk.Frame(writing, bg=writing.cget('bg'))
    actions.pack(side='bottom', fill='x', pady=(10, 0))
    editor = tk.Frame(writing, bg=writing.cget('bg'))
    editor.pack(fill='both', expand=True)
    sidebar = ttk.Frame(editor, padding=(8, 4), style='Dictation.TFrame')
    sidebar.pack(side='right', fill='y', padx=(8, 0))
    paper = tk.Frame(editor, bg='#FFFDF5', highlightbackground='#D6CDB7', highlightthickness=1)
    paper.pack(side='left', fill='both', expand=True)
    margin = tk.Frame(paper, bg='#FFFDF5', width=31)
    margin.pack(side='left', fill='y')
    margin_rule = tk.Frame(margin, bg='#E49A91', width=1)
    margin_rule.pack(side='right', fill='y')
    writing_font = Font(root=workspace, font=font_at(14))
    field = tk.Text(paper, height=11, font=writing_font, wrap='word', undo=True,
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
    rule_color = '#B9D8EE'
    def draw_rules(event=None):
        font_height = int(field.tk.call('font', 'metrics', field.cget('font'), '-linespace'))
        step = font_height + 8
        first = field.dlineinfo('@0,0')
        top = first[1] if first else 8
        y = top + (first[4] if first else font_height) + 2
        positions = range(y, field.winfo_height(), step)
        while len(rules) < len(positions):
            rule = tk.Frame(field, bg=rule_color, cursor='xterm')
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

    expanded = False

    def set_expanded(enabled):
        nonlocal expanded
        if expanded == enabled:
            return
        expanded = enabled
        if enabled:
            workspace.pack_forget()
            workspace.tk.call('wm', 'manage', workspace)
            workspace.tk.call('wm', 'title', workspace, f"Chép chính tả · {article['title']}")
            workspace.tk.call('wm', 'protocol', workspace, 'WM_DELETE_WINDOW', close_expanded)
            if workspace.tk.call('tk', 'windowingsystem') == 'win32':
                workspace.tk.call('wm', 'state', workspace, 'zoomed')
            else:
                workspace.tk.call('wm', 'attributes', workspace, '-fullscreen', True)
        else:
            workspace.tk.call('wm', 'forget', workspace)
            workspace.pack(fill='x', after=intro)
        if audio_panel is not None:
            audio_panel.set_compact(enabled)
        expand_button.configure(text='↙ Thu nhỏ' if enabled else '⤢ Phóng lớn')
        field.focus_set()

    def toggle_expanded(_event=None):
        set_expanded(not expanded)
        return 'break'

    def navigate(callback):
        set_expanded(False)
        return callback()

    close_expanded = workspace.register(lambda: set_expanded(False))
    expand_button = ttk.Button(heading, text='⤢ Phóng lớn', command=toggle_expanded,
                               style='Dictation.TButton')
    expand_button.pack(side='right')
    sidebar_visible = True

    def toggle_sidebar():
        nonlocal sidebar_visible
        sidebar_visible = not sidebar_visible
        if sidebar_visible:
            sidebar.pack(side='right', fill='y', padx=(8, 0), before=editor.pack_slaves()[0])
        else:
            sidebar.pack_forget()
        sidebar_button.configure(text='Ẩn thanh bên' if sidebar_visible else 'Hiện thanh bên')
        field.focus_set()

    sidebar_button = ttk.Button(heading, text='Ẩn thanh bên', command=toggle_sidebar,
                                style='Dictation.TButton')
    sidebar_button.pack(side='right', padx=6)
    field.bind('<F11>', toggle_expanded)
    workspace.bind('<F11>', toggle_expanded)
    workspace.bind('<Escape>', lambda _event: set_expanded(False) if expanded else None)

    zoom = tk.IntVar(workspace, value=100)
    base_size = tk.StringVar(workspace, value=str(writing_font.cget('size')))
    family = tk.StringVar(workspace, value=writing_font.cget('family'))
    bold = tk.BooleanVar(workspace)
    italic = tk.BooleanVar(workspace)

    def apply_font():
        try:
            points = int(base_size.get())
        except ValueError:
            return
        if not 8 <= points <= 72:
            return
        writing_font.configure(family=family.get(), size=round(points * zoom.get() / 100),
                               weight='bold' if bold.get() else 'normal',
                               slant='italic' if italic.get() else 'roman')
        draw_rules()

    def change_zoom(value):
        zoom.set(max(70, min(200, value)))
        zoom_label.configure(text=f'{zoom.get()}%')
        apply_font()
        return 'break'

    zoom_controls = ttk.Frame(sidebar, style='Dictation.TFrame')
    zoom_controls.pack(fill='x', pady=(0, 10))
    ttk.Button(zoom_controls, text='−', width=3, command=lambda: change_zoom(zoom.get()-10),
               style='Dictation.TButton').pack(side='left')
    zoom_label = ttk.Label(zoom_controls, text='100%', style='Dictation.TLabel')
    zoom_label.pack(side='left', expand=True)
    ttk.Button(zoom_controls, text='+', width=3, command=lambda: change_zoom(zoom.get()+10),
               style='Dictation.TButton').pack(side='right')
    field.bind('<Control-MouseWheel>', lambda e: change_zoom(zoom.get() + (10 if e.delta > 0 else -10)))
    field.bind('<Control-Button-4>', lambda _e: change_zoom(zoom.get()+10))
    field.bind('<Control-Button-5>', lambda _e: change_zoom(zoom.get()-10))
    family_label = ttk.Label(sidebar, text='Phông chữ', style='Dictation.TLabel')
    family_label.pack(anchor='w')
    font_picker = ttk.Combobox(sidebar, textvariable=family, state='readonly', width=15,
                               values=tuple(dict.fromkeys((family.get(), 'Segoe UI', 'Arial',
                                                           'Times New Roman', 'Tahoma'))))
    font_picker.pack(fill='x', pady=(0, 4))
    font_picker.bind('<<ComboboxSelected>>', lambda _e: apply_font())
    ttk.Label(sidebar, text='Cỡ chữ (pt)', style='Dictation.TLabel').pack(anchor='w')
    size_picker = ttk.Spinbox(sidebar, from_=8, to=72, textvariable=base_size, width=6, command=apply_font)
    size_picker.pack(anchor='w', pady=(0, 4))
    size_picker.bind('<Return>', lambda _e: apply_font())
    size_picker.bind('<FocusOut>', lambda _e: apply_font())
    ttk.Checkbutton(sidebar, text='Đậm', variable=bold, command=apply_font,
                    style='Dictation.TCheckbutton').pack(anchor='w')
    ttk.Checkbutton(sidebar, text='Nghiêng', variable=italic, command=apply_font,
                    style='Dictation.TCheckbutton').pack(anchor='w')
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
        set_expanded(False)

    RoundedButton(actions, 'Kiểm tra đáp án', check, width=178).pack(side='right')
    app.button(actions, '← Về danh sách', lambda: navigate(back)).pack(side='left', padx=(0, 6))
    dark = False
    notes = None
    note_reader = None
    highlights = '#FFF3A3'
    field.tag_configure('dictation_highlight', background=highlights, foreground='#25372D')
    field.tag_configure('dictation_underline', underline=True)
    style = ttk.Style(workspace)

    def apply_theme():
        nonlocal rule_color
        surface, ink, sheet, border, rule_color = (
            ('#202936', '#EDF2F7', '#121A24', '#53647A', '#334961') if dark else
            (COLORS['surface'], COLORS['text'], '#FFFDF5', '#D6CDB7', '#B9D8EE'))
        for widget in (workspace, writing, heading, actions, editor, audio_card, audio_card.content):
            widget.configure(bg=surface)
        heading_text.configure(bg=surface, fg=ink)
        audio_card.itemconfigure(audio_card.shape, fill=surface, outline=border)
        paper.configure(bg=sheet, highlightbackground=border)
        margin.configure(bg=sheet)
        margin_rule.configure(bg='#A86166' if dark else '#E49A91')
        field.configure(bg=sheet, fg=ink, insertbackground=ink)
        for rule in rules:
            rule.configure(bg=rule_color)
        for kind in ('Frame', 'Label', 'Checkbutton', 'Button'):
            style.configure(f'Dictation.T{kind}', background=surface, foreground=ink)
        style.map('Dictation.TButton', foreground=[('active', COLORS['text'])])
        if audio_panel is not None:
            audio_panel.set_colors(surface, ink, dark=dark)
        if note_reader is not None:
            notes.configure(bg=surface)
            note_reader.set_reading_preferences(dark=dark)
        theme_button.configure(text='☀ Giao diện sáng' if dark else '☾ Giao diện tối')

    def toggle_theme():
        nonlocal dark
        dark = not dark
        apply_theme()

    theme_button = ttk.Button(sidebar, command=toggle_theme, style='Dictation.TButton')
    theme_button.pack(fill='x', pady=(6, 0))

    def show_writing():
        if notes is not None:
            notes.pack_forget()
        paper.pack(side='left', fill='both', expand=True)
        field.focus_set()

    def use_note_tool(method, *args):
        nonlocal notes, note_reader
        if note_reader is None:
            from tuhoc.lessons.pygame_embedded_reader import EmbeddedReader, available
            if not available():
                messagebox.showerror('Công cụ hình', 'Cần Pygame và Pillow.', parent=workspace)
                return
            notes = tk.Frame(editor, bg=writing.cget('bg'))
            ttk.Button(notes, text='← Về bài chép', command=show_writing,
                       style='Dictation.TButton').pack(anchor='w', pady=(0, 4))
            note_reader = EmbeddedReader(notes, {'title': 'Hình ghi chú', 'content': ''},
                                         external_dock=True)
            note_reader.pack(fill='both', expand=True)
            note_reader.set_reading_preferences(dark=dark)
        paper.pack_forget()
        notes.pack(side='left', fill='both', expand=True)
        getattr(note_reader, method)(*args)

    def tag_selection(tag):
        show_writing()
        if field.tag_ranges('sel'):
            field.tag_add(tag, 'sel.first', 'sel.last')

    def choose_tool_color():
        nonlocal highlights
        if notes is not None and notes.winfo_manager():
            note_reader.choose_color()
            return
        _, color = colorchooser.askcolor(color=highlights, parent=workspace)
        if color:
            highlights = color
            field.tag_configure('dictation_highlight', background=color)

    def edit_history(redo=False):
        if notes is not None and notes.winfo_manager():
            note_reader.redo_action() if redo else note_reader.undo()
        else:
            field.event_generate('<<Redo>>' if redo else '<<Undo>>')

    def clear_tools():
        if notes is not None and notes.winfo_manager():
            note_reader.clear()
        else:
            for tag in ('dictation_highlight', 'dictation_underline'):
                field.tag_remove(tag, '1.0', 'end')

    ttk.Separator(sidebar).pack(fill='x', pady=8)
    tool_list = ttk.Frame(sidebar, style='Dictation.TFrame')

    def toggle_tools():
        if tool_list.winfo_manager():
            tool_list.pack_forget()
            tool_button.configure(text='▧ Công cụ ▸')
        else:
            tool_list.pack(fill='x', pady=(4, 0))
            tool_button.configure(text='▧ Công cụ ▾')

    tool_button = ttk.Button(sidebar, text='▧ Công cụ ▸', command=toggle_tools,
                              style='Dictation.TButton')
    tool_button.pack(fill='x')
    tools = (
        ('✎ Vẽ', lambda: use_note_tool('set_mode', 'draw')),
        ('↔ Cuộn', lambda: use_note_tool('set_mode', 'read') if notes is not None and notes.winfo_manager() else field.focus_set()),
        ('Tô chữ', lambda: tag_selection('dictation_highlight')),
        ('Gạch chân', lambda: tag_selection('dictation_underline')),
        ('▣ Hộp chữ', lambda: use_note_tool('set_mode', 'textbox')),
        ('▧ Thêm hình', lambda: use_note_tool('add_picture')),
        ('Màu', choose_tool_color),
        ('Bút +', lambda: use_note_tool('set_width', 2)),
        ('Bút −', lambda: use_note_tool('set_width', -2)),
        ('↶ Hoàn tác', edit_history),
        ('↷ Làm lại', lambda: edit_history(True)),
        ('⌫ Tẩy', lambda: use_note_tool('set_mode', 'erase')),
        ('Ghi chú', lambda: use_note_tool('set_mode', 'note')),
        ('Xóa đánh dấu', clear_tools),
        ('A+', lambda: change_zoom(zoom.get()+10)),
        ('A−', lambda: change_zoom(zoom.get()-10)),
        ('🔊 Nghe', audio_panel.toggle if audio_panel is not None else lambda: speak_article(app, article)),
    )
    for index, (label, command) in enumerate(tools):
        ttk.Button(tool_list, text=label, command=command, style='Dictation.TButton').grid(
            row=index//2, column=index%2, sticky='ew', padx=1, pady=1)
    tool_list.columnconfigure((0, 1), weight=1)
    apply_theme()
    if next_article:
        app.button(actions, 'Bài tiếp theo →', lambda: navigate(next_article)).pack(side='left')
    return body
