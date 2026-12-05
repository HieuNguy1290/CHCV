"""Verify the actual SDL preview transport using temporary exercise fixtures."""
from pathlib import Path
import random
import time
import wave
from PIL import Image

from canvas_p0_cases import cases
from tuhoc.studio.layout_registry import controls_for
from tuhoc.studio.studio_live_preview import LivePreview


def next_message(preview, revision, message, *, ready=None):
    deadline = time.monotonic() + 12
    while time.monotonic() < deadline:
        for kind, payload in preview.read():
            if payload[0] != revision:
                continue
            assert kind != 'error', payload[1]
            if kind == message and (ready is None or ready(payload)):
                return payload
        time.sleep(.02)
    raise AssertionError(f'Preview revision {revision} did not deliver {message}')


def next_frame(preview, revision):
    return next_message(preview, revision, 'frame')


def test_prompt_draft_updates_live_pixels(monkeypatch):
    monkeypatch.setenv('SDL_AUDIODRIVER', 'dummy')
    preview = LivePreview({'type': 'fill', 'prompt': 'Đề bài cũ'})
    try:
        layout = {'version': 4, 'desktop': {
            'question_text': {'x': 55, 'y': 90, 'width': 730, 'height': 84},
            'input_area': {'x': 66, 'y': 270, 'width': 828, 'height': 66}}}
        preview.send('layout', (1, layout, True, None))
        _, _, before, boxes, _, _ = next_frame(preview, 1)
        preview.send('layout', (2, layout, False, None, 'Đề bài mới\nDòng thứ hai'))
        _, _, after, moved, _, _ = next_frame(preview, 2)
        assert before != after
        assert boxes == moved
    finally:
        preview.close()


def test_question_media_can_move_for_every_lesson_type(tmp_path, monkeypatch):
    monkeypatch.setenv('SDL_AUDIODRIVER', 'dummy')
    for case in cases(tmp_path):
        question = {**case.question, 'image': 'red.png',
                    '_pygame_image': str(tmp_path / 'red.png'), 'audio': 'silence.wav',
                    '_resolved_audio': str(tmp_path / 'silence.wav')}
        elements = ('question_image', 'audio_player')
        assert set(elements) <= set(controls_for(case.kind).editable), case.kind
        preview = LivePreview(question)
        try:
            preview.send('layout', (1, {}, True, None))
            _, _, _, original, _, _ = next_frame(preview, 1)
            assert set(elements) <= original.keys(), (case.kind, original.keys())
            requested = {'question_image': (70, 52, 160, 100), 'audio_player': (265, 52, 320, 92)}
            layout = {'version': 4, 'desktop': {key: dict(zip(('x', 'y', 'width', 'height'), rect))
                                                for key, rect in requested.items()}}
            preview.send('layout', (2, layout, True, None))
            _, size, pixels, regions, _, _ = next_frame(preview, 2)
            for key, rect in requested.items():
                assert regions[key] == (rect, rect), (case.kind, key, regions[key])
            assert Image.frombytes('RGB', size, pixels).getpixel((85, 75)) == (255, 0, 0), case.kind
            layout['desktop']['audio_player']['y'] = 780
            preview.send('layout', (3, layout, True, None))
            _, _, _, regions, _, limit = next_frame(preview, 3)
            assert regions['audio_player'][0] == (265, 780, 320, 92) and limit > 232, case.kind
            preview.send('input', ('motion', (480, 320)))
            preview.send('input', ('wheel', -14))
            _, _, _, regions, scroll, _ = next_message(preview, 3, 'frame', ready=lambda frame: frame[4] > 0)
            assert scroll > 232, (case.kind, scroll)
            assert regions['audio_player'][1] == (265, 780-scroll, 320, 92), case.kind
        finally:
            preview.close()


