import json
import sqlite3

import pytest

from tuhoc.library.writing_store import PROMPTS, WritingStore, cambridge_collections, word_count


def test_writing_prompts_are_separate_and_images_are_optional():
    subjects = [set(item.id for item in prompts) for prompts in PROMPTS.values()]
    assert subjects[0].isdisjoint(subjects[1])
    for prompts in PROMPTS.values():
        assert any(prompt.image_path is None for prompt in prompts)
        assert all(prompt.image_path.is_file() for prompt in prompts if prompt.image_path)
    assert word_count("Em thích đọc sách. I don't mind a two-hour trip!") == 10


def test_writing_reopens_draft_and_archives_each_submission(tmp_path):
    path = tmp_path / 'profile.sqlite3'
    connection = sqlite3.connect(path)
    WritingStore(connection, 1, 'vi').save_draft('prompt', 'Bản nháp\nTiếng Việt', 52)
    connection.close()

    connection = sqlite3.connect(path)
    try:
        vi = WritingStore(connection, 1, 'vi')
        assert vi.draft('prompt') == ('Bản nháp\nTiếng Việt', 52)
        assert WritingStore(connection, 2, 'vi').draft('prompt') is None
        assert WritingStore(connection, 1, 'en').draft('prompt') is None
        with pytest.raises(ValueError):
            vi.complete('prompt', '   ', 60)
        assert vi.draft('prompt') is not None
        vi.complete('prompt', 'Bài thứ nhất', 93)
        vi.complete('prompt', 'Bài thứ hai', 45)
        assert vi.draft('prompt') is None
        assert vi.has_submission('prompt')
        assert not WritingStore(connection, 2, 'vi').has_submission('prompt')
        assert [row[:2] for row in vi.submissions('prompt')] == [('Bài thứ hai', 45), ('Bài thứ nhất', 93)]
        assert WritingStore(connection, 1, 'en').submissions('prompt') == []
    finally:
        connection.close()


def test_cambridge_writing_loads_task_targets_and_local_media(tmp_path):
    root = tmp_path / 'content_library' / 'writing_practice'
    root.mkdir(parents=True)
    (root / 'chart.png').write_bytes(b'fixture')
    manifest = root / 'cambridge-21.json'
    one = {'test': 1, 'task': 1, 'title': 'Chart', 'content': 'Describe the chart.', 'image': 'chart.png'}
    two = {'test': 1, 'task': 2, 'title': 'Essay', 'content': 'Discuss both views.'}
    manifest.write_text(json.dumps({'title': 'Cambridge 21', 'prompts': [one, two]}), encoding='utf-8')
    [(label, [first, second])] = cambridge_collections(tmp_path)
    assert label == 'Cambridge 21'
    assert (first.id, first.target, first.minutes, first.image_path) == (
        'cambridge-21-test-1-task-1', 150, 20, root / 'chart.png')
    assert (second.id, second.target, second.minutes, second.image_path) == (
        'cambridge-21-test-1-task-2', 250, 40, None)
    assert first.test == second.test == 1
