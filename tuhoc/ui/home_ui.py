"""Home dashboard UI only. Reads existing storage; writes only via existing claim API."""
from tuhoc.ui.strings_vi import t
from tuhoc.ui.ui_tokens import COLORS as TOKEN_COLORS, font_at
import datetime
import time
import tkinter as tk
from PIL import Image, ImageDraw, ImageEnhance, ImageOps, ImageTk
from tuhoc.ui.app_theme import asset, button_motion, resolve_image, surface_inset
from tuhoc.ui.theme_images import button_frame, nine_slice
from tuhoc.ui.home_glass import HomeGlass
from tuhoc.ui.ui_components import Card, ProgressRing, ProgressBar, Toast, bind_hover
from tuhoc.ui.ui_motion import smoothstep, MotionJobs
from tuhoc.ui.theme_config import UI_COLORS

class HomeDashboard:
    def __init__(self, app, body):
        self.app=app;self.body=body
        self.jobs=MotionJobs(app, reduced=bool(getattr(app,'reduce_motion',False) or getattr(app,'reduced_motion',False)))
        self.alive=True
        self._slide_restores=[]
        body.bind('<Destroy>',self._destroy,add='+')
        self.render()

    def _destroy(self,event):
        if event.widget is self.body:
            self.alive=False;self.jobs.cancel_all()
            for restore in list(self._slide_restores):
                restore()
            for job in self._timers:
                try:self.app.after_cancel(job)
                except (tk.TclError,RuntimeError):pass
            self._timers.clear()

    def schedule(self,ms,fn):
        if not self.alive:return
        # Clock remains active in reduced-motion mode; animations do not.
        def run():
            self._timers.discard(job)
            self._safe(fn)
        job=self.app.after(ms,run)
        self._timers.add(job)
        return job

    def _safe(self,fn):
        if self.alive and self.body.winfo_exists():fn()

    def label(self,parent,text,size=12,bold=False,fg=None,bg=None,**kw):
        return tk.Label(parent,text=text,font=font_at(size,'bold' if bold else 'normal'),fg=fg or TOKEN_COLORS['text'],bg=bg or parent.cget('bg'),**kw)

    def button(self,parent,text,command,primary=True):
        button=tk.Button(parent,text=text,command=command,font=font_at(11, 'bold'),bg=TOKEN_COLORS['primary'] if primary else TOKEN_COLORS['surface'],fg='white' if primary else TOKEN_COLORS['primary_text'],activebackground=TOKEN_COLORS['primary_dark'] if primary else TOKEN_COLORS['tint'],activeforeground='white' if primary else TOKEN_COLORS['primary_text'],relief='flat',bd=0,padx=12,pady=10,cursor='hand2',takefocus=True,highlightthickness=2,highlightcolor=TOKEN_COLORS['primary'])
        normal=TOKEN_COLORS['primary'] if primary else TOKEN_COLORS['surface']
        hover=TOKEN_COLORS['primary_hover'] if primary else TOKEN_COLORS['tint']
        def paint(color):
            if not self.app._page_slide.active and getattr(button,'_ready',True) and str(button.cget('state')) != 'disabled':button.configure(bg=color)
        button.bind('<Enter>',lambda e:paint(hover),add='+')
        button.bind('<Leave>',lambda e:paint(normal),add='+')
        button.bind('<FocusIn>',lambda e:paint(hover),add='+')
        button.bind('<FocusOut>',lambda e:paint(normal),add='+')
        return button

    def _hover_zoom(self, card, slot):
        """Hover a single card without changing the geometry of its siblings."""
        labels=[child for child in card.winfo_children() if isinstance(child,tk.Label)]
        original=[(label,label.cget('font'),label.cget('fg')) for label in labels]
        state={'active':False}
        def set_hover(active):
            if not card.winfo_exists() or state['active']==active or not getattr(card,'_ready',True):return
            state['active']=active
            # No font or padding changes: these trigger Tk geometry propagation.
            # A stronger border and text emphasis provide a stable zoom-like focus.
            card.configure(highlightbackground=TOKEN_COLORS['primary'] if active else UI_COLORS['border'])
            # Zoom inside the fixed slot: siblings and layout never move.
            if active:
                card.lift()
                card.place_configure(x=-4,y=-4,relwidth=1,relheight=1,width=8,height=8)
            else:
                card.place_configure(x=0,y=0,relwidth=1,relheight=1,width=0,height=0)
            for label,font,fg in original:
                if label.winfo_exists():label.configure(fg=TOKEN_COLORS['primary_text'] if active else fg)
        bind_hover(card,set_hover,region=slot,also=(slot,))

    def render(self):
        app=self.app;sid=app.student['id'];self._timers=set()
        grid=tk.Frame(self.body,bg=TOKEN_COLORS['background']);grid.pack(fill='both',expand=True)
        grid.grid_columnconfigure(0,weight=1);grid.grid_columnconfigure(1,minsize=320)
        left=tk.Frame(grid,bg=TOKEN_COLORS['background']);left.grid(row=0,column=0,sticky='nsew',padx=(0,16))
        right=tk.Frame(grid,bg=TOKEN_COLORS['background'],width=320);right.grid(row=0,column=1,sticky='ns');right.grid_propagate(False)
        # Paint the complete empty dashboard layout before querying progress.
        self._home_left=left;self._home_right=right
        self._title_lbl=next((c for c in self.body.winfo_children() if isinstance(c,tk.Label)),None)
        self._title_done=False
        if self._title_lbl is not None:
            self._title_fg=str(self._title_lbl.cget('fg'));self._title_bg=str(self._title_lbl.cget('bg'))
            self._title_lbl.configure(fg=self._title_bg)
        self._populate()

    def _theme_hero(self, hero, button):
        theme = self.app._display_settings.get('ui_appearance')
        if theme not in ('dark', 'light'):
            return
        background = asset(theme, 'background')
        corner = asset(theme, 'planet_system_corner' if theme == 'dark' else 'sparkle_corner')
        photos = {}
        artwork = {}
        scene_frame = None
        button_state = 'primary'

        def photo(image, state):
            image = image.resize((220, 66), Image.Resampling.LANCZOS)
            if state == 'hover':
                image = ImageEnhance.Brightness(image).enhance(.82)
            if scene_frame is not None:
                x, y = button.winfo_x(), button.winfo_y()
                base = scene_frame.crop((x, y, x + image.width, y + image.height))
                base.alpha_composite(image)
                if button.focus_get() is button:
                    ImageDraw.Draw(base).rounded_rectangle(
                        (1, 1, base.width - 2, base.height - 2), radius=13,
                        outline=TOKEN_COLORS['focus'], width=3)
                image = base
            return ImageTk.PhotoImage(image, master=button)

        for state in ('primary', 'hover', 'pressed'):
            path = asset(theme, 'buttons_baked', state)
            if path:
                try:
                    with Image.open(path) as source:
                        artwork[state] = source.convert('RGBA')
                        photos[state] = photo(artwork[state], state)
                except OSError:
                    continue
        if 'primary' in photos:
            button._theme_photos = photos
            button.configure(image=photos['primary'], compound='center', padx=0, pady=0,
                             fg='#ffffff', activeforeground='#ffffff', bg=hero.cget('bg'),
                             activebackground=hero.cget('bg'),
                             highlightthickness=0)
            def activate(_event):
                button.invoke()
                return 'break'
            button.bind('<space>', activate)
            button.bind('<Return>', activate)
            def refresh_button(state):
                nonlocal button_state
                button_state = state
                selected = state if state in artwork else 'primary'
                photos[selected] = photo(artwork[selected], selected)
                button.configure(image=photos[selected])

            animated_button = self._theme_button_motion(button, theme, refresh_button, photo, photos)
        if background is None:
            return
        try:
            with Image.open(background) as source:
                scene = source.convert('RGB')
                scene.thumbnail((720, 1280))
            decoration = None
            if corner:
                with Image.open(corner) as source:
                    decoration = source.convert('RGBA')
                    decoration.thumbnail((148, 148))
        except OSError:
            return
        backdrop = tk.Label(hero, bd=0, highlightthickness=0)
        hero._theme_backdrop = backdrop
        backdrop.place(x=0, y=0, relwidth=1, relheight=1, bordermode='outside')
        backdrop.lower()
        last_size = None
        cover = None
        job = None
        start = time.monotonic()

        def paint_scene():
            nonlocal scene_frame
            if cover is None:
                return
            frame = cover.copy()
            if decoration is not None and frame.width >= 520:
                sprite = decoration
                if not getattr(self.app, 'reduce_motion', False):
                    period = 120 if theme == 'dark' else 240
                    angle = (time.monotonic() - start) * 360 / period
                    pivot = None if theme == 'light' else tuple(edge * 150 / 512 for edge in sprite.size)
                    sprite = sprite.rotate(-angle, Image.Resampling.BICUBIC, center=pivot)
                frame.alpha_composite(sprite, (frame.width - sprite.width - 100, 0))
            scene_frame = frame
            backdrop._theme_frame = frame
            backdrop._theme_photo = ImageTk.PhotoImage(frame, master=backdrop)
            backdrop.configure(image=backdrop._theme_photo)
            for child in hero.winfo_children():
                if child is backdrop or child is button or getattr(child, '_theme_overlay', False):
                    continue
                self._blend_widget_background(child, frame)
            if artwork and 'primary' in photos:
                refresh_button(button_state)

        def stop(_event=None):
            nonlocal job
            if job is not None:
                hero.after_cancel(job)
                job = None

        def tick():
            nonlocal job
            job = None
            if hero.winfo_ismapped() and not getattr(self.app, 'reduce_motion', False):
                paint_scene()
                job = hero.after(250, tick)

        def paint(event):
            nonlocal last_size, cover
            if event.widget is not hero:
                return
            size = event.width, event.height
            if size != last_size and min(size) >= 2:
                last_size = size
                cover = ImageOps.fit(scene, size, Image.Resampling.LANCZOS).convert('RGBA')
                paint_scene()

        hero.bind('<Configure>', paint, add='+')
        def set_scene(frame):
            nonlocal cover
            cover = frame
            paint_scene()

        hero._theme_scene = set_scene
        for child in hero.winfo_children():
            if child is not backdrop:
                child.bind('<Configure>', lambda _e: paint_scene(), add='+')
        if decoration is not None and not getattr(self.app, 'reduce_motion', False):
            hero.bind('<Map>', lambda _e: tick() if job is None else None, add='+')
            hero.bind('<Unmap>', stop, add='+')
            hero.bind('<Destroy>', stop, add='+')

    def _theme_button_motion(self, button, theme, refresh_button, photo, photos):
        motion = button_motion(theme)
        frames = {}
        deco = ()
        if motion and not getattr(self.app, 'reduce_motion', False):
            try:
                for state in photos:
                    with Image.open(asset(theme, 'buttons_plain', state)) as source:
                        frames[state] = source.convert('RGBA')
                sprites = motion['sprite']
                layers = []
                for role in ('primary', 'glow' if theme == 'dark' else 'shadow'):
                    with Image.open(resolve_image(sprites[role])) as source:
                        layers.append(source.convert('RGBA'))
                deco = tuple(layers)
            except (OSError, KeyError, AttributeError, TypeError):
                frames.clear()

        state = 'primary'
        job = None
        started = time.monotonic()

        def stop(_event=None):
            nonlocal job
            if job is not None:
                button.after_cancel(job)
                job = None

        def tick():
            nonlocal job
            job = None
            if not button.winfo_ismapped() or button.cget('state') == 'disabled':
                return
            elapsed = (time.monotonic() - started) * 1000
            try:
                image = button_frame(frames[state], theme, state, motion, deco, elapsed)
                button._theme_frame = photo(image, state)
                button.configure(image=button._theme_frame)
            except (KeyError, TypeError, ValueError, ZeroDivisionError):
                frames.clear()
                refresh_button(state)
                return
            job = button.after(100, tick)

        def change(new_state):
            nonlocal state, started
            stop()
            state, started = new_state, time.monotonic()
            refresh_button(state)
            if state in frames:
                tick()

        for event, value in (('<Enter>', 'hover'), ('<Leave>', 'primary'),
                             ('<ButtonPress-1>', 'pressed'), ('<ButtonRelease-1>', 'hover'),
                             ('<Map>', 'primary')):
            button.bind(event, lambda _e, s=value: change(s), add='+')
        for event in ('<FocusIn>', '<FocusOut>'):
            button.bind(event, lambda _e: change(state), add='+')
        button.bind('<Unmap>', stop, add='+')
        button.bind('<Destroy>', stop, add='+')
        return bool(frames)

    @staticmethod
    def _blend_widget_background(widget, frame):
        """Use the matching pixels underneath an otherwise opaque Tk child."""
        width, height = widget.winfo_width(), widget.winfo_height()
        if min(width, height) <= 1:
            return
        x, y = widget.winfo_x(), widget.winfo_y()
        patch = frame.crop((x, y, x + width, y + height))
        if isinstance(widget, tk.Label):
            border = int(widget.cget('bd')) + int(widget.cget('highlightthickness'))
            pad_x = border + int(widget.cget('padx'))
            pad_y = border + int(widget.cget('pady'))
            if width <= 2 * pad_x or height <= 2 * pad_y:
                return
            edge = patch.getpixel((width // 2, height // 2))
            patch = patch.crop((pad_x, pad_y, width - pad_x, height - pad_y))
            widget._theme_underlay = ImageTk.PhotoImage(patch, master=widget)
            widget.configure(image=widget._theme_underlay, compound='center',
                             bg='#%02x%02x%02x' % edge[:3])
        elif isinstance(widget, tk.Button):
            border = int(widget.cget('bd')) + int(widget.cget('highlightthickness'))
            if min(width, height) <= 2 * border:
                return
            edge = '#%02x%02x%02x' % patch.getpixel((0, 0))[:3]
            if widget.cget('state') == 'disabled' and getattr(widget, '_glass_text_only', False):
                # Tk stipples images on disabled buttons. Draw the face separately
                # while the native button retains its disabled state and geometry.
                face = getattr(widget, '_glass_face', None)
                if face is None:
                    face = widget._glass_face = tk.Label(
                        widget, text=widget.cget('text'), font=widget.cget('font'),
                        fg=TOKEN_COLORS['text_muted'], bd=0, highlightthickness=0,
                        padx=0, pady=0, compound='center')
                    face.place(x=0, y=0, relwidth=1, relheight=1, bordermode='outside')
                face._theme_underlay = ImageTk.PhotoImage(patch, master=face)
                face.configure(image=face._theme_underlay)
                return
            if getattr(widget, '_glass_text_only', False) and widget.focus_get() is widget:
                ImageDraw.Draw(patch).rounded_rectangle(
                    (1, 1, width - 2, height - 2), radius=6, outline=TOKEN_COLORS['focus'], width=2)
            if widget.cget('state') == 'disabled' or getattr(widget, '_glass_action', False):
                fill = ((80, 130, 220, 89) if widget.cget('state') == 'disabled'
                        else (15, 25, 55, 89))
                shade = Image.new('RGBA', patch.size)
                ImageDraw.Draw(shade).rounded_rectangle(
                    (border, border, width - border - 1, height - border - 1),
                    radius=9, fill=fill)
                patch.alpha_composite(shade)
            patch = patch.crop((border, border, width - border, height - border))
            widget._theme_underlay = ImageTk.PhotoImage(patch, master=widget)
            widget.configure(image=widget._theme_underlay, compound='center', padx=0, pady=0,
                             bg=edge, activebackground=edge, highlightbackground=edge,
                             disabledforeground='#c5d7fa')
        elif isinstance(widget, (ProgressRing, ProgressBar)):
            widget._theme_underlay = ImageTk.PhotoImage(patch, master=widget)
            widget.delete('theme-underlay')
            item = widget.create_image(0, 0, image=widget._theme_underlay,
                                       anchor='nw', tags='theme-underlay')
            widget.tag_lower(item)

    def _theme_panel(self, panel):
        path = asset(self.app._display_settings.get('ui_appearance'), 'surface')
        if path is None:
            return
        try:
            with Image.open(path) as source:
                surface = source.convert('RGBA')
        except OSError:
            return
        backdrop = tk.Label(panel, bd=0, highlightthickness=0, bg=panel.cget('bg'))
        backdrop.place(x=0, y=0, relwidth=1, relheight=1, bordermode='outside')
        backdrop.lower()
        last_size = None

        def paint(_event):
            nonlocal last_size
            size = panel.winfo_width(), panel.winfo_height()
            if size != last_size and min(size) > 2:
                last_size = size
                rgb = tuple(channel // 257 for channel in panel.winfo_rgb(panel.cget('bg')))
                frame = Image.new('RGBA', size, (*rgb, 255))
                frame.alpha_composite(nine_slice(surface, size, surface_inset()))
                backdrop._theme_photo = ImageTk.PhotoImage(frame, master=backdrop)
                backdrop.configure(image=backdrop._theme_photo)
                backdrop._theme_frame = frame
            frame = getattr(backdrop, '_theme_frame', None)
            if frame is not None:
                for child in panel.winfo_children():
                    if child is not backdrop and isinstance(child, tk.Label):
                        self._blend_widget_background(child, frame)

        panel.bind('<Configure>', paint, add='+')
        for child in panel.winfo_children():
            if child is not backdrop and isinstance(child, tk.Label):
                child.bind('<Configure>', paint, add='+')

    def _populate(self):
        if not self.alive:return
        # Cover the grid while widgets are built: any redraw (e.g. update_idletasks used
        # for measuring) can then only paint this veil, never half-built, unhidden widgets.
        veil=tk.Frame(self._home_left.master,bg=TOKEN_COLORS['background']);veil.place(x=0,y=0,relwidth=1,relheight=1)
        try:self._populate_inner()
        finally:
            try:veil.destroy()
            except tk.TclError:pass
            if not self._title_done:self._title_show(None)

    def _populate_inner(self):
        app=self.app;sid=app.student['id']
        # Existing lesson_progress and curriculum theme IDs are authoritative.
        rows=app.db.lesson_progress(sid)
        completed={str(r['topic_id']) for r in rows if r['completed']}
        themes=app._quest_themes()
        next_lesson=None;total=0;done=0
        for theme in themes:
            code=str(theme[0]);title=str(theme[1]) if len(theme)>1 else code
            max_level=app._max_level(code)
            for level in range(1,max_level+1):
                for lesson in range(1,self._lessons(code,level)+1):
                    total+=1;key=f'{code}:{level}:{lesson}'
                    if key in completed:done+=1
                    elif next_lesson is None:next_lesson=(title,level,lesson,code)
        if next_lesson is None and themes:
            theme=themes[0];next_lesson=(str(theme[1]) if len(theme)>1 else str(theme[0]),1,1,str(theme[0]))
        due=len(app.db.words(sid,due=True))
        quests=[]
        try:
            for theme in themes:
                quests.extend(app._quests_for_theme(theme[0]))
        except Exception:pass
        claimed={r[0] for r in app.db.conn.execute('SELECT achievement_id FROM achievement_claims WHERE student_id=?',(sid,))}
        quest_rows=[]
        # One grouped read instead of one SQL query per quest (hundreds on a full curriculum).
        try:
            buckets={}
            for kind,ident,secs in app.db.conn.execute(
                    "SELECT activity_type,activity_id,seconds FROM completion_events WHERE student_id=? "
                    "AND perfect=1 AND seconds>0 AND activity_type IN ('level','lesson_level')",(sid,)):
                buckets.setdefault((kind,str(ident)),[]).append(float(secs))
            def quest_count(q):
                lesson=q.get('lesson')
                key=('level',f"{q['theme']}:{int(q['level'])}") if lesson is None else ('lesson_level',f"{q['theme']}:{int(q['level'])}:{int(lesson)}")
                limit=float(q['max_seconds'])
                return sum(1 for s in buckets.get(key,()) if s<limit)
        except Exception:
            def quest_count(q):
                return app.db.level_achievement_count(sid,q['theme'],q['level'],q['max_seconds'],q.get('lesson'))
        for q in quests:
            count=quest_count(q)
            if q['id'] not in claimed:quest_rows.append((q,count))
        quest_rows.sort(key=lambda x:(x[1]<int(x[0]['required']),-min(x[1],int(x[0]['required']))))
        # Streak based on recorded completion dates, no mutation.
        dates={str(r[0])[:10] for r in app.db.conn.execute('SELECT DISTINCT date(created_at) FROM completion_events WHERE student_id=?',(sid,))} if self._has_column('completion_events','created_at') else set()
        today=datetime.date.today();day=today;streak=0
        if day.isoformat() not in dates:day-=datetime.timedelta(days=1)
        while day.isoformat() in dates:
            streak+=1;day-=datetime.timedelta(days=1)
        left=self._home_left;right=self._home_right
        appearance = app._display_settings.get('ui_appearance')
        dark_glass = appearance == 'dark'
        themed_glass = appearance in ('dark', 'light')
        W={'hooks':{},'cards':[]}
        def stage_0():
            if not self.alive:return
            themed = app._display_settings.get('ui_appearance') in ('dark', 'light')
            hero_bg = TOKEN_COLORS['surface' if themed else 'primary']
            hero_fg = TOKEN_COLORS['text'] if themed else 'white'
            hero=tk.Frame(left,bg=hero_bg,padx=22,pady=20);hero.pack(fill='x',pady=(0,18))
            hero.grid_columnconfigure(0,weight=1)
            self.label(hero,f"Chào {app.student['name']} · Welcome back",12,fg=hero_fg,bg=hero_bg).grid(row=0,column=0,sticky='w')
            new=not completed
            title='Bắt đầu học · Start' if new else f'Tiếp tục: {next_lesson[0]} · Level {next_lesson[1]}' if next_lesson else 'Bắt đầu học · Start'
            self.label(hero,title,19,True,hero_fg,hero_bg,wraplength=510,justify='left').grid(row=1,column=0,sticky='w',pady=(9,5))
            self.label(hero,f'Bài {next_lesson[2]}/{self._lessons(next_lesson[3],next_lesson[1])}' if next_lesson else 'Chọn bài học đầu tiên',11,fg=hero_fg,bg=hero_bg).grid(row=2,column=0,sticky='w')
            btn=self.button(hero,'Học tiếp · Continue' if not new else 'Bắt đầu học · Start',app.topic_page,False)
            btn.grid(row=3,column=0,sticky='w',pady=(16,0))
            btn.bind('<Return>',lambda e:app.topic_page(),add='+')
            lesson_n=self._lessons(next_lesson[3],next_lesson[1]) if next_lesson else 10
            pct=(sum(1 for i in range(1,lesson_n+1) if next_lesson and f'{next_lesson[3]}:{next_lesson[1]}:{i}' in completed)/lesson_n) if next_lesson else 0
            ring=ProgressRing(hero,value=pct,
                              size=96,stroke=8,bg=hero_bg,
                              track=TOKEN_COLORS['border' if themed else 'progress_track'],
                              progress=TOKEN_COLORS['primary' if themed else 'accent'],
                              text_color=hero_fg,text_font=font_at(16,'bold'))
            ring.grid(row=0,column=1,rowspan=4,padx=(12,0))
            self._theme_hero(hero, btn)
            W['hero']=hero
        def stage_1():
            if not self.alive:return
            W['title2']=self.label(left,'Hôm nay học gì? · What to do today',16,True);W['title2'].pack(anchor='w',pady=(0,12))
            shortcuts=tk.Frame(left,bg=TOKEN_COLORS['background']);shortcuts.pack(fill='x')
            W['shortcuts']=shortcuts
            shortcuts.grid_columnconfigure((0,1),weight=1,uniform='short')
            actions=[('▤','Ôn Flashcard',f'{due} thẻ cần ôn',app.flashcards),('▣','Luyện tập','Đọc và chép chính tả',app.reading_menu)]
            for i,(icon,title,sub,action) in enumerate(actions):
                slot=tk.Frame(shortcuts,bg=TOKEN_COLORS['background'],width=10)
                slot.grid(row=0,column=i,sticky='nsew',padx=(0 if i==0 else 5,0 if i==len(actions)-1 else 5),pady=4)
                card=Card(shortcuts)   # child of the common parent so zoom is not clipped by the slot
                self.label(card,icon,21,True,fg=TOKEN_COLORS['primary_text']).pack(anchor='w')
                self.label(card,title,12,True).pack(anchor='w',pady=(7,2))
                self.label(card,sub,10,fg=TOKEN_COLORS['muted'],wraplength=150,justify='left').pack(anchor='w')
                go=self.button(card,'Mở  →',action,False);go.pack(anchor='w',pady=(10,0))
                card.update_idletasks()
                slot.configure(height=card.winfo_reqheight())
                card.place(in_=slot,x=0,y=0,relwidth=1,relheight=1)
                card._ready=False;W['cards'].append(card)
                W.setdefault('hover_slots', []).append((card, slot))
        def stage_2():
            if not self.alive:return
            games=self.button(left,'🎮  Chơi trò chơi · Games',app.games_page,False);games.pack(anchor='w',pady=(16,0))
            games._glass_action = dark_glass
            W['footer']=self.label(left,'Mỗi ngày một chút, bạn sẽ tiến xa hơn! · Keep going!',11,fg=TOKEN_COLORS['muted']);W['footer'].pack(anchor='w',pady=(22,0))
            W['games']=games
        def stage_3():
            if not self.alive:return
            quest=Card(right);quest.pack(fill='x',pady=(0,14))
            self.label(quest,'Nhiệm vụ · Quests',15,True).pack(anchor='w',pady=(0,10))
            for q,count in quest_rows[:3]:
                item=tk.Frame(quest,bg=TOKEN_COLORS['surface']);item.pack(fill='x',pady=5)
                self.label(item,str(q.get('title') or 'Nhiệm vụ'),10,True,wraplength=265,justify='left').pack(anchor='w')
                needed=max(1,int(q['required']))
                self.label(item,f'{min(count,needed)}/{needed} lượt',10,fg=TOKEN_COLORS['muted']).pack(anchor='w')
                progress = min(1, count / needed)
                bar=ProgressBar(item,value=progress,
                                width=265,height=8,bg=TOKEN_COLORS['surface'],
                                track=(255, 255, 255, 20) if dark_glass else
                                (142, 110, 63, 42) if appearance == 'light' else None);bar.pack(anchor='w',pady=(3,5))
                ready=count>=needed
                claim=self.button(item,f"Nhận thưởng · +{q['gems']} ngọc",lambda item=q:self.claim(item),True)
                claim._glass_action = dark_glass
                claim._glass_text_only = appearance == 'light'
                claim.configure(state='normal' if ready else 'disabled');claim.pack(anchor='w')
            if not quest_rows:self.label(quest,'Bạn đã hoàn thành các nhiệm vụ hiện có!',10,fg=TOKEN_COLORS['muted'],wraplength=260).pack(anchor='w')
            self.button(quest,'Xem tất cả nhiệm vụ',app.level_achievements_page,False).pack(anchor='w',pady=(8,0))
            W['quest']=quest
            if not themed_glass:
                self._theme_panel(quest)
        def stage_4():
            if not self.alive:return
            streak_card=Card(right);streak_card.pack(fill='x')
            self.label(streak_card,'Chuỗi ngày học · Streak',15,True).pack(anchor='w')
            self.label(streak_card,f'🔥 {streak} ngày liên tiếp',17,True,fg=TOKEN_COLORS['primary_text']).pack(anchor='w',pady=(12,4))
            clock=self.label(streak_card,'',12,fg=TOKEN_COLORS['muted']);clock.pack(anchor='w')
            def tick():
                now = datetime.datetime.now().strftime('%d/%m/%Y  ·  %H:%M:%S')
                clock.configure(text=now)
                self.schedule(1000, tick)
            tick()
            W['streak']=streak_card
            if not themed_glass:
                self._theme_panel(streak_card)
            self._enter_binding=None

        stage_0();stage_1();stage_2();stage_3();stage_4()
        anchors = [(card, card.winfo_children()[-1], action, icon+' '+title)
                   for card, (icon,title,action) in zip(W['cards'], [
                       ('▤','Ôn Flashcard',app.flashcards), ('▣','Luyện tập',app.reading_menu)])]
        for key, action, title in [('hero',app.topic_page,'Bài học'),
                                   ('quest',app.level_achievements_page,'Nhiệm vụ'),
                                   ('games',app.games_page,'★ Trò chơi')]:
            section = W[key]
            button = section if key == 'games' else next(
                child for child in reversed(section.winfo_children()) if isinstance(child,tk.Button))
            anchors.append((section,button,action,title))
        returning = getattr(app,'_home_return',None)
        app._home_return = None
        app._home_anchor = None
        for section, button, action, title in anchors:
            def open_page(section=section,action=action,title=title):
                if app._navigation_busy or app._page_slide.active:return
                app._home_anchor = (action.__name__,title,app.active_scroll_canvas.yview()[0])
                app.morph.begin(section,'home-forward',title)
                app._navigate_to(action)
                app.morph.arrive('home-forward',app._page_heading)
            button.configure(command=open_page)
            if section is W['hero'] and not hasattr(button, '_theme_photos'):
                button.unbind('<Return>')
            if returning and returning[0] == action.__name__:
                def restore(section=section,button=button):
                    app.active_scroll_canvas.yview_moveto(returning[2])
                    button.focus_set()
                    canvas = app.active_scroll_canvas
                    top = section.winfo_rooty() - canvas.winfo_rooty()
                    if top + section.winfo_height() > 0 and top < canvas.winfo_height():
                        app.morph.arrive('home-return',section)
                    else:
                        app.morph.pending = None
                self.schedule(1,restore)
        self._title_show(None)
        for hook in W['hooks'].values():hook()
        container = app._nav_container
        def enable_hover():
            for card, slot in W['hover_slots']:
                card._ready = True
                self._hover_zoom(card, slot)
                card.event_generate('<Enter>')
            hovered = container.winfo_containing(*container.winfo_pointerxy())
            if isinstance(hovered, tk.Button) and str(hovered).startswith(str(container) + '.'):
                hovered.event_generate('<Enter>')

        enable_hover()
        if themed_glass:
            panels = (*W['cards'], W['hero'], W['quest'], W['streak'])
            for panel in panels:
                panel.configure(highlightthickness=0)
            heading = self._title_lbl
            if heading is not None:
                heading.configure(bd=0, relief='flat', highlightthickness=0, padx=0,
                                  pady=0)
            if appearance == 'light':
                widgets = [W['quest'], W['streak']]
                while widgets:
                    item = widgets.pop()
                    widgets.extend(item.winfo_children())
                    if isinstance(item, tk.Label):
                        item.configure(bd=0, highlightthickness=0, padx=0, pady=0)
                    elif isinstance(item, tk.Button):
                        item._glass_text_only = True
                        item.configure(highlightthickness=0)
            self._glass = HomeGlass(self.body, app.active_scroll_canvas, panels,
                                    W['hero'], self._blend_widget_background,
                                    appearance=appearance, heading=heading,
                                    reduced=app.reduce_motion)

    # ---------- entrance choreography ----------
    def _blend(self,a,b,f):
        x=self.body.winfo_rgb(a);y=self.body.winfo_rgb(b);f=max(0.0,min(1.0,f))
        return '#{:02x}{:02x}{:02x}'.format(*[round((p+(q-p)*f)/257) for p,q in zip(x,y)])

    def _snap(self,root):
        items=[];seen={}
        def walk(w):
            if isinstance(w,tk.Canvas):
                pm=w.master
                items.append({'w':w,'canvas':True,'opts':{'bg':str(w.cget('bg'))},'pbg':seen[pm]['bg'] if pm in seen else TOKEN_COLORS['background']})
                return
            opts={}
            for o in ('bg','fg','highlightbackground','disabledforeground'):
                try:opts[o]=str(w.cget(o))
                except tk.TclError:pass
            seen[w]=opts
            pm=w.master
            items.append({'w':w,'canvas':False,'opts':opts,'pbg':seen[pm]['bg'] if (w is not root and pm in seen) else TOKEN_COLORS['background']})
            for c in w.winfo_children():walk(c)
        walk(root)
        return items

    def _hide(self,items):
        for it in items:
            w=it['w']
            try:
                if it['canvas']:
                    w.configure(bg=TOKEN_COLORS['background']);w.delete('all');continue
                if isinstance(w,tk.Button):w._ready=False
                for o in it['opts']:w.configure(**{o:TOKEN_COLORS['background']})
            except tk.TclError:pass

    def _at(self,ms,fn):
        self.schedule(max(1,int(ms)),fn)

    def _field(self,items,start,dur=220,steps=6):
        """Field (container) fades in first: backgrounds and borders only."""
        for k in range(steps+1):
            f=k/steps
            def go(f=f):
                for it in items:
                    w=it['w'];o=it['opts']
                    try:
                        if it['canvas']:
                            w.configure(bg=self._blend(TOKEN_COLORS['background'],o['bg'],f));continue
                        if isinstance(w,tk.Button):
                            c=self._blend(TOKEN_COLORS['background'],it['pbg'],f)
                            w.configure(bg=c,fg=c,highlightbackground=c)
                            if 'disabledforeground' in o:w.configure(disabledforeground=c)
                            continue
                        c=self._blend(TOKEN_COLORS['background'],o['bg'],f);kw={'bg':c}
                        if 'fg' in o:kw['fg']=c
                        if 'highlightbackground' in o:
                            kw['highlightbackground']=self._blend(TOKEN_COLORS['background'],o['highlightbackground'],f) if (it is items[0] and not isinstance(w,tk.Label)) else c
                        w.configure(**kw)
                    except tk.TclError:pass
            self._at(start+dur*f,go)
        return start+dur

    def _content(self,items,start,stagger=50,dur=200,steps=5,hooks=None):
        """Texts / buttons / canvases fade in one after another, in creation order."""
        hooks=hooks or {}
        index=0
        for it in items:
            w=it['w'];o=it['opts']
            if not it['canvas'] and 'fg' not in o:continue
            t0=start+index*stagger;index+=1
            if it['canvas']:
                def show(w=w,o=o,h=hooks.get(w)):
                    try:
                        w.configure(bg=o['bg'])
                        if h:h()
                    except tk.TclError:pass
                self._at(t0,show);continue
            for k in range(steps+1):
                f=k/steps
                def go(w=w,o=o,pbg=it['pbg'],f=f,last=(k==steps)):
                    try:
                        if last:
                            w.configure(**o)
                            if isinstance(w,tk.Button):w._ready=True
                            return
                        if isinstance(w,tk.Button):
                            bgc=self._blend(pbg,o['bg'],f)
                            kw={'bg':bgc,'fg':self._blend(bgc,o['fg'],f),'highlightbackground':self._blend(pbg,o.get('highlightbackground',pbg),f)}
                            if 'disabledforeground' in o:kw['disabledforeground']=self._blend(bgc,o['disabledforeground'],f)
                            w.configure(**kw)
                        else:
                            w.configure(fg=self._blend(o['bg'],o['fg'],f))
                    except tk.TclError:pass
                self._at(t0+dur*f,go)
        return start+index*stagger+dur

    def _title_show(self,start):
        """Fade the page title in (start=None: show immediately)."""
        self._title_done=True
        lbl=self._title_lbl
        if lbl is None:return
        if start is None:
            try:lbl.configure(fg=self._title_fg)
            except tk.TclError:pass
            return
        for k in range(7):
            f=k/6
            self._at(start+220*f,lambda f=f:lbl.configure(fg=self._blend(self._title_bg,self._title_fg,f)) if lbl.winfo_exists() else None)

    def _intro(self,W):
        if self.jobs.reduced:
            self._title_show(None)
            for h in W['hooks'].values():h()
            for c in W['cards']:c._ready=True
            return
        fields={k:W[k] for k in ('hero','quest','streak') if k in W}
        fields.update({f'card{i}':c for i,c in enumerate(W['cards'])})
        leaves={k:W[k] for k in ('title2','games','footer') if k in W}
        snaps={k:self._snap(w) for k,w in {**fields,**leaves}.items()}
        for sn in snaps.values():self._hide(sn)
        shell=getattr(self.app,'_shell',None)
        delay=shell.content_delay() if shell is not None and hasattr(shell,'content_delay') else 0
        hooks=W['hooks'];T=delay if delay else 100  # shell intro sets the start, else blank page 0.1 s
        self._title_show(T);T+=150   # page title first, then the hero
        # Left column, top -> bottom; every field first, then its content.
        t=self._field(snaps['hero'],T)+70
        t=self._content(snaps['hero'],t,55,hooks=hooks)+60
        t=self._content(snaps['title2'],t,50)+40
        card_end=t
        for i in range(len(W['cards'])):
            fe=self._field(snaps[f'card{i}'],t+i*80)
            card_end=max(card_end,self._content(snaps[f'card{i}'],fe+60,45,hooks=hooks))
        W_cards=W['cards']
        def ready():
            for c in W_cards:c._ready=True
        self._at(card_end,ready)
        t=card_end+40
        t=self._content(snaps['games'],t,50)+40
        if 'footer' in snaps:
            if shell is not None and hasattr(shell,'request_footer'):t=shell.request_footer(t)
            self._content(snaps['footer'],t,50)
        # Right column, top -> bottom, trailing the left by one beat.
        r=T+60
        if 'quest' in snaps:
            r=self._field(snaps['quest'],r)+70
            r=self._content(snaps['quest'],r,45,hooks=hooks)+60
        if 'streak' in snaps:
            r=self._field(snaps['streak'],r)+70
            self._content(snaps['streak'],r,55)

    def _slide_in(self, widget, delay=0, offset=-30):
        """Move a section while a packed placeholder preserves its geometry."""
        if self.jobs.reduced:
            return
        original=widget.pack_info()
        width=widget.winfo_width()
        height=widget.winfo_height()
        slot=tk.Frame(widget.master,width=width,height=height,
                      bg=widget.master.cget('bg'))
        slot.pack_propagate(False)
        slot.pack(before=widget,**original)
        widget.pack_forget()
        widget.place(in_=slot,x=offset,y=0,relwidth=1,relheight=1)
        widget.lift()

        def restore():
            self._slide_restores.remove(restore)
            if widget.winfo_exists() and slot.winfo_exists():
                widget.place_forget()
                widget.pack(before=slot,**original)
            if slot.winfo_exists():
                slot.destroy()

        self._slide_restores.append(restore)

        def begin():
            started=time.perf_counter()

            def step():
                if not self.alive or not widget.winfo_exists():
                    return
                progress=min(1.0,(time.perf_counter()-started)/0.2)
                widget.place_configure(x=round(offset*(1-smoothstep(progress))))
                if progress<1:
                    self.schedule(16,step)
                else:
                    restore()

            step()

        self.schedule(delay,begin)

    def _lessons(self,code,level):
        try:return max(1,int(self.app._lesson_count(code,level)))
        except Exception:return 10

    def _has_column(self,table,column):
        return any(r[1]==column for r in self.app.db.conn.execute(f'PRAGMA table_info({table})'))

    def animate_ring(self,ring,target):
        if self.jobs.reduced: ring.draw(target);return
        start=time.monotonic()
        def frame():
            t=min(1,(time.monotonic()-start)/.4);ring.draw(target*smoothstep(t))
            if t<1:self.jobs.schedule(frame)
        frame()

    def animate_bar(self,bar,target):
        if self.jobs.reduced:bar.value=target;bar.draw(265,8);return
        start=time.monotonic()
        def frame():
            t=min(1,(time.monotonic()-start)/.4);bar.value=target*smoothstep(t);bar.draw(265,8)
            if t<1:self.jobs.schedule(frame)
        frame()

    def claim(self,q):
        sid=self.app.student['id']
        if self.app.db.claim_level_achievement(sid,q):
            Toast(self.body,f"+{q['gems']} ngọc · Đã nhận thưởng")
            self.app.home()
