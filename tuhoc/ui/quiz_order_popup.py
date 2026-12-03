"""Show the exercise order choices next to the button that opened them."""

import tkinter as tk

from tuhoc.ui.theme_config import UI_COLORS as C
from tuhoc.ui.ui_components import RoundedButton, rounded_rect


def choose_quiz_order(anchor, on_choose):
    window = anchor.winfo_toplevel()
    previous = getattr(window, '_quiz_order_popup', None)
    if previous is not None and previous.winfo_exists():
        previous.dismiss()
    width, height = 166, 120
    canvas = tk.Canvas(window, width=width, height=height, bg=C['surface'], highlightthickness=0)
    window._quiz_order_popup = canvas
    rounded_rect(canvas, 5, 7, width - 1, height - 1, r=16, fill=C['border'])
    rounded_rect(canvas, 1, 1, width - 5, height - 6, r=16, fill=C['surface'], outline=C['border'])

    def dismiss(event=None):
        window.unbind('<Escape>', escape_binding)
        anchor.unbind('<Destroy>', destroy_binding)
        window._quiz_order_popup = None
        canvas.destroy()
        if event is None or event.type != tk.EventType.Destroy:
            anchor.focus_set()
        return 'break'

    canvas.dismiss = dismiss

    def choose(mode):
        dismiss()
        on_choose(mode)

    buttons = []
    for row, (caption, mode) in enumerate((('Normal', 'normal'), ('Shuffle', 'shuffle'))):
        button = RoundedButton(canvas, caption, lambda value=mode: choose(value),
                               width=134, height=44, variant='outline', background=C['surface'])
        canvas.create_window(14, 10 + row * 49, window=button, anchor='nw')
        buttons.append(button)

    def click_outside(event):
        if not (canvas.winfo_rootx() <= event.x_root < canvas.winfo_rootx() + width
                and canvas.winfo_rooty() <= event.y_root < canvas.winfo_rooty() + height):
            return dismiss()

    def move_focus(event):
        target = buttons[1] if event.widget is buttons[0] else buttons[0]
        target.focus_set()
        return 'break'

    escape_binding = window.bind('<Escape>', dismiss, add='+')
    destroy_binding = anchor.bind('<Destroy>', dismiss, add='+')
    canvas.bind('<ButtonPress-1>', click_outside, add='+')
    for button in buttons:
        for key in ('<Tab>', '<Shift-Tab>', '<Up>', '<Down>'):
            button.bind(key, move_focus)

    anchor_x = anchor.winfo_rootx() - window.winfo_rootx()
    anchor_y = anchor.winfo_rooty() - window.winfo_rooty()
    x = anchor_x + anchor.winfo_width() + 8
    if x + width > window.winfo_width():
        x = anchor_x - width - 8
    x = max(0, min(x, window.winfo_width() - width))
    y = max(0, min(anchor_y + (anchor.winfo_height() - height) // 2, window.winfo_height() - height))
    canvas.place(x=x, y=y)
    canvas.tk.call('raise', canvas._w)
    canvas.update_idletasks()
    canvas.grab_set()
    buttons[0].focus_set()
    return canvas
