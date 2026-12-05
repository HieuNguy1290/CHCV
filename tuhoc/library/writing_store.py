"""Writing prompts and private drafts and submissions scoped by learner and subject."""

from dataclasses import dataclass
import json
from pathlib import Path
import re

from tuhoc.paths import PROJECT_ROOT


@dataclass(frozen=True)
class Prompt:
    id: str
    title: str
    content: str
    target: int
    minutes: int
    image: str = ''
    image_root: Path = PROJECT_ROOT / 'assets' / 'writing_practice'
    test: int | None = None

    @property
    def image_path(self):
        return self.image_root / self.image if self.image else None


PROMPTS = {
    'en': (
        Prompt('en-library-visits', 'Task 1 · Public library visits',
               'You should spend about 20 minutes on this task.\n\n'
               'The chart shows the annual number of visits to three public libraries in a town '
               'between 2019 and 2024.\n\n'
               'Summarise the information by selecting and reporting the main features, '
               'and make comparisons where relevant.\n\nWrite at least 150 words.',
               150, 20, 'library-visits.png'),
        Prompt('en-community-centre', 'Task 1 · A community centre renovation',
               'You should spend about 20 minutes on this task.\n\n'
               'In 2010, a community centre had a hall at the north end, two classrooms on the east '
               'and a garden to the west. In 2025, one classroom became a computer room. The hall '
               'was enlarged to the south, while the garden remained and a café opened beside it.\n\n'
               'Summarise the main changes and compare the centre before and after the renovation.\n\n'
               'Write at least 150 words.', 150, 20),
    ),
    'vi': (
        Prompt('vi-phuong-tien', 'Bài 1 · Phương tiện đến trường',
               'Biểu đồ cho biết số học sinh ở hai lớp đến trường bằng các phương tiện khác nhau.\n\n'
               'Em hãy viết một đoạn văn nêu những điểm nổi bật trong biểu đồ. '
               'So sánh phương tiện được chọn nhiều nhất ở mỗi lớp và dùng số liệu để minh họa.\n\n'
               'Viết khoảng 100 từ.', 100, 20, 'school-transport.png'),
        Prompt('vi-goc-doc', 'Bài 2 · Giới thiệu góc đọc sách',
               'Lớp em có một góc đọc sách dành cho các bạn. Em hãy viết một đoạn văn '
               'giới thiệu góc đó với một bạn mới chuyển đến.\n\n'
               'Hãy nói rõ góc đọc nằm ở đâu, có những gì và các bạn sử dụng nó như thế nào.\n\n'
               'Viết khoảng 100 từ.', 100, 20),
    ),
}


def cambridge_collections(data_dir):
    root = Path(data_dir) / 'content_library' / 'writing_practice'
    collections = []
    ids = {item.id for item in PROMPTS['en']}
    for path in sorted(root.glob('cambridge-*.json')):
        data = json.loads(path.read_text(encoding='utf-8-sig'))
        prompts = []
        for row in data['prompts']:
            test, task = row['test'], row['task']
            if type(test) is not int or test < 1 or type(task) is not int or task not in (1, 2):
                raise ValueError('Số Test hoặc Task của bộ đề Cambridge không hợp lệ.')
            prompt_id = f'{path.stem}-test-{test}-task-{task}'
            if prompt_id in ids:
                raise ValueError(f'Trùng đề Writing {prompt_id}.')
            ids.add(prompt_id)
            image = row.get('image', '')
            if image and (Path(image).name != image or not (root / image).is_file()):
                raise ValueError(f'Không tìm thấy ảnh đề {prompt_id}.')
            caption = f'Test {test} · Task {task} · {row["title"]}'
            prompts.append(Prompt(prompt_id, caption, row['content'], 150 if task == 1 else 250,
                                  20 if task == 1 else 40, image, root, test=test))
        collections.append((data['title'], prompts))
    return collections


def word_count(text):
    return len(re.findall(r"[^\W_]+(?:[’'\-][^\W_]+)*", text, flags=re.UNICODE))


class WritingStore:
    def __init__(self, connection, student, subject):
        self.connection = connection
        self.student = student
        self.subject = subject

    def _create_tables(self):
        self.connection.execute('''CREATE TABLE IF NOT EXISTS writing_drafts (
            student_id INTEGER NOT NULL, subject TEXT NOT NULL, prompt_id TEXT NOT NULL,
            body TEXT NOT NULL, seconds INTEGER NOT NULL,
            PRIMARY KEY(student_id, subject, prompt_id))''')
        self.connection.execute('''CREATE TABLE IF NOT EXISTS writing_submissions (
            id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL, subject TEXT NOT NULL,
            prompt_id TEXT NOT NULL, body TEXT NOT NULL, seconds INTEGER NOT NULL,
            submitted_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')))''')

    def _key(self, prompt_id):
        return self.student, self.subject, prompt_id

    def _has_table(self, name):
        return self.connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone()

    def draft(self, prompt_id):
        if not self._has_table('writing_drafts'):
            return None
        return self.connection.execute('''SELECT body, seconds FROM writing_drafts
            WHERE student_id=? AND subject=? AND prompt_id=?''', self._key(prompt_id)).fetchone()

    def submissions(self, prompt_id):
        if not self._has_table('writing_submissions'):
            return []
        return self.connection.execute('''SELECT body, seconds, submitted_at FROM writing_submissions
            WHERE student_id=? AND subject=? AND prompt_id=? ORDER BY id DESC''', self._key(prompt_id)).fetchall()

    def has_submission(self, prompt_id):
        if not self._has_table('writing_submissions'):
            return False
        return self.connection.execute('''SELECT 1 FROM writing_submissions
            WHERE student_id=? AND subject=? AND prompt_id=? LIMIT 1''', self._key(prompt_id)).fetchone() is not None

    def save_draft(self, prompt_id, text, seconds):
        with self.connection:
            self._create_tables()
            self.connection.execute('''INSERT INTO writing_drafts VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(student_id, subject, prompt_id) DO UPDATE
                SET body=excluded.body, seconds=excluded.seconds''', (*self._key(prompt_id), text, seconds))

    def complete(self, prompt_id, text, seconds):
        if not text.strip():
            raise ValueError('Hãy viết nội dung trước khi hoàn thành.')
        with self.connection:
            self._create_tables()
            self.connection.execute('''INSERT INTO writing_submissions(student_id, subject, prompt_id, body, seconds)
                VALUES (?, ?, ?, ?, ?)''', (*self._key(prompt_id), text, seconds))
            self.connection.execute('DELETE FROM writing_drafts WHERE student_id=? AND subject=? AND prompt_id=?',
                                    self._key(prompt_id))
