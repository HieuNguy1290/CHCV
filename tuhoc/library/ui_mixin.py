"""Pages for the shared reading and dictation library."""
import sqlite3
import tkinter as tk
from collections import Counter
from tkinter import messagebox, ttk

from tuhoc.library.dictation_view import open_dictation
from tuhoc.library.migrate_legacy import check_reading_source, migrate_legacy
from tuhoc.library.models import SUBJECTS, LibraryError
from tuhoc.library.reading_view import open_reading
from tuhoc.library.store import LibraryStore
from tuhoc.library.ui_editor import edit_text, edit_topic
from tuhoc.paths import PROJECT_ROOT
from tuhoc.ui.ui_tokens import COLORS, font_at


class RoundedCard(tk.Canvas):
    def __init__(self, parent, *, bg, outline, radius=14, **kwargs):
        super().__init__(parent, bg=parent.cget('bg'), highlightthickness=0,
                         bd=0, **kwargs)
        self.card_bg = bg
        self.outline = outline
        self.radius = radius
        self.bind('<Configure>', self._paint, add='+')
        self._paint()

    def _paint(self, _event=None):
        width, height = self.winfo_width(), self.winfo_height()
        if width < 2 or height < 2:
            return
        background = self.find_withtag('card-background')
        if background:
            self.coords(background[0], *self._round_rect_points(1, 1, width-1, height-1,
                                                                 self.radius))
            self.itemconfigure(background[0], fill=self.card_bg, outline=self.outline)
            return
        self.create_round_rect(1, 1, width-1, height-1, self.radius,
                               fill=self.card_bg, outline=self.outline, width=1,
                               tags='card-background')
        self.tag_lower('card-background')

    @staticmethod
    def _round_rect_points(x1, y1, x2, y2, radius):
        return (x1+radius,y1, x2-radius,y1, x2,y1, x2,y1+radius,
                x2,y2-radius, x2,y2, x2-radius,y2, x1+radius,y2,
                x1,y2, x1,y2-radius, x1,y1+radius, x1,y1)

    def create_round_rect(self, x1, y1, x2, y2, radius, **kwargs):
        points = self._round_rect_points(x1, y1, x2, y2, radius)
        return self.create_polygon(*points, smooth=True, splinesteps=24, **kwargs)


