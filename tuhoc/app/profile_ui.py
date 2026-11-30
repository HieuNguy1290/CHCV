"""Account chooser UI only; database operations stay in the application."""
from tuhoc.ui.ui_tokens import font_at
import tkinter as tk
from tkinter import ttk
import time
from tuhoc.ui.ui_motion import MotionJobs, smoothstep
from tuhoc.ui.ui_components import EmptyState
from tuhoc.ui.theme_config import UI_COLORS as C

class ProfilePage:
    def __init__(self, app, parent=None):
        self.app=app; self.jobs=MotionJobs(app, bool(getattr(app,'reduce_motion',False)))
        self.root=tk.Frame(parent or app,bg=C['background']); self.root.pack(fill='both',expand=True)
        self.popup=None; self.cards=[]
        self._scroll_job = None
        self.root.bind('<Destroy>',self._destroy,add='+')
        self.draw()

    def _destroy(self,e):
        if e.widget is self.root:
            self.jobs.cancel_all()
            self._cancel_scroll_restore()

    def _cancel_scroll_restore(self):
        if self._scroll_job is not None:
            self.root.after_cancel(self._scroll_job)
            self._scroll_job = None

    def later(self,fn,ms=16):
        return self.jobs.schedule(lambda:fn() if self.root.winfo_exists() else None,ms)

    def animate(self, duration, draw, done=None):
        if self.jobs.reduced:draw(1);done and done();return
        start=time.perf_counter()
        def tick():
            now=time.perf_counter()
            t=min(1,(now-start)*1000/duration);draw(smoothstep(t))
            if t<1:self.later(tick)
            elif done:done()
        tick()

    def button(self,parent,text,command,primary=False,fg=None):
        b=tk.Button(parent,text=text,command=command,font=('Segoe UI',12,'bold' if primary else 'normal'),
                    bg=C['primary'] if primary else C['surface'],fg='white' if primary else (fg or C['text']),
                    activebackground=C['primary_dark'] if primary else C['tint'],
                    activeforeground='white' if primary else C['text'],bd=0,highlightthickness=2,
                    highlightbackground=C['primary'] if primary else C['surface'],highlightcolor=C['accent'],
                    relief='flat',cursor='hand2',takefocus=True)
        normal_bg = C['primary'] if primary else C['surface']
        hover_bg = C['primary_dark'] if primary else C['tint']
        def update(_event=None, hover=False):
            if b.winfo_exists() and str(b.cget('state')) != 'disabled':
                b.configure(bg=hover_bg if hover else normal_bg)
        b.bind('<Enter>', lambda e: update(e, True), add='+')
        b.bind('<Leave>', lambda e: update(e, False), add='+')
        b.bind('<FocusIn>', lambda e: update(e, True), add='+')
        b.bind('<FocusOut>', lambda e: update(e, False), add='+')
        return b

    def draw(self):
        self._cancel_scroll_restore()
        for w in self.root.winfo_children():w.destroy()
        from tuhoc.ui.theme_backdrop import install_backdrop
        install_backdrop(self.root, self.app)
        self.cards=[]
        head=tk.Frame(self.root,bg=C['background']);head.pack(pady=(65,24))
        logo=tk.Canvas(head,width=76,height=76,bg=C['background'],highlightthickness=0)
        logo.pack();logo.create_rectangle(5,5,71,71,fill=C['primary'],outline='')
        logo.create_text(38,38,text='T',fill='white',font=font_at(32, 'bold'))
        tk.Label(head,text='Cùng Học Cùng Vui xin chào các bạn',font=font_at(30, 'bold'),fg=C['text'],bg=C['background']).pack(pady=(15,2))
        tk.Label(head,text='Hãy tạo tài khoản nếu chưa có',font=font_at(13),fg=C['muted'],bg=C['background']).pack()
        tk.Label(head,text='Phần mềm được phát triển by HiHieu Ver 1.0',font=font_at(8),fg=C['muted'],bg=C['background']).pack(pady=(15,4))
        people=list(self.app.db.students())
        if not people:EmptyState(self.root,'Chào bạn! Hãy tạo tài khoản để bắt đầu.',background=C['background']).pack()
        holder=tk.Frame(self.root,bg=C['background']);holder.pack(fill='x',padx=24)
        canvas=tk.Canvas(holder,bg=C['background'],height=355,highlightthickness=0)
        self.canvas=canvas
        canvas.pack(fill='x',expand=True)
        track=tk.Frame(canvas,bg=C['background'])
        win=canvas.create_window((0,0),window=track,anchor='nw')
        track.bind('<Configure>',lambda e:canvas.configure(scrollregion=canvas.bbox('all')))
        def center(e):
            width=track.winfo_reqwidth();canvas.coords(win,max(0,(e.width-width)//2),0)
        canvas.bind('<Configure>',center)
        def wheel(e):canvas.xview_scroll(-1 if e.delta>0 else 1,'units')
        canvas.bind('<Shift-MouseWheel>',wheel)
        for i,s in enumerate(people):self.profile_card(track,s,i)
        self.new_card(track)
        canvas.configure(xscrollincrement=55)
        if len(people)>3:
            scroll=ttk.Scrollbar(holder,orient='horizontal',command=canvas.xview);scroll.pack(fill='x',padx=32)
            canvas.configure(xscrollcommand=scroll.set)
        offset=getattr(self.app,'_profile_scroll',0)
        def restore_scroll():
            self._scroll_job = None
            canvas.xview_moveto(offset)
        self._scroll_job = self.root.after_idle(restore_scroll)
        self.root.bind('<Delete>',lambda e:self.delete_focused(),add='+')
        self.root.bind('<Escape>',lambda e:self.close_popup(),add='+')

    def profile_card(self,parent,s,index):
        outer=tk.Frame(parent,bg=C['background'],width=276,height=322);outer.pack(side='left',padx=5);outer.pack_propagate(False)
        card=tk.Frame(outer,bg=C['surface'],highlightbackground=C['border'],highlightthickness=2,width=260,height=300)
        card.place(x=8,y=16);card.pack_propagate(False)
        avatar=self.app.db.selected_avatar(s['id']) or s['name'][:1].upper()
        av=tk.Canvas(card,width=80,height=80,bg=C['surface'],highlightthickness=0);av.pack(pady=(18,5))
        av.create_oval(4,4,76,76,fill=C['tint'],outline='');av.create_text(40,40,text=avatar if avatar!='👤' else s['name'][:1].upper(),font=('Segoe UI Emoji',28),fill=C['primary'])
        tk.Label(card,text=s['name'],bg=C['surface'],fg=C['text'],font=font_at(17, 'bold'),wraplength=235).pack()
        tk.Label(card,text=f"Lớp {s['grade']} · Grade {s['grade']}",bg=C['surface'],fg=C['muted'],font=font_at(11)).pack(pady=(4,12))
        start=self.button(card,'Chọn',lambda:self.enter(s),True);start.pack(fill='x',padx=16,ipady=8)
        row=tk.Frame(card,bg=C['surface']);row.pack(pady=10)
        self.button(row,'Đổi tên',lambda:self.rename(s)).pack(side='left',padx=8)
        self.button(row,'Xóa',lambda:self.confirm_delete(s),fg=C['error']).pack(side='left',padx=8)
        # Bind all descendants; entering a label must not cancel the card hover.
        def track_hover(widget):
            widget.bind('<Enter>',lambda e,c=card,o=outer:self._profile_hover_check(c,o),add='+')
            widget.bind('<Leave>',lambda e,c=card,o=outer:self.later(lambda:self._profile_hover_check(c,o),1),add='+')
            for child in widget.winfo_children():track_hover(child)
        track_hover(card)
        start.bind('<FocusIn>',lambda e,s=s:setattr(self,'focused',s))
        start.bind('<Return>',lambda e,s=s:self.enter(s))
        self.cards.append((outer,card,s))
        av.profile_morph_id=s['id']
        card.place_configure(y=16)

    def _profile_hover_check(self,card,outer):
        if not card.winfo_exists():return
        x,y=card.winfo_pointerxy()
        on=(card.winfo_rootx() <= x < card.winfo_rootx()+card.winfo_width() and
            card.winfo_rooty() <= y < card.winfo_rooty()+card.winfo_height())
        self.hover(card,outer,on)

    def hover(self,card,outer,on):
        if not card.winfo_exists():return
        if getattr(card,'_hovered',False)==on:return
        card._hovered=on
        card.configure(highlightbackground=C['primary'] if on else C['border'])
        card.place_configure(y=14 if on else 16)

    def new_card(self,parent):
        outer=tk.Frame(parent,bg=C['background'],width=276,height=322);outer.pack(side='left',padx=5);outer.pack_propagate(False)
        c=tk.Canvas(outer,width=260,height=300,bg=C['background'],highlightthickness=0,cursor='hand2');c.place(x=8,y=16)
        border_items=[]
        for x in range(4,257,15):
            border_items.append(c.create_line(x,3,min(x+8,257),3,fill=C['primary'],width=2))
            border_items.append(c.create_line(x,297,min(x+8,257),297,fill=C['primary'],width=2))
        for y in range(4,297,15):
            border_items.append(c.create_line(3,y,3,min(y+8,297),fill=C['primary'],width=2))
            border_items.append(c.create_line(257,y,257,min(y+8,297),fill=C['primary'],width=2))
        c.create_text(130,115,text='+',font=font_at(46),fill=C['primary'])
        c.create_text(130,185,text='Tạo tài khoản',font=font_at(16, 'bold'),fill=C['text'])
        c.create_text(130,211,text='New profile',font=font_at(12),fill=C['muted'])
        def new_hover(on):
            c.configure(bg=C['tint'] if on else C['background'])
            c.place_configure(y=14 if on else 16)
            for item in border_items:c.itemconfigure(item,fill=C['primary_dark'] if on else C['primary'])
        c.bind('<Enter>',lambda e:new_hover(True),add='+')
        c.bind('<Leave>',lambda e:new_hover(False),add='+')
        c.bind('<Button-1>',lambda e:self.create_popup())
        b=self.button(outer,'<3',self.create_popup);b.place(x=22,y=270,width=230,height=40)

    def dialog(self,title):
        if self.popup:self.close_popup()
        overlay=tk.Frame(self.root,bg=C['tint']);overlay.place(relx=0,rely=0,relwidth=1,relheight=1);overlay.lift()
        panel=tk.Frame(overlay,bg=C['surface'],highlightthickness=2,highlightbackground=C['border'],padx=30,pady=25)
        panel.place(relx=.5,rely=.5,anchor='center',width=420,height=350)
        tk.Label(panel,text=title,font=font_at(20, 'bold'),fg=C['text'],bg=C['surface']).pack(anchor='w',pady=(0,14))
        self.popup=overlay
        def animate_panel(t):
            if panel.winfo_exists():
                panel.place_configure(width=round(399+21*t),height=round(333+17*t))
        self.animate(180,animate_panel)
        return panel

    def close_popup(self):
        if self.popup:
            self.popup.destroy();self.popup=None

    def field(self,panel,label):
        tk.Label(panel,text=label,bg=C['surface'],fg=C['text'],font=font_at(12)).pack(anchor='w')
        entry=tk.Entry(panel,font=font_at(13),bg=C['tint'],fg=C['text'],
                       insertbackground=C['text'],highlightbackground=C['border'],
                       highlightthickness=1,highlightcolor=C['focus'],relief='flat')
        entry.pack(fill='x',ipady=7,pady=(4,8));return entry

    def error(self,panel,msg,field):
        tk.Label(panel,text=msg,fg=C['error'],bg=C['surface'],font=font_at(10)).pack(anchor='w')
        if self.jobs.reduced:return
        if isinstance(field, tk.Entry):
            def animate_field(t):
                if field.winfo_exists():
                    field.configure(highlightbackground=C['error'] if int(t*10)%2==0 else C['border'])
            self.animate(200,animate_field)

    def create_popup(self):
        p=self.dialog('Tạo tài khoản · New profile')
        name=self.field(p,'Họ tên · Full name')
        tk.Label(p,text='Lớp · Grade',bg=C['surface'],fg=C['text'],font=font_at(12)).pack(anchor='w')
        grade=ttk.Combobox(p,values=[str(i) for i in range(1,13)],state='readonly',font=font_at(12));grade.pack(fill='x',pady=5)
        def save():
            n=name.get().strip();g=grade.get()
            if not n or not g:self.error(p,'Vui lòng nhập họ tên và chọn lớp.',name if not n else grade);return
            self.app.db.add_student(n,int(g));self.close_popup();self.draw();self.toast('Đã tạo tài khoản')
        self.button(p,'Tạo',save,True).pack(fill='x',ipady=8,pady=10)
        name.focus_set()

    def rename(self,s):
        p=self.dialog('Đổi tên tài khoản');name=self.field(p,'Họ tên mới');name.insert(0,s['name'])
        def save():
            n=name.get().strip()
            if not n:self.error(p,'Tên không được để trống.',name);return
            try:self.app.db.rename_student(s['id'],n)
            except ValueError as ex:self.error(p,str(ex),name);return
            self.close_popup();self.draw()
        self.button(p,'Lưu tên',save,True).pack(fill='x',ipady=8,pady=10);name.focus_set()

    def confirm_delete(self,s):
        if self.app.recording_session:
            p=self.dialog('Không thể xóa');tk.Label(p,text='Vui lòng dừng ghi âm/ghi hình trước.',bg=C['surface'],fg=C['error']).pack();return
        p=self.dialog('Xóa tài khoản?')
        tk.Label(p,text='Xóa là mất điểm, tiến độ, flashcard, lịch sử.\nDữ liệu không thể khôi phục.',bg=C['surface'],fg=C['error'],justify='left',wraplength=350).pack(anchor='w',pady=8)
        entry=self.field(p,f'Gõ lại chính xác tên: {s["name"]}')
        delete=self.button(p,'Xóa vĩnh viễn',lambda:finish(),True);delete.configure(bg=C['error'],state='disabled');delete.pack(fill='x',ipady=8,pady=12)
        def validate(*_):delete.configure(state='normal' if entry.get()==s['name'] else 'disabled')
        entry.bind('<KeyRelease>',validate)
        def finish():
            if entry.get()!=s['name']:return
            self.app.db.delete_student(s['id']);self.close_popup();self.draw()
        entry.focus_set()

    def delete_focused(self):
        if self.popup:return
        s=getattr(self,'focused',None)
        if s:self.confirm_delete(s)

    def enter(self,s):
        if self.popup or self.app._page_slide.active:return
        navigator=getattr(self.app,'_stage_navigator',None)
        if navigator is not None and navigator.transitioning:return
        self.jobs.cancel_all()
        self.app._profile_scroll=self.canvas.xview()[0]
        self.app.choose(s)

    def toast(self,text):
        t=tk.Label(self.root,text=text,bg=C['primary'],fg='white',font=font_at(12, 'bold'),padx=20,pady=10)
        t.place(relx=.5,rely=.93,anchor='center');self.later(lambda:t.destroy() if t.winfo_exists() else None,2000)
