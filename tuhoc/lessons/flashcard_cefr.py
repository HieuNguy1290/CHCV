"""Bundled English vocabulary and per-profile review state."""

from functools import lru_cache
import json
import time

from tuhoc.paths import PROJECT_ROOT

LEVELS = ('A1', 'A2', 'B1', 'B2', 'C1', 'C2')
TOPICS = {'home': 'Nhà cửa', 'school': 'Trường học', 'food': 'Ăn uống',
          'daily': 'Đời sống', 'travel': 'Đi lại', 'work': 'Công việc',
          'discussion': 'Thảo luận', 'news': 'Tin tức và xã hội',
          'general': 'Từ vựng chung'}
RESOURCE_DIR = PROJECT_ROOT / 'mon_hoc' / 'tieng_anh' / 'content_library' / 'flashcards_cefr'


@lru_cache(maxsize=len(LEVELS))
def load_level(level):
    if level not in LEVELS:
        raise ValueError(f'Cấp CEFR không hợp lệ: {level}')
    return json.loads((RESOURCE_DIR / f'{level}.json').read_text(encoding='utf-8'))


def source_notice():
    return json.loads((RESOURCE_DIR / 'sources.json').read_text(encoding='utf-8'))['display']


def review_state(conn, student):
    exists = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='flashcard_cefr_review'").fetchone()
    if not exists:
        return {}
    return dict(conn.execute('SELECT card_id,due_at FROM flashcard_cefr_review WHERE student_id=?',
                             (student,)))


def words(conn, student, level, due=False, topic=None):
    progress = review_state(conn, student) if due else {}
    now = time.time()
    return [dict(card, word_image='', meaning_image='') for card in load_level(level)
            if (not topic or card['topic'] == topic) and (not due or progress.get(card['id'], 0) <= now)]


def rate(conn, student, card_id, rating):
    from tuhoc.lessons.flashcard_logic import RATINGS, review_schedule

    if rating not in RATINGS:
        return
    with conn:
        conn.execute('''CREATE TABLE IF NOT EXISTS flashcard_cefr_review (
            student_id INTEGER NOT NULL, card_id TEXT NOT NULL, due_at REAL NOT NULL,
            interval_days INTEGER NOT NULL, PRIMARY KEY(student_id, card_id))''')
        previous = conn.execute('SELECT interval_days FROM flashcard_cefr_review WHERE student_id=? AND card_id=?',
                                (student, card_id)).fetchone()
        days, due = review_schedule(previous[0] if previous else 0, rating, time.time())
        conn.execute('''INSERT INTO flashcard_cefr_review VALUES (?,?,?,?)
            ON CONFLICT(student_id, card_id) DO UPDATE SET due_at=excluded.due_at,
            interval_days=excluded.interval_days''', (student, card_id, due, days))
