# Media and windows

Audio, images, recording, Tk/SDL windows, DPI, and IME.

## Entry points

- [`tuhoc/exercises/pygame_window_utils.py`](../../tuhoc/exercises/pygame_window_utils.py)
- [`tuhoc/exercises/pygame_session_guard.py`](../../tuhoc/exercises/pygame_session_guard.py)
- [`tuhoc/storage/recording_tools.py`](../../tuhoc/storage/recording_tools.py)

## Task-specific checks

Identify the Tk thread or SDL session that owns the resource. Check opening, closing, and cleanup. Use Windows acceptance testing for changes to DPI, IME, audio, or window management.
