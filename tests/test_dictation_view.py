"""Exercise the dictation workspace without writing a learner profile."""
import tkinter as tk
from tkinter import ttk
from tkinter.font import nametofont
from types import SimpleNamespace
import wave

import pytest

from tuhoc.library.dictation_view import AudioPanel, open_dictation


def widgets(parent):
    for child in parent.winfo_children():
        yield child
        yield from widgets(child)


class DictationApp(tk.Tk):
    student = None

    def layout(self, _title):
        page = tk.Frame(self)
        page.pack(fill='both', expand=True)
        return page

    def label(self, parent, text, size, bold=False, **_kwargs):
        return tk.Label(parent, text=text)

    def button(self, parent, text, command):
        return ttk.Button(parent, text=text, command=command)

    action_button = button


def test_expand_preserves_text_undo_and_audio(tmp_path):
    try:
        app = DictationApp()
    except tk.TclError as exc:
        pytest.skip(str(exc))
    audio = tmp_path / 'fixture.wav'
    with wave.open(str(audio), 'wb') as wav:
        wav.setparams((1, 2, 8000, 0, 'NONE', 'not compressed'))
        wav.writeframes(bytes(80000))
    try:
        app.geometry('840x600')
        store = SimpleNamespace(resolve_media=lambda *_: audio)
        article = {'id': 'sample', 'title': 'Bài thử', 'audio': audio.name,
                   'dictation': {'accepted_variants': [], 'equivalences': []}}
        page = open_dictation(app, store, article, lambda: None)
        app.update()
        controls = {w.cget('text'): w for w in widgets(page) if isinstance(w, (ttk.Button, ttk.Checkbutton))}
        field = next(w for w in widgets(page) if isinstance(w, tk.Text))
        panel = next(w for w in widgets(page) if isinstance(w, AudioPanel))
        picker = next(w for w in widgets(page) if isinstance(w, ttk.Combobox))
        text_font = nametofont(field.cget('font'), root=app)
        original_size = text_font.cget('size')
        original_height = field.winfo_height()
        field.insert('1.0', 'Em đi học.')
        panel.play_if_stopped()
        panel.player.seek(750)
        panel.player.pause()
        position = panel.player.position_ms()

        expand = controls['⤢ Phóng lớn']
        expand.invoke()
        app.update()
        workspace = field.winfo_toplevel()
        assert workspace != app and field.winfo_viewable()
        assert field.winfo_height() > original_height
        assert int(panel.wave.cget('height')) == 22
        assert panel.player.paused and panel.player.position_ms() == position
        assert field.get('1.0', 'end-1c') == 'Em đi học.'

        controls['+'].invoke()
        assert text_font.cget('size') > original_size
        controls['−'].invoke()
        assert text_font.cget('size') == original_size
        controls['Đậm'].invoke()
        controls['Nghiêng'].invoke()
        picker.set('Arial')
        picker.event_generate('<<ComboboxSelected>>')
        assert (text_font.cget('family'), text_font.cget('weight'), text_font.cget('slant')) == (
            'Arial', 'bold', 'italic')
        size_picker = next(w for w in widgets(page) if isinstance(w, ttk.Spinbox))
        size_picker.set('24')
        size_picker.event_generate('<FocusOut>')
        assert text_font.cget('size') == 24
        controls['Ẩn thanh bên'].invoke()
        app.update()
        assert not picker.winfo_viewable() and field.winfo_viewable()
        controls['Ẩn thanh bên'].invoke()
        app.update()
        assert picker.winfo_viewable()
        controls['☾ Giao diện tối'].invoke()
        assert field.cget('bg') == '#121A24'
        controls['☾ Giao diện tối'].invoke()
        assert field.cget('bg') == '#FFFDF5'
        assert panel.wave.wave_style == 'mini' and panel.mini_controls.winfo_viewable()
        assert panel.wave.winfo_rootx() < panel.mini_controls.winfo_rootx()

        controls['▧ Công cụ ▸'].invoke()
        app.update()
        assert controls['✎ Vẽ'].winfo_viewable()
        controls['✎ Vẽ'].invoke()
        app.update()
        from tuhoc.lessons.pygame_embedded_reader import EmbeddedReader

        notes = next(w for w in widgets(page) if isinstance(w, EmbeddedReader))
        assert notes.winfo_viewable() and notes.winfo_toplevel() == workspace
        next(w for w in widgets(page) if isinstance(w, ttk.Button)
             and w.cget('text') == '← Về bài chép').invoke()
        assert field.get('1.0', 'end-1c') == 'Em đi học.'

        app.tk.eval(app.tk.call('wm', 'protocol', workspace, 'WM_DELETE_WINDOW'))
        app.update()
        assert field.winfo_toplevel() == app and int(panel.wave.cget('height')) == 62
        assert panel.player.paused and panel.player.position_ms() == position
        field.edit_undo()
        assert field.get('1.0', 'end-1c') == ''

        expand.invoke()
        app.update()
        page.destroy()
        assert not panel.player.active and not workspace.winfo_exists()
    finally:
        app.destroy()
