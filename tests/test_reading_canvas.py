import tkinter as tk

import pytest

from tuhoc.lessons.pygame_embedded_reader import ReadingCanvas


@pytest.mark.parametrize('library', [False, True], ids=['lesson', 'library'])
def test_reader_can_return_to_selection_after_text_and_drawing(library):
    from tuhoc.lessons.pygame_embedded_reader import EmbeddedReader
    from tuhoc.library.reading_view import ReadingPage

    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f'Tk display unavailable: {exc}')
    try:
        root.geometry('950x650')
        if library:
            root._display_settings = {}
            page = ReadingPage(root, {'title': 'Bài đọc', 'body': 'Em đi học.',
                                      'image': '', 'glossary': []}, None,
                               lambda: pytest.fail('Escape navigated away while using a tool'))
            page.pack(fill='both', expand=True)
            reader = page.reader
            select = page.selection_button
            leave_tool = page.escape
        else:
            reader = EmbeddedReader(root, {'title': 'Bài đọc', 'content': 'Em đi học.'})
            reader.pack(fill='both', expand=True)
            select = next(button for button in reader._dock_tools.winfo_children()
                          if button.cget('text') == '↖ Chọn (V)')
            leave_tool = reader._escape_tool
        root.update()
        reader.render()

        reader.set_mode('textbox')
        reader.canvas.event_generate('<ButtonPress-1>', x=90, y=190)
        reader._inline_editor[0].insert('1.0', 'Ghi chú')
        reader.canvas.event_generate('<ButtonPress-1>', x=320, y=210)
        assert reader.mode == 'select' and reader._inline_editor is None
        assert [box['text'] for box in reader._annotations] == ['Ghi chú']

        reader.set_mode('draw')
        reader.canvas.event_generate('<ButtonPress-1>', x=220, y=255)
        reader.canvas.event_generate('<B1-Motion>', x=250, y=275, state=0x100)
        reader.canvas.event_generate('<ButtonRelease-1>', x=250, y=275)
        assert len(reader.strokes) == 1
        select.invoke()
        assert reader.mode == 'select'
        reader.canvas.event_generate('<ButtonPress-1>', x=270, y=275)
        reader.canvas.event_generate('<ButtonRelease-1>', x=280, y=280)
        assert len(reader.strokes) == 1
        reader.set_mode('draw')
        leave_tool()
        assert reader.mode == 'select'
        reader.set_mode('draw')
        reader.canvas.focus_force()
        reader.canvas.event_generate('<Control-KeyPress-v>')
        assert reader.mode == 'draw'
        reader.canvas.event_generate('<KeyPress-v>')
        assert reader.mode == 'select'
    finally:
        root.destroy()


def test_library_author_placement_and_alignment():
    from PIL import ImageChops, ImageTk
    from tuhoc.lessons.pygame_embedded_reader import EmbeddedReader
    from tuhoc.library.reading_view import PALETTES

    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f'Tk display unavailable: {exc}')
    try:
        root.geometry('850x600')
        item = {'title': 'Bài đọc', 'content': 'Em đi học.'}
        reader = EmbeddedReader(root, item, reading_palette=PALETTES['paper'], external_dock=True)
        reader.pack(fill='both', expand=True)
        root.update()
        reader.render()
        baseline = ImageTk.getimage(reader._image_ref).convert('RGB')
        body_top = reader._text_lines[0][2]
        author_x = []
        for alignment in ('left', 'center', 'right'):
            item.update(author='Nguyễn Nhật Ánh', author_placement='bottom', author_align=alignment)
            reader.render()
            image = ImageTk.getimage(reader._image_ref).convert('RGB')
            box = ImageChops.difference(baseline, image).getbbox()
            assert box is not None and box[1] >= body_top + reader._previous_layout['line_height']
            author_x.append(box[0])
            assert reader._text_lines[0][2] == body_top
        assert author_x[0] < author_x[1] < author_x[2]
        item['author_placement'] = 'top'
        reader.render()
        image = ImageTk.getimage(reader._image_ref).convert('RGB')
        assert ImageChops.difference(baseline, image).getbbox()[1] < reader._text_lines[0][2]
        assert [line[0] for line in reader._text_lines] == ['Em đi học.']
    finally:
        root.destroy()


def test_scrolling_moves_only_document_items():
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f'Tk display unavailable: {exc}')
    try:
        canvas = ReadingCanvas(root, width=300, height=200, highlightthickness=0)
        canvas.pack()
        canvas.configure(scrollregion=(0, 0, 300, 1000))
        image = tk.PhotoImage(master=root, width=300, height=260)
        background = canvas.create_background(image, header_height=60)
        text = canvas.create_text(20, 500, text='Nội dung', anchor='nw')
        root.update()

        for fraction in (.25, .65, .95, 0):
            canvas.yview('moveto', fraction)
            # Verify native coordinates immediately, before Tk dispatches redraws.
            assert tk.Canvas.canvasy(canvas, 0) == 0
            assert tk.Canvas.coords(canvas, background) == [0, -60]
            assert tk.Canvas.coords(canvas, text) == [20, 500 - canvas.canvasy(0)]
            assert canvas.coords(text) == [20, 500]
    finally:
        root.destroy()