def test_optional_audio_click_after_scroll(tmp_path, monkeypatch):
    monkeypatch.setenv('SDL_AUDIODRIVER', 'dummy')
    path = tmp_path / 'question.wav'
    with wave.open(str(path), 'wb') as wav:
        wav.setparams((1, 2, 8000, 0, 'NONE', 'not compressed'))
        wav.writeframes(bytes(8000 * 2 * 5))
    question = {'type': 'dropdown_fill_blank', 'prompt': 'Nghe rồi chọn.',
                'options': ['Có', 'Không'], 'audio': path.name, '_resolved_audio': str(path)}
    preview = LivePreview(question)
    try:
        preview.send('layout', (1, {'version': 4, 'desktop': {
            'audio_player': {'x': 90, 'y': 750, 'width': 260, 'height': 44}}}, True, None))
        next_frame(preview, 1)
        preview.send('input', ('wheel', -10))
        _, size, pixels, regions, _, _ = next_message(preview, 1, 'frame', ready=lambda frame: frame[4] > 0)
        x, y, width, height = regions['audio_player'][1]
        bounds = (x, y, x+width, y+height)
        before = Image.frombytes('RGB', size, pixels).crop(bounds).tobytes()

        def player_pixels(frame):
            return Image.frombytes('RGB', size, frame[2]).crop(bounds).tobytes()

        preview.send('input', ('click', (x+20, y+height//2)))
        next_message(preview, 1, 'frame', ready=lambda frame: player_pixels(frame) != before)
        preview.send('input', ('click', (x+20, y+height//2)))
        next_message(preview, 1, 'frame', ready=lambda frame: player_pixels(frame) == before)
    finally:
        preview.close()


def test_each_lesson_renderer_exposes_a_real_frame(tmp_path, monkeypatch):
    monkeypatch.setenv('SDL_AUDIODRIVER', 'dummy')
    displaced = []
    for case in cases(Path(tmp_path)):
        preview = LivePreview(case.question)
        try:
            preview.send('layout', (1, {}, True, None))
            _, size, pixels, regions, _, _ = next_frame(preview, 1)
            assert size == (960, 640), case.kind
            assert len(pixels) == 3 * size[0] * size[1], case.kind
            assert 'question_text' in regions and len(regions) > 1, (case.kind, regions)
            layout = {'version': 4, 'desktop': {'question_text': {
                'x': 30, 'y': 72, 'width': 550, 'height': 70, 'font_size': 19}}}
            preview.send('layout', (2, layout, True, None))
            _, _, adjusted, boxes, _, _ = next_frame(preview, 2)
            assert boxes['question_text'][0] == (30, 72, 550, 70), case.kind
            assert pixels != adjusted, case.kind
            layout['desktop']['question_text']['y'] = 190
            preview.send('layout', (3, layout, True, None))
            _, _, _, moved, _, _ = next_frame(preview, 3)
            assert moved['question_text'][0] == (30, 190, 550, 70), case.kind
            for key in boxes.keys() & moved.keys() - {'question_text', '_scrollbar'}:
                assert moved[key][0] == boxes[key][0], (case.kind, key, boxes[key], moved[key])
            revision = 3
            top_layout = {'question_text': {'x': 30, 'y': 40, 'width': 550, 'height': 70, 'font_size': 19}}
            if case.kind == 'image_multi_choice':
                # Editing an option activates the scrollable image-card page.
                top_layout['option_0'] = dict(zip(('x', 'y', 'width', 'height'), regions['option_0'][0]))
            revision += 1
            preview.send('layout', (revision, {'version': 4, 'desktop': top_layout}, True, None))
            _, size, pixels, moved, _, _ = next_frame(preview, revision)
            assert moved['question_text'][0] == (30, 40, 550, 70), case.kind
            header = Image.frombytes('RGB', size, pixels).crop((30, 40, 380, 66))
            assert header.getchannel('R').getextrema()[0] < 100, case.kind
            for element in ('question_image', 'audio_player'):
                if element not in regions:
                    continue
                revision += 1
                x, y, w, h = regions[element][0]
                draggable = {'version': 4, 'desktop': {element: {
                    'x': x, 'y': min(640, y+80), 'width': w, 'height': h}}}
                preview.send('layout', (revision, draggable, True, None))
                _, _, _, moved, _, _ = next_frame(preview, revision)
                for key in regions.keys() & moved.keys() - {element, '_scrollbar'}:
                    assert moved[key][0] == regions[key][0], (case.kind, element, key, regions[key], moved[key])
            for prefix in ('option_', 'slot_', 'word_'):
                siblings = sorted(key for key in regions
                                  if key.startswith(prefix) and key.removeprefix(prefix).isdigit())
                if len(siblings) < 2:
                    continue
                element, *others = siblings
                x, y, w, h = regions[element][0]
                authored = {'x': x, 'y': y+40, 'width': min(w+24, 960-x), 'height': h+18}
                revision += 1
                preview.send('layout', (revision, {'version': 4, 'desktop': {element: authored}}, True, None))
                _, _, _, moved, _, _ = next_frame(preview, revision)
                if element not in moved or moved[element][0] == regions[element][0]:
                    displaced.append((case.kind, element, 'ignored'))
                for key in others:
                    if key not in moved or moved[key][0] != regions[key][0]:
                        displaced.append((case.kind, element, key, regions[key], moved.get(key)))
        finally:
            preview.close()
    assert not displaced, '\n'.join(map(str, displaced))


def test_choice_geometry_and_practice_click_use_the_same_box(monkeypatch):
    monkeypatch.setenv('SDL_AUDIODRIVER', 'dummy')
    preview = LivePreview(dict(type='choice', prompt='Choose the odd one out:', options=['Dog', 'Kite', 'Cat', 'Bird']))
    try:
        preview.send('layout', (1, {}, True, None))
        _, _, _, regions, _, _ = next_frame(preview, 1)
        assert len([key for key in regions if key.startswith('option_')]) == 4
        layout = {'version': 4, 'desktop': {'option_1': {'x': 90, 'y': 780, 'width': 300, 'height': 40}}}
        preview.send('layout', (2, layout, True, None))
        next_frame(preview, 2)
        preview.send('input', ('wheel', -5))
        _, _, before, regions, scroll, _ = next_frame(preview, 2)
        document, screen = regions['option_1']
        assert document == (90, 780, 300, 40)
        assert scroll > 100
        assert screen[1] == document[1] - scroll
        x, y, w, h = screen
        preview.send('input', ('click', (x+w//2, y+h//2)))
        _, _, selected, _, _, _ = next_frame(preview, 2)
        assert before != selected
        preview.send('input', ('key', 'return'))
        _, answer = next_message(preview, 2, 'finished')
        visible_order = ['Dog', 'Kite', 'Cat', 'Bird']
        random.Random(9731).shuffle(visible_order)
        assert answer == visible_order[1]
    finally:
        preview.close()


def test_authored_prompt_can_scroll_back_into_view(tmp_path, monkeypatch):
    monkeypatch.setenv('SDL_AUDIODRIVER', 'dummy')
    for case in cases(tmp_path):
        if case.kind not in {'image_multi_choice', 'sentence_gaps', 'passage_gaps', 'conversation_gaps'}:
            continue
        with_prompt = {**case.question, 'prompt': 'DE BAI DI CHUYEN'}
        preview = LivePreview(with_prompt)
        try:
            layout = {'version': 4, 'desktop': {'question_text': {
                'x': 40, 'y': 780, 'width': 280, 'height': 45, 'font_size': 19}}}
            preview.send('layout', (1, layout, True, None))
            _, _, _, regions, _, limit = next_frame(preview, 1)
            assert regions['question_text'][0][:2] == (40, 780), case.kind
            assert limit > 140, case.kind
            preview.send('input', ('motion', (480, 320)))
            preview.send('input', ('wheel', -18))
            _, size, pixels, regions, scroll, _ = next_message(
                preview, 1, 'frame', ready=lambda frame: frame[4] > 0)
            x, y, w, h = regions['question_text'][1]
            assert scroll > 0 and y == 780 - scroll and 0 <= y < 560, case.kind
            block = Image.frombytes('RGB', size, pixels).crop((x, y, x+w, y+h))
            assert min(block.getchannel('R').getextrema()) < 100, (case.kind, (x, y, w, h), scroll, block.getextrema())
        finally:
            preview.close()


def test_page_thumb_can_be_dragged_outside_track(tmp_path, monkeypatch):
    monkeypatch.setenv('SDL_AUDIODRIVER', 'dummy')
    case = next(case for case in cases(tmp_path) if case.kind == 'image_write_answer')
    layout = {'version': 4, 'desktop': {'input_area': {'x': 60, 'y': 900, 'width': 600, 'height': 50}}}
    preview = LivePreview(case.question)
    try:
        preview.send('layout', (1, layout, True, None))
        _, _, _, regions, _, limit = next_frame(preview, 1)
        x, y, width, height = regions['_scrollbar'][1]
        preview.send('input', ('click', (x+width//2, y+6)))
        next_frame(preview, 1)
        preview.send('input', ('motion', (x-180, y+height+60)))
        _, _, _, _, scroll, _ = next_frame(preview, 1)
        assert scroll == limit
        preview.send('input', ('release', (x-180, y+height+60)))
        next_frame(preview, 1)
        preview.send('input', ('motion', (x-180, y)))
        assert next_frame(preview, 1)[4] == limit
    finally:
        preview.close()


def test_exam_groups_and_children_use_their_own_viewports(tmp_path, monkeypatch):
    monkeypatch.setenv('SDL_AUDIODRIVER', 'dummy')
    context = dict(_layout_context='exam', _preview_root=str(tmp_path))
    children = [dict(prompt='Chọn phương án', options=['a', 'b']),
                dict(prompt='Câu thứ hai', options=['c', 'd'])]
    group = dict(type='reading_group', prompt='Bài đọc', passage='Một con mèo.', questions=children)
    for question in ({**group, **context}, {**context, **children[1], 'type': 'choice',
                                           '_preview_group': group, '_preview_child_index': 1}):
        preview = LivePreview(question)
        try:
            preview.send('layout', (1, {}, True, None))
            _, size, _, regions, _, _ = next_frame(preview, 1)
            if question['type'] == 'reading_group':
                assert size == (694, 331)
                assert {'answer_passage', 'answer_panel'} <= regions.keys()
            else:
                assert 0 < size[0] < 694
                assert {'question_text', 'option_0', 'option_1'} <= regions.keys()
        finally:
            preview.close()



def test_dropdown_renders_the_editable_menu_only_after_it_opens(tmp_path, monkeypatch):
    monkeypatch.setenv('SDL_AUDIODRIVER', 'dummy')
    for case in cases(tmp_path):
        if case.kind not in ('dropdown_fill_blank', 'inline_dropdown_fill'):
            continue
        preview = LivePreview(case.question)
        try:
            preview.send('layout', (1, {}, True, None))
            _, _, closed, regions, _, _ = next_frame(preview, 1)
            assert 'answer_menu' not in regions
            key = 'slot_0' if case.kind == 'inline_dropdown_fill' else 'dropdown_area'
            _, (x,y,width,height) = regions[key]
            preview.send('input', ('click', (x+width//2,y+height//2)))
            _, _, opened, regions, _, _ = next_frame(preview, 1)
            assert 'answer_menu' in regions and closed != opened
        finally:
            preview.close()
