"""Build an Inno Setup update from two preserved Windows distributions."""
import argparse
from hashlib import file_digest
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from build_windows import ROOT


def inventory(root):
    if not (root / 'CungHocCungVui.exe').is_file():
        raise ValueError(f'Missing application build: {root}')
    result = {}
    for file in sorted(root.rglob('*')):
        if file.is_symlink() or (file.is_file() and not file.resolve().is_relative_to(root.resolve())):
            raise ValueError(f'Unsafe build path: {file}')
        if file.is_file():
            name = str(file.relative_to(root)).replace('/', '\\')
            if any(c in name for c in '{}"%*?\r\n') or file.suffix.lower() in {
                '.db', '.sqlite', '.sqlite3', '.log', '.py', '.pyc',
            }:
                raise ValueError(f'Unexpected distribution file: {name}')
            with file.open('rb') as stream:
                result[name] = file_digest(stream, 'sha256').hexdigest()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--from-version', required=True)
    parser.add_argument('--to-version', required=True)
    parser.add_argument('--iscc', required=True)
    args = parser.parse_args()
    old, new = args.from_version, args.to_version
    if not all(re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+', v) for v in (old, new)):
        parser.error('Use MAJOR.MINOR.PATCH versions.')
    if tuple(map(int, old.split('.'))) >= tuple(map(int, new.split('.'))):
        parser.error('Target version must be newer.')

    output = ROOT / 'setup' / 'output'
    base, target = (output / v / 'main.dist' for v in (old, new))
    before, after = inventory(base), inventory(target)
    # A case-only rename is ambiguous on Windows. Use a full setup instead.
    folded = {name.casefold(): name for name in before | after}
    if len(folded) != len(before | after):
        parser.error('Case-only path changes require a full setup.')
    changed = [name for name in after if before.get(name) != after[name]]
    removed = sorted(before.keys() - after.keys())
    destination = output / f'{old}-to-{new}'
    destination.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        stage = Path(folder)
        entries = ['[Files]']
        for index, name in enumerate(changed):
            # Numbered staging files avoid quoting the original name in Source.
            shutil.copyfile(target.joinpath(*name.split('\\')), stage / str(index))
            parent, _, leaf = name.rpartition('\\')
            dest = '{app}' + ('\\' + parent if parent else '')
            entries.append(f'Source: "{index}"; DestDir: "{dest}"; DestName: "{leaf}"; Flags: ignoreversion')
        entries.append('[InstallDelete]')
        for name in removed:
            entries.append(f'Type: files; Name: "{{app}}\\{name}"')
        checks = ['function CheckBase(Dir: String): Boolean;', 'begin', '  Result := False;']
        for name, digest in before.items():
            path = name.replace("'", "''")
            checks.append(f"  if not HasHash(Dir + '\\{path}', '{digest}') then Exit;")
        checks.extend(['  Result := True;', 'end;'])
        template = (ROOT / 'setup' / 'update.iss').read_text(encoding='utf-8')
        script = template.replace('@FILES@', '\n'.join(entries)).replace('@CHECKS@', '\n'.join(checks))
        script_path = stage / 'update.iss'
        script_path.write_text(script, encoding='utf-8-sig')
        subprocess.run([args.iscc, f'/DBaseVersion={old}', f'/DAppVersion={new}',
                        f'/O{destination}', str(script_path)], check=True)
    print(f'{len(changed)} changed or new files, {len(removed)} removed files.')


if __name__ == '__main__':
    main()
