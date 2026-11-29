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


class LibraryScrollbar(tk.Canvas):
    def __init__(self, parent, command, **kwargs):
        super().__init__(parent, height=18, bg=parent.cget('bg'), highlightthickness=0,
                         bd=0, cursor='hand2', **kwargs)
        self.command = command
        self.first, self.last = 0.0, 1.0
        self.bind('<Configure>', self.paint, add='+')
        self.bind('<Button-1>', self.press, add='+')
        self.bind('<B1-Motion>', self.drag, add='+')

    def set(self, first, last):
        self.first, self.last = float(first), float(last)
        self.paint()

    def paint(self, _event=None):
        self.delete('all')
        width = max(1, self.winfo_width())
        y = self.winfo_height() / 2
        self.create_line(2, y, width-2, y, fill=COLORS['border'], width=5, capstyle='round')
        if self.last >= 1 and self.first <= 0:
            left, right = 2, width-2
        else:
            span = width - 8
            left = 4 + span * self.first
            right = max(left + 36, 4 + span * self.last)
        self.thumb = (left, right)
        self.create_line(left, y, right, y, fill=COLORS['primary'], width=7,
                         capstyle='round', tags='thumb')

    def press(self, event):
        width = max(1, self.winfo_width() - 8)
        fraction = min(1, max(0, (event.x - 4) / width))
        if not self.thumb[0] <= event.x <= self.thumb[1]:
            self.command('moveto', fraction)
        self.drag_origin = event.x
        self.drag_start = self.first

    def drag(self, event):
        span = max(1, self.winfo_width() - 8)
        self.command('moveto', min(1, max(0, self.drag_start + (event.x-self.drag_origin)/span)))


