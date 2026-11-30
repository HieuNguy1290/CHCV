"""Read desktop theme palettes and resolve their packaged image assets."""
from functools import lru_cache
import json
import re

from tuhoc.paths import PROJECT_ROOT

ROOT = PROJECT_ROOT / 'assets' / 'theme' / 'theme-assets'
STATES = ('primary', 'secondary', 'hover', 'pressed', 'disabled')
ROLES = {'bg': 'background', 'surface': 'surface', 'edge': 'border',
         'text': 'text', 'muted': 'text_muted', 'primary': 'primary',
         'secondary': 'tint', 'focus': 'focus'}


@lru_cache(maxsize=1)
def _manifest():
    try:
        data = json.loads((ROOT / 'theme.json').read_text(encoding='utf-8-sig'))
        if data['version'] == 2 and isinstance(data['themes'], dict):
            return data
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return {}


def _assets(theme, section):
    entry = _manifest().get('themes', {}).get(theme)
    value = entry.get(section) if isinstance(entry, dict) else None
    return value if isinstance(value, dict) else {}


def palette(theme):
    colors = _assets(theme, 'colors')
    if not all(isinstance(colors.get(key), str) and re.fullmatch('#[0-9a-fA-F]{6}', colors[key])
               for key in ROLES):
        return {}
    return {role: colors[key] for key, role in ROLES.items()}


def button_motion(theme):
    return _manifest().get('motion', {}).get(theme, {}).get('button_deco', {})


def surface_inset():
    inset = _manifest().get('common', {}).get('surface', {}).get('nine_slice', 56)
    return inset if type(inset) is int and inset > 0 else 56


def asset(theme, role, state=None):
    if not isinstance(theme, str):
        return None
    assets = _assets(theme, 'assets')
    if state is not None:
        if state not in STATES:
            return None
        buttons = assets.get(role)
        value = buttons.get(state) if isinstance(buttons, dict) else None
    else:
        value = assets.get(role)
    return resolve_image(value)


def resolve_image(value):
    if not isinstance(value, str):
        return None
    try:
        base = ROOT.resolve()
        path = (base / value).resolve()
        if path.is_relative_to(base) and path.suffix == '.png' and path.is_file():
            return path
    except (OSError, RuntimeError, ValueError):
        pass
    return None