class LibraryMixin:
    def _library_error(self, error):
        messagebox.showerror(title='Thư viện của tôi', message=str(error), parent=self)

    def _library_subject(self):
        return 'tieng_viet' if self.lang == 'vi' else 'tieng_anh'

    def library_page(self, mode='read'):
        body = self.layout('Luyện tập')
        store = LibraryStore(self.data_dir)
        try:
            topics = store.topics()
            counts = Counter(article['topic_id'] for article in store.texts())
        except LibraryError as exc:
            self._library_error(exc)
        else:
            heading = tk.Frame(body, bg=body.cget('bg'))
            heading.pack(fill='x', pady=(0, 10))
            self.label(heading, 'Thư viện luyện tập', 16, True).pack(side='left')
            self.action_button(heading, '＋ Chủ đề mới', lambda: edit_topic(
                self, store, None, self._library_subject(), lambda topic: self.library_page(mode),
            )).pack(side='right')
            search_value = tk.StringVar(self, value='')
            search = ttk.Entry(body, textvariable=search_value)
            search.pack(fill='x', pady=(0, 12))
            if not topics:
                self.label(body, 'Tạo chủ đề đầu tiên để lưu bài đọc và bài chép chính tả.',
                           12).pack(anchor='w', pady=8)
            else:
                selected_topic = {'id': None}
                topic_view = tk.Canvas(body, height=246, bg=body.cget('bg'),
                                       highlightthickness=0, bd=0)
                topic_scroll = ttk.Scrollbar(body, orient='horizontal', command=topic_view.xview)
                topic_view.configure(xscrollcommand=topic_scroll.set)
                topic_view.pack(fill='x')
                topic_scroll.pack(fill='x', pady=(2, 0))
                topic_host = tk.Frame(topic_view, bg=body.cget('bg'))
                topic_window = topic_view.create_window((0, 0), window=topic_host, anchor='nw')
                topic_host.bind('<Configure>', lambda event: topic_view.configure(
                    scrollregion=topic_view.bbox('all')), add='+')
                topic_view.bind('<Configure>', lambda event: topic_view.itemconfigure(
                    topic_window, height=event.height), add='+')
                article_host = tk.Frame(body, bg=body.cget('bg'))
                article_host.pack(fill='both', expand=True, pady=(14, 0))

                def render(needle=''):
                    query = needle.casefold().strip()
                    for child in topic_host.winfo_children():
                        child.destroy()
                    for child in article_host.winfo_children():
                        child.destroy()
                    matches = [topic for topic in store.topics()
                               if not query or query in topic['name'].casefold()]
                    if selected_topic['id'] not in {entry['id'] for entry in matches}:
                        selected_topic['id'] = matches[0]['id'] if matches else None
                    self._library_topic_cards(topic_host, store, matches, counts, mode,
                                              selected_topic, select_topic)
                    topic_host.update_idletasks()
                    topic_view.configure(scrollregion=topic_view.bbox('all'))
                    render_articles(selected_topic['id'], query)

                def select_topic(topic_id):
                    selected_topic['id'] = topic_id
                    render(search_value.get())

                def render_articles(topic_id, query=''):
                    for child in article_host.winfo_children():
                        child.destroy()
                    selected = next((topic for topic in store.topics() if topic['id'] == topic_id), None)
                    if selected:
                        self.label(article_host, f"Bài đọc · {selected['name']}", 15, True).pack(
                            anchor='w', pady=(0, 8))
                        self.action_button(article_host, '＋ Thêm bài', lambda: edit_text(
                            self, store, store.topics(), topic_id, None,
                            lambda saved: render(search_value.get()),
                        )).pack(anchor='e', pady=(0, 6))
                    articles = [article for article in store.texts(topic_id)
                                if not query or query in article['title'].casefold()
                                or query in article['body'].casefold()] if topic_id else []
                    for article in articles:
                        row = tk.Frame(article_host, bg=COLORS['surface'], padx=12, pady=8,
                                       highlightbackground=COLORS['border'], highlightthickness=1)
                        row.pack(fill='x', pady=4)
                        self.label(row, article['title'], 13, True).pack(side='left', fill='x', expand=True)
                        self.button(row, 'Đọc', lambda key=article['id']:
                                    self.library_practice(key, 'read')).pack(side='right', padx=4)
                        self.button(row, 'Chính tả', lambda key=article['id']:
                                    self.library_practice(key, 'dictation')).pack(side='right', padx=4)
                        self.action_button(row, '⋯', lambda entry=article: self._library_article_menu(
                            store, entry, lambda: render(search_value.get()), mode)).pack(side='right', padx=4)
                    if not articles:
                        self.label(article_host, 'Chưa có bài đọc phù hợp trong chủ đề này.', 11,
                                   color=COLORS['muted']).pack(anchor='w')

                search.bind('<KeyRelease>', lambda event: render(search_value.get()), add='+')
                render()
        footer = tk.Frame(body, bg=body.cget('bg'))
        footer.pack(fill='x', pady=14)
        self.action_button(footer, 'Nhập từ dữ liệu cũ',
                           lambda: self._library_import(store, mode)).pack(side='left', padx=(0, 10))
        legacy = self.legacy_reading_topics if mode == 'read' else self.legacy_dictation_page
        self.button(footer, 'Xem bản cũ', legacy).pack(side='left')
        return body

    def _library_topic_cards(self, body, store, topics, counts, mode, selected_topic=None,
                             select_topic=None):
        grid = tk.Frame(body, bg=body.cget('bg'))
        grid.pack(anchor='nw', fill='y')
        for index, topic in enumerate(topics):
            topic_id = topic['id']
            card = RoundedCard(grid, bg=COLORS['surface'], outline=COLORS['border'], radius=14)
            card.pack(side='left', padx=5, pady=5)
            card.configure(width=210, height=220)
            card.pack_propagate(False)
            image_host = tk.Canvas(card, bg=topic['color'], height=112, highlightthickness=0, bd=0)
            image_host.configure(width=190)
            image_host.create_rectangle(0, 0, 190, 112, fill=topic['color'], outline='')
            if topic.get('image'):
                try:
                    self._topic_card_image(image_host, store.resolve_media(topic['image'], 'image'))
                except (LibraryError, OSError, ValueError):
                    image_host.create_text(95, 56, text=topic['icon'], font=font_at(34, 'bold'))
            else:
                image_host.create_text(95, 56, text=topic['icon'], font=font_at(34, 'bold'))
            title_row = tk.Frame(card, bg=COLORS['surface'])
            self.label(title_row, topic['name'], 15, True).pack(side='left', fill='x', expand=True)
            self.action_button(title_row, '⋯', lambda entry=topic: self._library_topic_menu(
                store, entry, mode)).pack(side='right')
            count_label = self.label(card, f"{counts[topic_id]} bài", 11, color=COLORS['muted'])
            open_button = self.button(card, 'Mở chủ đề', lambda key=topic_id: select_topic(key)
                                      if select_topic else self.library_topic(key, mode))
            card.create_window(0, 0, anchor='nw', window=image_host, width=190, height=112)
            card.create_window(10, 120, anchor='nw', window=title_row, width=190, height=28)
            card.create_window(10, 148, anchor='nw', window=count_label, width=190, height=20)
            card.create_window(10, 176, anchor='nw', window=open_button, width=190, height=34)

    def _library_topic_menu(self, store, topic, mode):
        menu = tk.Menu(self, tearoff=False)
        menu.add_command(label='Chủ đề trước ↑',
                         command=lambda: self._library_move_topic(store, topic['id'], -1, mode))
        menu.add_command(label='Chủ đề sau ↓',
                         command=lambda: self._library_move_topic(store, topic['id'], 1, mode))
        menu.add_separator()
        menu.add_command(label='Sửa chủ đề', command=lambda: edit_topic(
            self, store, topic, topic['subject'], lambda saved: self.library_page(mode)))
        menu.add_command(label='Xóa chủ đề', command=lambda: self._library_delete_topic(
            store, topic, mode))
        menu.tk_popup(self.winfo_pointerx(), self.winfo_pointery())

    @staticmethod
    def _topic_card_image(parent, path):
        from PIL import Image, ImageTk, ImageDraw

        width, height, radius = 190, 112, 14
        with Image.open(path) as source:
            source = source.convert('RGBA')
            source.thumbnail((width, height), Image.Resampling.LANCZOS)
            canvas = Image.new('RGBA', (width, height), '#ffffff')
            canvas.alpha_composite(source, ((width-source.width)//2, (height-source.height)//2))
            mask = Image.new('L', (width, height), 0)
            ImageDraw.Draw(mask).rounded_rectangle((0, 0, width-1, height-1), radius, fill=255)
            canvas.putalpha(mask)
        photo = ImageTk.PhotoImage(canvas, master=parent)
        widget = tk.Label(parent, image=photo, bg=parent.cget('bg'), bd=0)
        widget.image = photo
        parent.create_window(95, 56, window=widget, width=190, height=112)

    def _library_article_menu(self, store, article, refresh, mode):
        menu = tk.Menu(self, tearoff=False)
        menu.add_command(label='Sửa bài', command=lambda: edit_text(
            self, store, store.topics(), article['topic_id'], article,
            lambda saved: refresh(),
        ))
        menu.add_command(label='Xóa bài', command=lambda: self._library_delete_text(store, article, mode))
        menu.tk_popup(self.winfo_pointerx(), self.winfo_pointery())

    def _library_move_topic(self, store, topic_id, offset, mode):
        try:
            store.move_topic(topic_id, offset)
            self.library_page(mode)
        except LibraryError as exc:
            self._library_error(exc)

    def _library_delete_topic(self, store, topic, mode):
        try:
            count = len(store.texts(topic['id']))
            detail = f' và {count} bài viết' if count else ''
            if messagebox.askyesno(title='Xóa chủ đề',
                                   message=f"Xóa chủ đề “{topic['name']}”{detail}?", parent=self):
                store.delete_topic(topic['id'], cascade=bool(count))
                self.library_page(mode)
        except LibraryError as exc:
            self._library_error(exc)

    def library_topic(self, topic_id, mode='read'):
        store = LibraryStore(self.data_dir)
        try:
            topics = store.topics()
            topic = next((entry for entry in topics if entry['id'] == topic_id), None)
            if topic is None:
                raise LibraryError('Không tìm thấy chủ đề.')
            articles = store.texts(topic_id)
            progress = {(record['text_id'], record['mode']): record
                        for record in self.db.library_progress(self.student['id'])} if self.student else {}
        except (LibraryError, sqlite3.Error) as exc:
            self._library_error(exc)
            return None
        body = self.layout(f"{topic['icon']} {topic['name']}")
        actions = tk.Frame(body, bg=body.cget('bg'))
        actions.pack(fill='x', pady=(0, 10))
        self.button(actions, '← Luyện tập', lambda: self.library_page(mode)).pack(side='left')
        self.action_button(actions, '＋ Bài mới', lambda: edit_text(
            self, store, topics, topic_id, None, lambda article: self.library_article(article['id'], mode),
        )).pack(side='left', padx=8)
        if not articles:
            self.label(body, 'Chủ đề này chưa có bài viết.', 12).pack(anchor='w')
        for article in articles:
            text_id = article['id']
            row = tk.Frame(body, bg=COLORS['surface'], padx=12, pady=7)
            row.pack(fill='x', pady=4)
            reading = progress.get((text_id, 'read'))
            dictation = progress.get((text_id, 'dictation'))
            self.label(row, article['title'], 12, True).pack(side='left', fill='x', expand=True)
            def open_article(key=text_id,anchor=row,title=article['title']):
                morph=getattr(self,'morph',None)
                if morph:
                    morph.begin(anchor,f'article:{key}',title)
                return self.library_article(key,mode)
            self.button(row, 'Đọc', lambda key=text_id: self.library_practice(key, 'read')).pack(side='right', padx=4)
            self.button(row, 'Chính tả', lambda key=text_id: self.library_practice(key, 'dictation')).pack(side='right', padx=4)
            morph=getattr(self,'morph',None)
            if morph:
                morph.arrive(f'library-row:{text_id}',row)
        return body

    def library_article(self, text_id, mode='read'):
        store = LibraryStore(self.data_dir)
        try:
            article = store.get_text(text_id)
            topics = store.topics()
        except LibraryError as exc:
            self._library_error(exc)
            return None
        topic_id = article['topic_id']
        body = self.layout(article['title'])
        heading=getattr(self,'_page_heading',None)
        morph=getattr(self,'morph',None)
        if morph:
            morph.arrive(f'article:{text_id}',heading)
        def back_to_topic():
            if morph:
                morph.begin(heading,f'library-row:{text_id}',article['title'])
            return self.library_topic(topic_id,mode)
        self.button(body, '← Luyện tập', back_to_topic).pack(anchor='w')
        self.label(body, f"{SUBJECTS[article['subject']]} · Mức độ {article['level']}", 11,
                   color=COLORS['muted']).pack(anchor='w', pady=8)
        if article['image']:
            try:
                self._library_image(body, store.resolve_media(article['image'], 'image'))
            except (LibraryError, OSError, ValueError) as exc:
                self._library_error(exc)
        actions = tk.Frame(body, bg=body.cget('bg'))
        actions.pack(anchor='w', pady=8)
        label = 'Chép chính tả' if mode == 'dictation' else 'Đọc'
        def practice():
            if morph:
                morph.begin(heading,f'practice:{text_id}',article['title'])
            return self.library_practice(text_id,mode)
        self.button(actions, label, practice).pack(side='left')
        if article['glossary']:
            self.label(body, 'Từ khó', 14, True).pack(anchor='w', pady=(14, 4))
            for item in article['glossary']:
                self.label(body, f"{item['word']} — {item['meaning']}", 12).pack(anchor='w')
        edit_actions = tk.Frame(body, bg=body.cget('bg'))
        edit_actions.pack(anchor='w', pady=12)
        self.action_button(edit_actions, 'Sửa bài', lambda: edit_text(
            self, store, topics, topic_id, article, lambda saved: self.library_article(saved['id'], mode),
        )).pack(side='left', padx=(0, 8))
        self.action_button(edit_actions, 'Xóa bài', lambda: self._library_delete_text(
            store, article, mode,
        )).pack(side='left')
        return body

    @staticmethod
    def _library_image(body, path):
        from PIL import Image, ImageTk

        with Image.open(path) as image:
            image.thumbnail((540, 310))
            photo = ImageTk.PhotoImage(image, master=body)
        widget = tk.Label(body, image=photo, bg=COLORS['surface'])
        widget.image = photo
        widget.pack(anchor='w', pady=8)

    def _library_delete_text(self, store, article, mode):
        if messagebox.askyesno(title='Xóa bài viết',
                               message=f"Xóa bài “{article['title']}”?", parent=self):
            try:
                store.delete_text(article['id'])
                self.library_topic(article['topic_id'], mode)
            except LibraryError as exc:
                self._library_error(exc)

    def library_practice(self, text_id, mode):
        store = LibraryStore(self.data_dir)
        try:
            article = store.get_text(text_id)
            topic_id = article['topic_id']

            def back():
                morph=getattr(self,'morph',None)
                page=getattr(self,'_library_reading_page',None)
                anchor=page.center if mode=='read' and page is not None else getattr(self,'_page_heading',None)
                if morph:
                    morph.begin(anchor,f'library-row:{text_id}',article['title'])
                return self.library_topic(topic_id, mode)

            if mode == 'read':
                return open_reading(self, store, article, back)
            articles = store.texts(topic_id)
            index = next((i for i, entry in enumerate(articles) if entry['id'] == text_id), None)
            if index is None:
                raise LibraryError('Không tìm thấy bài viết trong chủ đề.')
            next_article = None
            if index + 1 < len(articles):
                next_id = articles[index + 1]['id']

                def next_article():
                    return self.library_practice(next_id, 'dictation')

            return open_dictation(self, store, article, back, next_article)
        except (LibraryError, sqlite3.Error) as exc:
            self._library_error(exc)
            return None

    def _library_import(self, store, mode):
        subject = self._library_subject()
        path = PROJECT_ROOT / 'mon_hoc' / subject / 'dictation' / 'dap_an_chinh_ta.json'
        if subject == 'tieng_viet' and not path.is_file():
            path = self.data_dir / 'vi' / 'dictation' / path.name
        reading_errors = []
        reading_rows = self._levels('reading')
        try:
            check_reading_source(self.curriculum.data_dir / 'content_library' / 'level_reading.json')
            reading_errors = [error for error in self.curriculum.errors
                              if error.startswith(('reading:', 'reading,'))]
        except LibraryError as exc:
            reading_errors.append(str(exc))
            reading_rows = []
        try:
            summary = migrate_legacy(store, subject, dictation_file=path if path.is_file() else None,
                                     reading_rows=reading_rows, image_resolver=self.media_file)
        except LibraryError as exc:
            self._library_error(exc)
            return
        summary['skipped'] += sum(error.startswith('reading, dòng ') for error in reading_errors)
        summary['warnings'].extend(reading_errors)
        message = (f"{SUBJECTS[subject]} · Đã nhập {summary['imported']} bài, "
                   f"bỏ qua {summary['skipped']} bài.")
        if summary['warnings']:
            warnings = summary['warnings']
            message += '\n\n' + '\n'.join(warnings[:8])
            if len(warnings) > 8:
                message += f'\nCòn {len(warnings) - 8} thông báo.'
        messagebox.showinfo(title='Nhập từ dữ liệu cũ', message=message, parent=self)
        self.library_page(mode)
