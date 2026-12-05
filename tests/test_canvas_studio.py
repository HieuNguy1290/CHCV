import tkinter as tk
from tkinter import ttk
import unittest
from unittest.mock import patch

from tuhoc.studio.new_exercise_editors import build
from tuhoc.studio.question_layout_editor import edit_layout
from tuhoc.studio.question_layout_runtime import element
from tuhoc.studio.token_picker import TokenPicker


def pixel_fields(root):
    return [w for w in widgets(root, ttk.Entry) if type(w) is ttk.Entry]


def widgets(root, widget_type):
    matches = [root] if isinstance(root, widget_type) else []
    for child in root.winfo_children():
        matches.extend(widgets(child, widget_type))
    return matches


class StudioTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.addCleanup(self.root.destroy)

    def interact(self, question, layout, action, preview=None, **options):
        errors = []

        def drive():
            window = widgets(self.root, tk.Toplevel)[0]
            try:
                window.update()
                action(window)
            except BaseException as exc:
                errors.append(exc)
                window.destroy()

        self.root.after(60, drive)
        outcome = edit_layout(self.root, question, layout, preview=preview, **options)
        if errors:
            raise errors[0]
        return outcome

    def test_edit_prompt_then_save_without_mutating_input(self):
        question = {'type': 'fill', 'prompt': 'Đề bài cũ', 'answer': 'mèo'}
        updates = []

        def drive(window):
            canvas = next(item for item in widgets(window, tk.Canvas)
                          if item.find_withtag('block:question_text'))
            x1, y1, _, y2 = canvas.coords(canvas.find_withtag('block:question_text')[0])
            x, y = round(x1+30-canvas.canvasx(0)), round((y1+y2)/2-canvas.canvasy(0))
            canvas.event_generate('<ButtonPress-1>', x=x, y=y)
            canvas.event_generate('<ButtonRelease-1>', x=x, y=y)
            with patch.object(tk.Menu, 'tk_popup'):
                canvas.event_generate('<Button-3>', x=x, y=y)
            menu = window._studio_menu
            menu.invoke('Sửa nội dung đề bài')
            editor = widgets(canvas, tk.Text)[0]
            editor.delete('1.0', 'end')
            editor.insert('1.0', 'Đề bài mới\nDòng thứ hai')
            self.assertEqual(updates, [])
            next(b for b in widgets(window, ttk.Button) if b.cget('text') == 'Lưu bố cục').invoke()
            next(b for b in widgets(window, ttk.Button) if b.cget('text') == 'Đóng').invoke()

        self.interact(question, None, drive, on_prompt_saved=updates.append)
        self.assertEqual(updates, ['Đề bài mới\nDòng thứ hai'])
        self.assertEqual(question['prompt'], 'Đề bài cũ')

    def test_pixel_edits_mobile_undo_and_preview(self):
        question = {'id': 'q-drag', 'type': 'fill', 'prompt': 'Điền từ', 'answer': 'mèo'}
        captured = []

        def edit(win):
            def button(label):
                return next(b for b in widgets(win, ttk.Button) if b.cget('text') == label)

            def select(key):
                choices = widgets(win, tk.Listbox)[0]
                choices.selection_clear(0, 'end')
                choices.selection_set(choices.get(0, 'end').index(key))
                choices.event_generate('<<ListboxSelect>>', when='now')
                win.update_idletasks()

            def pixels(values):
                fields = pixel_fields(win)
                self.assertEqual(len(fields), 4)
                for field, value in zip(fields, values):
                    field.delete(0, 'end')
                    field.insert(0, str(value))
                button('Áp dụng (px)').invoke()

            select('input_area')
            pixels((72, 820, 580, 48))
            button('Hoàn tác').invoke()
            self.assertNotEqual(pixel_fields(win)[1].get(), '820')
            button('Làm lại').invoke()
            self.assertEqual(pixel_fields(win)[1].get(), '820')
            combo = widgets(win, ttk.Combobox)[0]
            combo.set('Điện thoại')
            combo.event_generate('<<ComboboxSelected>>')
            pixels((32, 950, 300, 46))
            combo.set('Máy tính')
            combo.event_generate('<<ComboboxSelected>>')
            button('Xem trước Pygame').invoke()
            self.assertTrue(any('image' in [canvas.type(i) for i in canvas.find_all()]
                                for canvas in widgets(win, tk.Canvas)))
            button('Lưu bố cục').invoke()
            next(b for b in widgets(win, ttk.Button) if b.cget("text") == "Đóng").invoke()

        def preview(draft, _owner, on_frame):
            captured.append(draft)
            on_frame((960, 640), b'\xff' * (960 * 640 * 3))

        initial = {'input_area': {'x': .1, 'y': 1.1, 'width': .5, 'height': .1}}
        result = self.interact(question, initial, edit, preview)
        self.assertEqual(result, captured[0])
        self.assertEqual(element({**question, 'layout': result}, 'input_area')['y'], 820)
        self.assertEqual(element({**question, 'layout': result}, 'input_area', (390, 760))['y'], 950)
        self.assertEqual(question['answer'], 'mèo')

        def reopen(win):
            choices = widgets(win, tk.Listbox)[0]
            choices.selection_set(choices.get(0, 'end').index('input_area'))
            choices.event_generate('<<ListboxSelect>>', when='now')
            win.update_idletasks()
            self.assertEqual(pixel_fields(win)[1].get(), '820')
            next(b for b in widgets(win, ttk.Button) if b.cget('text') == 'Lưu bố cục').invoke()
            next(b for b in widgets(win, ttk.Button) if b.cget("text") == "Đóng").invoke()

        self.assertEqual(self.interact(question, result, reopen), result)

    def test_direct_formatting_keeps_unselected_properties(self):
        from tuhoc.studio.studio_text_format import format_segments

        self.assertEqual(format_segments([dict(start=0, end=4, bold=True)], 2, 6, {'italic': True}), [
            dict(start=0, end=2, bold=True),
            dict(start=2, end=4, bold=True, italic=True),
            dict(start=4, end=6, italic=True),
        ])

    def test_text_formatting_is_saved_without_changing_the_question(self):
        question = {'type': 'choice', 'prompt': 'Bốn quả cam', 'options': ['4', '3'], 'answer': '4'}

        def edit(win):
            def button(owner, label):
                return next(b for b in widgets(owner, ttk.Button) if b.cget('text') == label)

            choices = widgets(win, tk.Listbox)[0]
            choices.selection_set(choices.get(0, 'end').index('question_text'))
            choices.event_generate('<<ListboxSelect>>')
            canvas = next(c for c in widgets(win, tk.Canvas) if c.find_withtag('block:question_text'))
            canvas.focus_force()
            canvas.event_generate('<F2>')
            dialog = next(child for child in win.winfo_children() if isinstance(child, tk.Toplevel))
            text = widgets(dialog, tk.Text)[0]
            text.tag_add('sel', '1.0', '1.3')
            text.event_generate('<<Selection>>')
            next(b for b in widgets(dialog, ttk.Checkbutton) if b.cget('text') == 'B · Đậm').invoke()
            next(b for b in widgets(dialog, ttk.Checkbutton) if b.cget('text') == 'U · Gạch chân').invoke()
            combo = widgets(dialog, ttk.Combobox)[0]
            combo.set('DejaVu Serif')
            combo.event_generate('<<ComboboxSelected>>')
            next(b for b in widgets(dialog, ttk.Checkbutton) if b.cget('text') == 'I · Nghiêng').invoke()
            self.assertTrue(text.tag_ranges('format_0'))
            button(dialog, 'Lưu').invoke()
            canvas = next(c for c in widgets(win, tk.Canvas) if c.find_withtag('formatted_text'))
            font = next(canvas.itemcget(item, 'font') for item in canvas.find_withtag('formatted_text')
                        if canvas.itemcget(item, 'text') == 'Bốn')
            self.assertIn('DejaVu Serif', font)
            self.assertIn('underline', font)
            self.assertIn('bold', font)
            unselected = next(canvas.itemcget(item, 'font') for item in canvas.find_withtag('formatted_text')
                              if canvas.itemcget(item, 'text') == 'cam')
            self.assertNotIn('bold', unselected)
            button(win, 'Lưu bố cục').invoke()
            next(b for b in widgets(win, ttk.Button) if b.cget("text") == "Đóng").invoke()

        layout = self.interact(question, None, edit)
        self.assertEqual(layout['version'], 4)
        self.assertFalse(layout['desktop']['question_text'].get('bold', False))
        run = layout['desktop']['question_text']['runs'][0]
        self.assertEqual((run['start'], run['end'], run['font_family']), (0, 3, 'DejaVu Serif'))
        self.assertTrue(run['underline'])
        self.assertTrue(run['italic'])
        self.assertTrue(run['bold'])
        self.assertEqual(question['prompt'], 'Bốn quả cam')
        self.assertEqual(question['answer'], '4')

    def test_window_keeps_footer_reachable(self):
        def check(win):
            self.assertFalse(win.attributes('-fullscreen'))
            self.assertFalse(win.transient())
            buttons = widgets(win, ttk.Button)
            toggle = next(b for b in buttons if b.cget('text') in {'Phóng to cửa sổ', 'Thu nhỏ cửa sổ'})
            toggle.invoke()
            win.update_idletasks()
            save = next(b for b in buttons if b.cget('text') == 'Lưu bố cục')
            self.assertTrue(save.winfo_ismapped())
            bottom = save.winfo_rooty() + save.winfo_height()
            self.assertLessEqual(bottom, win.winfo_rooty() + win.winfo_height())
            save.invoke()
            self.assertTrue(win.winfo_exists())
            self.assertTrue(save.winfo_ismapped())
            next(b for b in widgets(win, ttk.Button) if b.cget("text") == "Đóng").invoke()

        self.interact({'type': 'choice', 'prompt': 'Câu hỏi', 'options': ['Có', 'Không']}, None, check)

    def test_live_canvas_moves_actual_answer_from_its_drawn_position(self):
        import time
        from tuhoc.studio.question_layout_editor import edit_layout

        question = {'type': 'choice', 'prompt': 'Choose the odd one out:',
                    'options': ['Dog', 'Kite', 'Cat', 'Bird']}
        self.root.wm_geometry('1100x770')
        errors = []

        def drive():
            win = widgets(self.root, tk.Toplevel)[0]
            try:
                win.update_idletasks()
                canvas = next(c for c in widgets(win, tk.Canvas) if str(c.cget('takefocus')) == '1')
                deadline = time.monotonic()+8
                while not any(canvas.type(item) == 'image' for item in canvas.find_all()):
                    self.assertLess(time.monotonic(), deadline, [label.cget('text') for label in widgets(win, ttk.Label)])
                    win.update()
                    time.sleep(.02)

                def bounds():
                    return tuple(canvas.coords(canvas.find_withtag('block:option_1')[0]))

                next(b for b in widgets(win, ttk.Button) if b.cget('text') == '+').invoke()
                before = bounds()
                x = round(before[0]+35-canvas.canvasx(0))
                y = round((before[1]+before[3])/2-canvas.canvasy(0))
                canvas.event_generate('<ButtonPress-1>', x=x, y=y)
                canvas.event_generate('<B1-Motion>', x=x+30, y=y+3, state=0x108)
                canvas.event_generate('<ButtonRelease-1>', x=x+30, y=y+3)
                choices = widgets(win, tk.Listbox)[0]
                self.assertEqual(choices.get(choices.curselection()[0]), 'option_1')
                while bounds() == before:
                    self.assertLess(time.monotonic(), deadline, 'Pygame did not redraw the moved answer')
                    win.update()
                    time.sleep(.02)
                self.assertAlmostEqual(bounds()[0]-before[0], 30, delta=2)
                old = bounds()
                deadline = time.monotonic()+4
                x = round(old[0]-canvas.canvasx(0))
                y = round((old[1]+old[3])/2-canvas.canvasy(0))
                canvas.event_generate('<ButtonPress-1>', x=x, y=y)
                canvas.event_generate('<B1-Motion>', x=x+27, y=y, state=0x108)
                while not canvas.find_withtag('drag_feedback'):
                    self.assertLess(time.monotonic(), deadline, 'Resize feedback missing while holding the mouse')
                    win.update()
                    time.sleep(.01)
                self.assertTrue(all(canvas.itemcget(item, 'state') == 'hidden'
                                    for item in canvas.find_withtag('block:option_1')))
                outline = next(item for item in canvas.find_withtag('drag_feedback')
                               if canvas.type(item) == 'rectangle' and canvas.itemcget(item, 'outline') == '#2563eb')
                new = canvas.coords(outline)
                self.assertAlmostEqual((old[2]-old[0]) - (new[2]-new[0]), 27, delta=2)
                canvas.event_generate('<ButtonRelease-1>', x=x+27, y=y)
                next(b for b in widgets(win, ttk.Button) if b.cget('text') == 'Lưu bố cục').invoke()
                next(b for b in widgets(win, ttk.Button) if b.cget("text") == "Đóng").invoke()
            except BaseException as exc:
                errors.append(exc)
                win.destroy()

        self.root.after(80, drive)
        saved = edit_layout(self.root, question, live_question=question)
        if errors:
            raise errors[0]
        self.assertGreater(saved['desktop']['option_1']['x'], 66)
        self.assertLess(saved['desktop']['option_1']['width'], 828)

    def test_overlapping_image_cards_and_prompt_render_live_while_dragging(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        import time
        from PIL import Image

        with TemporaryDirectory() as folder:
            images = {}
            for color in ('blue', 'green', 'red'):
                file = Path(folder) / f'{color}.png'
                Image.new('RGB', (120, 80), color).save(file)
                images[file.name] = str(file)
            question = {'id': 'overlapping-images', 'type': 'image_multi_choice',
                        'prompt': 'Chọn một ảnh', 'answer': 'blue.png',
                        'image_options': [{'image': name} for name in images],
                        '_choice_images': images}
            initial = {'version': 4, 'desktop': {
                f'option_{i}': dict(x=x, y=160, width=235, height=118)
                for i, x in enumerate((85, 195, 580))}}
            errors = []

            def drive():
                win = widgets(self.root, tk.Toplevel)[0]
                try:
                    canvas = next(c for c in widgets(win, tk.Canvas) if str(c.cget('takefocus')) == '1')

                    def bounds(key):
                        items = canvas.find_withtag('block:'+key)
                        return canvas.coords(items[0]) if items else []

                    def wait_for(condition):
                        deadline = time.monotonic() + 8
                        while not condition():
                            self.assertLess(time.monotonic(), deadline)
                            win.update()
                            time.sleep(.01)

                    wait_for(lambda: bounds('option_1') and any(canvas.type(item) == 'image'
                                                              for item in canvas.find_all()))
                    old = bounds('option_1')
                    stationary = bounds('option_0')
                    x = round(old[0]+42-canvas.canvasx(0))
                    y = round(old[1]+45-canvas.canvasy(0))
                    canvas.event_generate('<ButtonPress-1>', x=x, y=y)
                    canvas.event_generate('<B1-Motion>', x=x+60, y=y, state=0x100)
                    wait_for(lambda: bounds('option_1') and bounds('option_1')[0] >= old[0]+59)
                    self.assertEqual(bounds('option_0'), stationary)
                    feedback = canvas.find_withtag('drag_feedback')
                    self.assertTrue(feedback)
                    self.assertTrue(all(canvas.type(item) == 'rectangle' for item in feedback))
                    canvas.event_generate('<ButtonRelease-1>', x=x+60, y=y)
                    prompt = bounds('question_text')
                    x = round(prompt[0]+40-canvas.canvasx(0))
                    y = round(prompt[1]+12-canvas.canvasy(0))
                    canvas.event_generate('<ButtonPress-1>', x=x, y=y)
                    canvas.event_generate('<B1-Motion>', x=x, y=y-69, state=0x100)
                    wait_for(lambda: bounds('question_text') and bounds('question_text')[1] == prompt[1]-69)
                    self.assertEqual(bounds('option_0'), stationary)
                    self.assertTrue(all(canvas.type(item) == 'rectangle'
                                        for item in canvas.find_withtag('drag_feedback')))
                    canvas.event_generate('<ButtonRelease-1>', x=x, y=y-69)
                    for label in ('Lưu bố cục', 'Đóng'):
                        next(b for b in widgets(win, ttk.Button) if b.cget('text') == label).invoke()
                except BaseException as exc:
                    errors.append(exc)
                    win.destroy()

            self.root.after(70, drive)
            saved = edit_layout(self.root, question, initial, live_question=question)
            if errors:
                raise errors[0]
            self.assertEqual(saved['desktop']['option_1']['x'], 255)
            self.assertEqual(saved['desktop']['question_text']['y'], 40)
            self.assertEqual(saved['desktop']['option_0'], initial['desktop']['option_0'])

    def test_drag_at_zoom_with_scrolled_origin(self):
        question = {'type': 'fill', 'prompt': 'Câu hỏi'}
        initial = {'input_area': {'x': 100/960, 'y': 750/640, 'width': 300/960, 'height': 50/640}}

        def edit(win):
            def button(label):
                return next(b for b in widgets(win, ttk.Button) if b.cget('text') == label)

            canvas = max(widgets(win, tk.Canvas), key=lambda w: w.winfo_width()*w.winfo_height())
            button('+').invoke()
            source_y = (16 + 775) * 1.1
            viewport_y = canvas.winfo_height() / 4
            scroll_height = float(canvas.cget('scrollregion').split()[3])
            canvas.yview_moveto((source_y - viewport_y) / scroll_height)
            sx = round((16 + 180)*1.1 - canvas.canvasx(0))
            sy = round(source_y - canvas.canvasy(0))
            self.assertTrue(30 < sy < canvas.winfo_height()-138, (sy, canvas.winfo_height()))
            canvas.event_generate('<ButtonPress-1>', x=sx, y=sy)
            canvas.event_generate('<B1-Motion>', x=sx+44, y=sy+110)
            canvas.event_generate('<ButtonRelease-1>', x=sx+44, y=sy+110)
            button('Lưu bố cục').invoke()
            next(b for b in widgets(win, ttk.Button) if b.cget("text") == "Đóng").invoke()

        result = self.interact(question, initial, edit)
        pixel = element({**question, 'layout': result}, 'input_area')
        self.assertLessEqual(abs(pixel['x']-140), 1)
        self.assertLessEqual(abs(pixel['y']-850), 1)

    def test_group_resize_and_font_are_saved_together(self):
        initial = {'question_text': {'x': .10, 'y': .18, 'width': .25, 'height': .12},
                   'input_area': {'x': .10, 'y': .39, 'width': .25, 'height': .12}}

        def edit(win):
            canvas = max(widgets(win, tk.Canvas), key=lambda w: w.winfo_width()*w.winfo_height())
            for key, state in [('question_text', 0), ('input_area', 1)]:
                item = canvas.find_withtag('block:'+key)[0]
                x1, y1, x2, y2 = canvas.coords(item)
                canvas.event_generate('<ButtonPress-1>', x=round((x1+x2)/2-canvas.canvasx(0)),
                                      y=round((y1+y2)/2-canvas.canvasy(0)), state=state)
                canvas.event_generate('<ButtonRelease-1>')
            handle = canvas.find_withtag('group_handles')[4]
            x1, y1, x2, y2 = canvas.coords(handle)
            x = round((x1+x2)/2-canvas.canvasx(0))
            y = round((y1+y2)/2-canvas.canvasy(0))
            canvas.event_generate('<ButtonPress-1>', x=x, y=y)
            canvas.event_generate('<B1-Motion>', x=x+48, y=y, state=0x100)
            canvas.event_generate('<ButtonRelease-1>', x=x+53, y=y)
            spin = next(widget for widget in widgets(win, ttk.Spinbox) if widget.get() == '24')
            spin.set('29')
            spin.event_generate('<FocusOut>')
            for label in ('Lưu bố cục', 'Đóng'):
                next(b for b in widgets(win, ttk.Button) if b.cget('text') == label).invoke()

        question = {'type': 'fill', 'prompt': 'Nội dung'}
        saved = self.interact(question, initial, edit)
        for key in initial:
            geometry = element({**question, 'layout': saved}, key)
            self.assertEqual(geometry['width'], 293)
            self.assertEqual(geometry['font_size'], 29)

    def test_four_token_collectors(self):
        examples = (
            ('picture_missing_letters', {'image': 'cat.png', 'answer': 'MÈO', 'hidden_indices': [1]}),
            ('sentence_gaps', {'source_text': 'mèo ngủ ngon', 'hidden_indices': [1]}),
            ('passage_gaps', {'source_text': 'mèo ngủ ngon', 'hidden_indices': [1]}),
            ('conversation_gaps', {'dialogue': [{'speaker': 'An', 'text': 'mèo ngủ ngon', 'hidden_indices': [1]}]}),
        )
        for kind, question in examples:
            with self.subTest(kind=kind):
                frame = ttk.Frame(self.root)
                collect = build(frame, kind, question, lambda name: name)
                picker = widgets(frame, TokenPicker)[0]

                def indices():
                    result = collect()
                    if kind == 'conversation_gaps':
                        result = result['dialogue'][0]
                    return result['hidden_indices']

                self.assertEqual(indices(), [1])
                picker.refresh()
                self.assertEqual(indices(), [1])
                widgets(picker, ttk.Checkbutton)[2].invoke()
                self.assertEqual(indices(), [1, 2])
                self.assertEqual((question.get('dialogue') or [question])[0]['hidden_indices'], [1])
                frame.destroy()


if __name__ == '__main__':
    unittest.main()
