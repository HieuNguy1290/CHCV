import sqlite3

from tuhoc.lessons import flashcard_cefr
from tuhoc.lessons.flashcard_logic import face_content


def test_cefr_resources_and_example_only_on_revealed_side():
    ids = set()
    for level in flashcard_cefr.LEVELS:
        cards = flashcard_cefr.load_level(level)
        assert len(cards) >= 950
        for card in cards:
            assert card['id'] not in ids
            ids.add(card['id'])
            assert card['topic'] in flashcard_cefr.TOPICS
            assert all(card[key].strip() for key in ('word', 'part', 'meaning'))
            assert not card['translation'] or card['example']
            for direction in ('forward', 'reverse'):
                front, _ = face_content(dict(card, direction=direction), 'front')
                back, _ = face_content(dict(card, direction=direction), 'back')
                if card['example']:
                    assert card['example'] not in front
                assert back.splitlines()[1:] == [line for line in (card['example'], card['translation']) if line]


def test_cefr_review_is_per_profile_and_leaves_personal_vocabulary_untouched(tmp_path, monkeypatch):
    path = tmp_path / 'profile.sqlite'
    with sqlite3.connect(path) as conn:
        conn.execute('CREATE TABLE vocabulary (word TEXT, meaning TEXT)')
        conn.execute("INSERT INTO vocabulary VALUES ('book', 'nghĩa của người học')")
        monkeypatch.setattr(flashcard_cefr.time, 'time', lambda: 1000)
        words = flashcard_cefr.words(conn, 1, 'A1', due=True, topic='school')
        total = len(words)
        assert total >= 5
        assert not conn.execute("SELECT 1 FROM sqlite_master WHERE name='flashcard_cefr_review'").fetchone()
        flashcard_cefr.rate(conn, 1, words[0]['id'], 'good')
    conn.close()

    with sqlite3.connect(path) as conn:
        assert len(flashcard_cefr.words(conn, 1, 'A1', due=True, topic='school')) == total - 1
        assert len(flashcard_cefr.words(conn, 2, 'A1', due=True, topic='school')) == total
        assert conn.execute('SELECT * FROM vocabulary').fetchall() == [('book', 'nghĩa của người học')]
    conn.close()
