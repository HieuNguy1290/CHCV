import copy
import json
import sqlite3

import pygame

from tuhoc.exams.exam_bank import ExamBank
from tuhoc.exams.exam_history_bridge import exam_records
from tuhoc.exams.exam_pygame import ExamUI, VIRTUAL
from tuhoc.exams.fixed_exam_page import EXAMPLE
from tuhoc.exams.fixed_exam_store import FixedExamStore


def test_fixed_exams_are_snapshots_in_a_separate_collection(tmp_path):
    store = FixedExamStore(tmp_path)
    store.save_draft('unfinished JSON')
    assert store.published() == []
    first = store.publish(EXAMPLE)
    edited = copy.deepcopy(first)
    edited['sections'][0]['questions'].reverse()
    second = store.publish(edited)
    assert first['id'] != second['id']
    assert store.assemble(first)['questions'][0]['type'] == 'choice'
    assert store.assemble(second)['questions'][0]['type'] == 'fill'
    assert store.read_draft() == 'unfinished JSON'
    assert not ExamBank(tmp_path).questions_path.exists()


def test_fixed_exam_scroll_input_grade_and_preview(tmp_path, monkeypatch):
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    pygame.display.init()
    pygame.font.init()
    pygame.display.set_mode(VIRTUAL)
    store = FixedExamStore(tmp_path)
    exam = store.assemble(store.publish(EXAMPLE))
    ui = ExamUI(tmp_path, 1, fixed_exam=exam, preview=True)
    ui.font, ui.bold, ui.big, ui.small = (ui._font(22), ui._font(24, True),
                                        ui._font(36, True), ui._font(18))
    screen = pygame.Surface(VIRTUAL)

    def draw():
        ui.buttons.clear()
        ui._draw_exam(screen)

    try:
        ui._start()
        draw()
        ui._jump(1, focus_child=True)
        draw()
        assert ui.document.offset > 0
        targets = [rect for rect, _ in ui.buttons if ui.group_answer_area.contains(rect)]
        ui._click(targets[1].center)
        assert ui.answers == {'2': 'False'}
        ui._jump(2)
        draw()
        assert ui._input_question()['id'] == '3'
        ui.answers['3'] = 'library'
        answer_offset = ui.document.offset
        ui.document.go_to_passage(ui)
        assert ui.document.passage_offset == 0
        assert ui.index == 2 and ui.document.offset == answer_offset
        assert ui._input_question()['id'] == '3'
        ui._jump(0)
        assert ui.answers['2'] == 'False'
        ui._submit()
        assert ui.result['correct'] == 2
        assert not ui.bank.results_path.exists()

        ui.preview = False
        ui._start()
        ui.answers = {'2': 'False', '3': 'library'}
        ui._submit()
        saved = json.loads(ui.bank.results_path.read_text(encoding='utf-8'))
        assert saved[0]['fixed_exam_id'] == exam['fixed_exam_id']
        assert saved[0]['graded_answers'] == {'1': False, '2': True, '3': True}
        with sqlite3.connect(tmp_path / 'student.db') as conn:
            assert exam_records(conn, 1)[0][2].startswith('Bộ đề')
    finally:
        pygame.quit()


def test_fixed_reading_passages_scroll_independently_across_sections(tmp_path, monkeypatch):
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    pygame.display.init()
    pygame.font.init()
    pygame.display.set_mode(VIRTUAL)
    source = copy.deepcopy(EXAMPLE)
    first = source['sections'][0]
    first['passage'] = '\n'.join([first['passage']] * 24)
    source['sections'].extend([
        {'title': 'Vocabulary', 'passage': None, 'questions': copy.deepcopy(first['questions'][:1])},
        {'title': 'Passage 2', 'passage': '\n'.join(['The park opens every day.'] * 24),
         'questions': [
             {'type': 'matching', 'matching_mode': 'Chữ ↔ Chữ',
              'prompt': 'Match each place with its description.',
              'pairs': [['Park', 'Outdoors'], ['Library', 'Books']]},
         ]},
    ])
    ui = ExamUI(tmp_path, 1, fixed_exam=FixedExamStore(tmp_path).assemble(source), preview=True)
    ui.font, ui.bold, ui.big, ui.small = (ui._font(22), ui._font(24, True),
                                        ui._font(36, True), ui._font(18))
    screen = pygame.Surface(VIRTUAL)

    def draw():
        ui.buttons.clear()
        ui._draw_exam(screen)

    try:
        ui._start()
        draw()
        document = ui.document
        assert document.is_reading(ui)
        assert document.passage_limit > 90 and document.limit > 90
        document.scroll_passage(ui, 90)
        assert (document.passage_offset, document.offset, ui.index) == (90, 0, 0)
        document.scroll(ui, 80)
        assert (document.passage_offset, document.offset) == (90, 80)
        assert all(not hit.colliderect(ui.group_passage_area) for hit, _ in ui.buttons)

        previous_width = ui.group_answer_area.width
        ui.reading_split = 0.65
        draw()
        assert ui.group_answer_area.width < previous_width
        assert document.cache[0][1].get_width() == ui.group_answer_area.width - 16
        assert (document.passage_offset, document.offset) == (90, 80)

        ui._jump(3)
        draw()
        assert not document.is_reading(ui)
        assert not ui.group_passage_area and not ui.group_answer_area
        assert document.cache[3][1].get_width() == ui.read_area.width - 16

        ui._jump(4)
        draw()
        assert document.is_reading(ui) and document.passage_offset == 0
        # Both matching columns remain inside the answer card at a narrow split.
        card, actions, _ = document.frame(ui, 4, ui.group_answer_area, include_passage=False)
        assert len(actions) == 5
        assert all(card.get_rect().contains(hit) for hit, _ in actions)
        document.scroll_passage(ui, 40)
        assert document.passage_offset == 40
        ui._jump(1)
        draw()
        assert document.passage_offset == 90 and ui.index == 1
        old_answer_actions = [action for hit, action in ui.buttons
                              if ui.group_answer_area.contains(hit)]
        assert old_answer_actions
        ui._jump(4)
        old_answer_actions[0]()
        document.scroll(ui, 0)
        assert ui.index == 4 and ui.answers == {}
        ui._jump(1)
        draw()
        assert document.passage_offset == 90 and ui.index == 1
        ui._jump(4)
        draw()
        assert document.passage_offset == 40 and ui.index == 4
    finally:
        pygame.quit()
