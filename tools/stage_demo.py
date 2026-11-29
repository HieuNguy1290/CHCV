"""Standalone stage demonstration: python -B -m tools.stage_demo."""
import tkinter as tk
from tuhoc.paths import PROJECT_ROOT
from tuhoc.ui.stage import Actor, Motion, Navigator, Scene, Stage


class DemoScene(Scene):
    def __init__(self, stage, motion, label):
        super().__init__(stage, motion)
        self.label = label

    def build(self):
        for index in range(3):
            card = tk.Label(self.stage, text=f'{self.label} {index + 1}',
                            font=('Segoe UI', 20), bg='white', padx=30, pady=30)
            x, y = 80 + index * 220, 180
            item = self.stage.create_window(x, y, window=card, anchor='nw',
                                            width=190, height=150, tags=('scene',))
            self.actors.append(Actor(self.stage, self.motion, item,
                                     (x, y, 190, 150), delay=index * 45))


def main():
    root = tk.Tk()
    root.geometry('800x520')
    root.title('Stage demo')
    path = PROJECT_ROOT / 'assets' / 'subject_loading_background.png'
    stage = Stage(root, path)
    stage.pack(fill='both', expand=True)
    motion = Motion(root)
    navigator = Navigator(stage, motion)
    number = [0]
    def next_scene():
        label = 'Trang ' + str(number[0] + 1)
        if navigator.go(lambda s, m: DemoScene(s, m, label)):
            number[0] += 1
    button = tk.Button(stage, text='Chuyển trang', command=next_scene)
    stage.create_window(20, 20, window=button, anchor='nw', tags=('overlay',))
    root.after(150, next_scene)
    root.mainloop()


if __name__ == '__main__':
    main()
