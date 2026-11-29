"""Minimal static smoke check for the synchronous page-flow contract."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main():
    targets = {
        ROOT / 'tuhoc' / 'app' / 'profile_ui.py': ('place_configure(y=16)',),
        ROOT / 'tuhoc' / 'app' / 'subject_ui.py': ('card.place_configure(x=8, y=0)',),
        ROOT / 'tuhoc' / 'app' / 'main.py': ('canvas.coords(window, 0, 0)',),
    }
    for path, needles in targets.items():
        text = path.read_text(encoding='utf-8')
        for needle in needles:
            if needle not in text:
                raise SystemExit(f'missing final-state assertion: {needle} ({path})')
    print('page-flow static smoke: PASS')


if __name__ == '__main__':
    main()