class LibraryMixin:
    def _library_error(self, error):
        messagebox.showerror(title='Thư viện của tôi', message=str(error), parent=self)

    def _library_subject(self):
        return 'tieng_viet' if self.lang == 'vi' else 'tieng_anh'

    def _library_topics_for_current_subject(self, store):
        subject = self._library_subject()
        return [topic for topic in store.topics() if topic['subject'] == subject]

    def library_page(self, mode='read'):
        body = self.layout('Luyện tập')
        store = LibraryStore(self.data_dir)
        try:
            subject = self._library_subject()
            topics = [topic for topic in store.topics() if topic['subject'] == subject]
            topic_ids = {topic['id'] for topic in topics}
            counts = Counter(article['topic_id'] for article in store.texts()
                             if article['topic_id'] in topic_ids)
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
                topic_scroll = LibraryScrollbar(body, command=topic_view.xview)
                topic_view.configure(xscrollcommand=topic_scroll.set)
                topic_view.pack(fill='x')
                topic_scroll.pack(fill='x', pady=(2, 0))
                topic_host = tk.Frame(topic_view, bg=body.cget('bg'))
                topic_window = topic_view.create_window((0, 0), window=topic_host, anchor='nw')
                topic_host.bind('<Configure>', lambda event: topic_view.configure(
                    scrollregion=topic_view.bbox('all')), add='+')
                topic_view.bind('<Configure>', lambda event: topic_view.itemconfigure(
                    topic_window, height=event.height), add='+')
                article_heading = tk.Frame(body, bg=body.cget('bg'))
                article_heading.pack(fill='x', pady=(14, 0))
                article_title = self.label(article_heading, 'Danh sách bài đọc', 15, True)
                article_title.pack(side='left')
                article_counter = self.label(article_heading, '', 10, color=COLORS['muted'])
                article_counter.pack(side='left', padx=8)
                article_host = tk.Frame(body, bg=body.cget('bg'))
                article_host.pack(fill='both', expand=True, pady=(6, 0))
                pager = tk.Frame(body, bg=body.cget('bg'))
                pager.pack(fill='x', pady=(8, 0))
                page_state = {'number': 1}

                def render(needle=''):
                    query = needle.casefold().strip()
                    for child in topic_host.winfo_children():
                        child.destroy()
                    for child in article_host.winfo_children():
                        child.destroy()
                    matches = [topic for topic in topics
                               if not query or query in topic['name'].casefold()]
                    if selected_topic['id'] not in {entry['id'] for entry in matches}:
                        selected_topic['id'] = matches[0]['id'] if matches else None
                    self._library_topic_cards(topic_host, store, matches, counts, mode,
                                              selected_topic, select_topic)
                    topic_host.update_idletasks()
                    topic_view.configure(scrollregion=topic_view.bbox('all'))
                    page_state['number'] = 1
                    render_articles(selected_topic['id'], query)

                def select_topic(topic_id):
                    selected_topic['id'] = topic_id
                    render(search_value.get())

                def render_articles(topic_id, query=''):
                    for child in article_host.winfo_children():
                        child.destroy()
                    selected = next((topic for topic in topics if topic['id'] == topic_id), None)
                    if selected:
                        article_title.configure(text=f"Danh sách bài đọc · {selected['name']}")
                        if not hasattr(article_heading, '_add_article_button'):
                            article_heading._add_article_button = self.action_button(
                                article_heading, '＋ Thêm bài', lambda: None)
                            article_heading._add_article_button.pack(side='right')
                        article_heading._add_article_button.configure(command=lambda key=topic_id: edit_text(
                            self, store, topics, key, None,
                            lambda saved: render(search_value.get()),
                        ), state='normal')
                    else:
                        article_title.configure(text='Danh sách bài đọc')
                        if hasattr(article_heading, '_add_article_button'):
                            article_heading._add_article_button.configure(state='disabled')
                    all_articles = [article for article in store.texts(topic_id)
                                    if article['subject'] == subject
                                    and (not query or query in article['title'].casefold()
                                         or query in article['body'].casefold()
                                         or query in next((topic['name'] for topic in topics
                                                           if topic['id'] == article['topic_id']), '').casefold()
                                         )] if topic_id else []
                    per_page = 10
                    page_count = max(1, (len(all_articles) + per_page - 1) // per_page)
                    page_state['number'] = min(page_state['number'], page_count)
                    start = (page_state['number'] - 1) * per_page
                    articles = all_articles[start:start + per_page]
                    article_counter.configure(text=f"({len(all_articles)} bài)")
                    for article in articles:
                        row = RoundedCard(article_host, bg=COLORS['surface'],
                                          outline=COLORS['border'], radius=12, height=76)
                        row.pack(fill='x', pady=4)
                        row.pack_propagate(False)
                        article_topic = next((topic for topic in topics
                                              if topic['id'] == article['topic_id']), None)
                        image_name = article['image'] or (article_topic or {}).get('image')
                        image_path = store.resolve_media(image_name, 'image') if image_name else None
                        if image_path:
                            try:
                                self._article_thumbnail(row, image_path)
                            except (LibraryError, OSError, ValueError):
                                self._article_placeholder(row, article['topic_id'], store)
                        else:
                            self._article_placeholder(row, article['topic_id'], store)
                        title_frame = tk.Frame(row, bg=COLORS['surface'])
                        topic_name = (article_topic or {}).get('name', '')
                        self.label(title_frame, article['title'], 12, True).pack(anchor='w')
                        self.label(title_frame, topic_name, 10, color=COLORS['muted']).pack(anchor='w')
                        title_window = row.create_window(132, 12, anchor='nw', window=title_frame,
                                                         width=300, height=48)
                        menu_tag = f'article-menu-{article["id"]}'
                        menu_shape = row.create_round_rect(
                            92, 23, 124, 51, 10, fill=COLORS['tint'], outline='',
                            stipple='gray50', tags=(menu_tag,))
                        row.create_text(108, 37, text='···', fill=COLORS['text_muted'],
                                        font=font_at(14, 'bold'), tags=(menu_tag,))
                        row.tag_bind(menu_tag, '<Button-1>', lambda event, entry=article:
                                     self._library_article_menu(store, entry,
                                         lambda: render(search_value.get()), mode))
                        row.tag_bind(menu_tag, '<Enter>', lambda event, canvas=row:
                                     canvas.configure(cursor='hand2'))
                        row.tag_bind(menu_tag, '<Leave>', lambda event, canvas=row:
                                     canvas.configure(cursor=''))
                        read_button = self._rounded_action(row, 'Đọc', lambda key=article['id']:
                                                           self.library_practice(key, 'read'),
                                                           0, 20, width=72, height=36)
                        dictation_button = self._rounded_action(
                            row, 'Chính tả', lambda key=article['id']:
                            self.library_practice(key, 'dictation'), 0, 20, width=88, height=36)
                        def layout_row(event, title=title_window,
                                       read=read_button, dictation=dictation_button, canvas=row):
                            width = max(340, event.width)
                            read_x = width - 174
                            dictation_x = width - 94
                            canvas.coords(title, 132, 12)
                            canvas.itemconfigure(title, width=max(120, read_x - 146))
                            canvas.coords(read, read_x, 20)
                            canvas.coords(dictation, dictation_x, 20)
                        row.bind('<Configure>', layout_row, add='+')
                    for child in pager.winfo_children():
                        child.destroy()
                    self.label(pager, f"{start + 1 if all_articles else 0}–{min(start + per_page, len(all_articles))} / {len(all_articles)} bài",
                               10, color=COLORS['muted']).pack(side='left')
                    pages = tk.Frame(pager, bg=body.cget('bg'))
                    pages.pack(side='right')
                    self._rounded_action(pages, '‹', lambda: change_page(-1), 0, 0, width=34, height=30)
                    visible_pages = range(1, min(page_count, 5) + 1)
                    for number in visible_pages:
                        self._rounded_action(pages, str(number), lambda value=number: set_page(value),
                                             (number - 1) * 38 + 40, 0, width=34, height=30,
                                             primary=number == page_state['number'])
                    if page_count > 5:
                        self.label(pages, '…', 11).place(x=40 + 5 * 38, y=3)
                        self._rounded_action(pages, str(page_count), lambda value=page_count:
                                             set_page(value), 40 + 6 * 38, 0, width=38, height=30)
                    self._rounded_action(pages, '›', lambda: change_page(1),
                                         40 + (7 if page_count > 5 else len(visible_pages)) * 38,
                                         0, width=34, height=30)
                    if not articles:
                        self.label(article_host, 'Chưa có bài đọc phù hợp trong chủ đề này.', 11,
                                   color=COLORS['muted']).pack(anchor='w')

                def set_page(number):
                    page_state['number'] = number
                    render_articles(selected_topic['id'], search_value.get())

                def change_page(delta):
                    set_page(max(1, page_state['number'] + delta))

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
            image_host = tk.Canvas(card, bg=topic['color'], width=208, height=112,
                                   highlightthickness=0, bd=0)
            if topic.get('image'):
                try:
                    self._topic_card_image(image_host, store.resolve_media(topic['image'], 'image'))
                except (LibraryError, OSError, ValueError):
                    image_host.create_text(104, 56, text=topic['icon'], font=font_at(34, 'bold'))
            else:
                image_host.create_text(104, 56, text=topic['icon'], font=font_at(34, 'bold'))
            title_row = tk.Frame(card, bg=COLORS['surface'])
            menu_tag = f'topic-menu-{topic_id}'
            menu_shape = image_host.create_round_rect(
                168, 7, 201, 34, 10, fill='#16231D', outline='', stipple='gray50',
                tags=(menu_tag,))
            menu_shadow = image_host.create_text(185, 20, text='···', fill='#1A211E',
                                                 font=font_at(15, 'bold'), tags=(menu_tag,))
            menu_text = image_host.create_text(184, 19, text='···', fill='#FFFFFF',
                                               font=font_at(15, 'bold'), tags=(menu_tag,))
            image_host.tag_raise(menu_shadow, menu_shape)
            image_host.tag_raise(menu_text, menu_shadow)
            image_host.tag_bind(menu_tag, '<Button-1>',
                                lambda event, entry=topic: self._library_topic_menu(store, entry, mode))
            image_host.tag_bind(menu_tag, '<Enter>', lambda event: image_host.configure(cursor='hand2'))
            image_host.tag_bind(menu_tag, '<Leave>', lambda event: image_host.configure(cursor=''))
            self.label(title_row, topic['name'], 15, True).pack(fill='x', expand=True)
            count_label = self.label(card, f"{counts[topic_id]} bài", 11, color=COLORS['muted'])
            open_button = self.button(card, 'Mở chủ đề', lambda key=topic_id: select_topic(key)
                                      if select_topic else self.library_topic(key, mode))
            card.create_window(1, 1, anchor='nw', window=image_host, width=208, height=112)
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

        width, height, radius = 208, 112, 14
        with Image.open(path) as source:
            source = source.convert('RGBA')
            scale = max(width / source.width, height / source.height)
            resized = source.resize((round(source.width * scale), round(source.height * scale)),
                                    Image.Resampling.LANCZOS)
            left = (resized.width - width) // 2
            top = (resized.height - height) // 2
            canvas = resized.crop((left, top, left + width, top + height))
            mask = Image.new('L', (width, height), 0)
            ImageDraw.Draw(mask).rounded_rectangle((0, 0, width-1, height-1), radius, fill=255)
            canvas.putalpha(mask)
        photo = ImageTk.PhotoImage(canvas, master=parent)
        item = parent.create_image(0, 0, image=photo, anchor='nw', tags=('topic-image',))
        parent._topic_image_photo = photo
        parent.tag_lower(item)

    @staticmethod
    def _article_thumbnail(parent, path):
        from PIL import Image, ImageTk, ImageDraw

        width, height = 72, 52
        with Image.open(path) as source:
            source = source.convert('RGBA')
            scale = max(width / source.width, height / source.height)
            resized = source.resize((round(source.width * scale), round(source.height * scale)),
                                    Image.Resampling.LANCZOS)
            left, top = (resized.width-width)//2, (resized.height-height)//2
            image = resized.crop((left, top, left+width, top+height))
            mask = Image.new('L', (width, height), 0)
            ImageDraw.Draw(mask).rounded_rectangle((0, 0, width-1, height-1), 8, fill=255)
            image.putalpha(mask)
        photo = ImageTk.PhotoImage(image, master=parent)
        widget = tk.Label(parent, image=photo, bg=COLORS['surface'], bd=0)
        widget.image = photo
        parent.create_window(14, 12, anchor='nw', window=widget, width=width, height=height)

    def _article_placeholder(self, parent, topic_id, store):
        topic = next((entry for entry in self._library_topics_for_current_subject(store)
                      if entry['id'] == topic_id), None)
        fill = topic['color'] if topic else COLORS['tint']
        icon = topic['icon'] if topic else '📖'
        parent.create_round_rect(14, 12, 86, 64, 8, fill=fill, outline='')
        parent.create_text(50, 38, text=icon, font=font_at(20, 'bold'))

    def _rounded_action(self, parent, text, command, x, y, *, width=70, height=34, primary=True):
        from tuhoc.ui.ui_components import RoundedButton

        button = RoundedButton(parent, text, command, variant='primary' if primary else 'outline',
                               width=width, height=height)
        return parent.create_window(x, y, anchor='nw', window=button, width=width, height=height)

    def _library_article_menu(self, store, article, refresh, mode):
        menu = tk.Menu(self, tearoff=False)
        menu.add_command(label='Sửa bài', command=lambda: edit_text(
            self, store, self._library_topics_for_current_subject(store), article['topic_id'], article,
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
            topics = self._library_topics_for_current_subject(store)
            topic = next((entry for entry in topics if entry['id'] == topic_id), None)
            if topic is None:
                raise LibraryError('Không tìm thấy chủ đề.')
            articles = [entry for entry in store.texts(topic_id)
                        if entry['subject'] == topic['subject']]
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
            topics = self._library_topics_for_current_subject(store)
            topic = next((entry for entry in topics if entry['id'] == article['topic_id']), None)
            if topic is None or topic['subject'] != article['subject']:
                raise LibraryError('Bài đọc không thuộc môn học đang chọn.')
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
            topic = next((entry for entry in self._library_topics_for_current_subject(store)
                          if entry['id'] == topic_id), None)
            if topic is None or topic['subject'] != article['subject']:
                raise LibraryError('Bài luyện tập không thuộc môn học đang chọn.')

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
