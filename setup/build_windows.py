"""Build the standalone Windows app and Inno Setup installer."""
import argparse
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
DATA_ROOTS = {'assets', 'mon_hoc', 'content_library', 'vietnamese_levels', 'DU_LIEU_MAU'}
DATA_TYPES = {'.json', '.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp',
              '.svg', '.ico', '.ttf', '.otf', '.mp3', '.wav', '.ogg', '.mp4', '.webm'}
CONTENT_JSON = {'display_names.json', 'level_blocks.json', 'level_lessons.json',
                'level_questions.json', 'level_reading.json', 'level_vocab.json',
                'themes.json', 'mode_cards.json', 'dap_an_chinh_ta.json',
                'exam_questions.json', 'exam_reading_groups.json', 'exam_config.json'}
PRIVATE = re.compile(
    r'backup|^\.|accounts?|profiles?|password|secret|token|credential|settings|hien_thi|'
    r'exam_results|progress|flashcards?|user_data|^logs?$', re.I)


def stage_content(destination):
    files = subprocess.check_output(['git', 'ls-files', '-z'], cwd=ROOT)
    for name in files.decode('utf-8').split('\0'):
        if not name:
            continue
        path = Path(name)
        puzzle = path.is_relative_to(Path('Games/Puzzle/portable-windows'))
        puzzle_icon = path.as_posix() == 'Games/Puzzle/web/icon-192.png'
        toan_thu_game = path.as_posix() == 'assets/toan_thu/main.html'
        cefr_resource = (path.parent == Path('mon_hoc/tieng_anh/content_library/flashcards_cefr')
                         and path.name in {'A1.json', 'A2.json', 'B1.json', 'B2.json', 'C1.json', 'C2.json',
                                           'sources.json'})
        if not (puzzle or puzzle_icon or toan_thu_game) and (
            path.parts[0] not in DATA_ROOTS or path.suffix.lower() not in DATA_TYPES
        ):
            continue
        if not cefr_resource and any(PRIVATE.search(part) for part in path.parts):
            continue
        if (not (puzzle or cefr_resource) and path.suffix.lower() == '.json'
                and path.name not in CONTENT_JSON
                and not (path.parts[0] == 'assets' and path.name == 'theme.json')):
            continue
        source = ROOT / path
        if not source.is_file() or not source.resolve().is_relative_to(ROOT):
            raise ValueError(f'Invalid content path: {path}')
        target = destination / path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--version', required=True)
    parser.add_argument('--iscc', required=True)
    args = parser.parse_args()
    if not re.fullmatch(r'\d+\.\d+\.\d+', args.version):
        parser.error('Version must use MAJOR.MINOR.PATCH.')
    if sys.platform != 'win32' or struct.calcsize('P') != 8:
        parser.error('Build requires 64-bit Windows Python.')
    output = ROOT / 'setup' / 'output' / args.version
    output.mkdir(parents=True, exist_ok=False)
    subprocess.run([
        sys.executable, '-m', 'nuitka', '--standalone', '--enable-plugin=tk-inter',
        '--include-package=tuhoc', '--include-package=exam_content',
        '--windows-console-mode=disable', '--assume-yes-for-downloads',
        f'--output-dir={output}', '--output-filename=CungHocCungVui.exe', 'main.py',
    ], cwd=ROOT, check=True)
    app = output / 'main.dist'
    if not (app / 'CungHocCungVui.exe').is_file():
        raise FileNotFoundError(app / 'CungHocCungVui.exe')
    stage_content(app)
    subprocess.run([
        args.iscc, f'/DAppVersion={args.version}', f'/DPayload={app}',
        f'/O{output}', str(ROOT / 'setup' / 'windows.iss'),
    ], check=True)


if __name__ == '__main__':
    main()
