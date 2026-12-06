"""Continuous question viewport backed by the regular ExamUI renderers."""

from collections import OrderedDict

import pygame


class ExamDocument:
    def __init__(self):
        self.offset = 0
        self.limit = 0
        self.focus = None
        self.tops = []
        self.heights = []
        self.anchors = []
        self.cache = OrderedDict()
        self._answer_indices = range(0)
        self._answer_width = None
        self._pending_jump = None
        self.passage_offset = 0
        self.passage_limit = 0
        self._passage_offsets = {}
        self._passage_key = None
        self._passage_rows = []
        self._passage_height = 0

    def frame(self, exam, index, area, *, include_passage):
        question = exam.exam['questions'][index]
        qid = question['id']
        signature = (repr(exam.answers.get(qid)), repr(exam.order_inputs.get(qid)),
                     exam.match_pending, exam.gap_focus if self.focus == index else -1,
                     exam._audio_error, area.width, include_passage)
        cached = self.cache.get(index)
        if cached and cached[0] == signature:
            self.cache.move_to_end(index)
            return cached[1:]
        surface, actions, anchor = exam._render_document_question(
            question, index, area=area, include_passage=include_passage)
        self.cache[index] = signature, surface, actions, anchor
        self.cache.move_to_end(index)
        if len(self.cache) > 8:
            self.cache.popitem(last=False)
        return surface, actions, anchor

    def scroll(self, exam, offset):
        if exam.index not in self._answer_indices:
            return
        self.offset = max(0, min(self.limit, int(offset)))
        index = self._answer_indices[self._position_at_offset()]
        if exam.index != index:
            self.focus = None
            exam.index = index
            exam._sync_nav_page(index)

    def _position_at_offset(self):
        return next((i for i, top in enumerate(self.tops)
                     if top + self.heights[i] + 12 > self.offset), len(self.tops) - 1)

    def jump(self, exam, index):
        index = max(0, min(len(exam.exam['questions']) - 1, index))
        if index in self._answer_indices:
            self._pending_jump = None
            self._move_to_question(index)
        else:
            self._pending_jump = index
        self.select(exam, index)

    def _move_to_question(self, index):
        position = self._answer_indices.index(index)
        self.offset = min(self.limit, self.tops[position] + self.anchors[position])

    def passage_index(self, exam):
        questions = exam.exam['questions']
        for index in range(exam.index, -1, -1):
            question = questions[index]
            if 'fixed_passage' in question or 'fixed_section' in question:
                return index if question.get('fixed_passage', '').strip() else None
        return None

    def is_reading(self, exam):
        return self.passage_index(exam) is not None

    def go_to_passage(self, exam):
        self.scroll_passage(exam, 0, absolute=True)

    def scroll_passage(self, exam, value, *, absolute=False):
        index = self.passage_index(exam)
        if index is None:
            return
        area = exam.group_passage_area
        if area:
            self._prepare_passage(exam, index, area)
        offset = int(value) if absolute else self._passage_offsets.get(index, 0) + int(value)
        self.passage_offset = max(0, min(self.passage_limit, offset)) if area else max(0, offset)
        self._passage_offsets[index] = self.passage_offset

    def select(self, exam, index):
        if self.focus != index:
            exam.gap_focus = 0
        self.focus = exam.index = index
        exam._sync_nav_page(index)

    def _question_range(self, exam, reading_index):
        questions = exam.exam['questions']
        starts = [index for index, question in enumerate(questions)
                  if 'fixed_passage' in question or 'fixed_section' in question]
        sections = zip(starts, starts[1:] + [len(questions)])
        if reading_index is not None:
            end = next(end for start, end in sections if start == reading_index)
            return range(reading_index, end)
        # Keep adjacent sections without a passage in one full-width document.
        start_index, end_index = 0, len(questions)
        for start, end in sections:
            if not questions[start].get('fixed_passage', '').strip():
                continue
            if start > exam.index:
                end_index = start
                break
            start_index = end
        return range(start_index, end_index)

    def _prepare_answers(self, exam, area, indices, *, include_passage):
        same_questions = self._answer_indices == indices
        layout_changed = not same_questions or self._answer_width != area.width
        position = None
        if layout_changed:
            if same_questions and self.tops:
                position = self._position_at_offset()
                within_question = self.offset - self.tops[position]
            self._answer_indices = indices
            self._answer_width = area.width
            self.tops.clear()
            self.heights.clear()
            self.anchors.clear()
            height = 0
            for index in indices:
                block, _, anchor = self.frame(exam, index, area, include_passage=include_passage)
                self.tops.append(height)
                self.heights.append(block.get_height())
                self.anchors.append(anchor)
                height += block.get_height() + 12
        height = self.tops[-1] + self.heights[-1] + 12 if self.tops else 0
        self.limit = max(0, height - area.height)
        if self._pending_jump is not None:
            self._move_to_question(self._pending_jump)
            self._pending_jump = None
        elif position is not None:
            self.offset = min(self.limit, self.tops[position] + min(within_question, self.heights[position]))
        elif layout_changed:
            self.offset = 0
            if exam.index != indices.start:
                self._move_to_question(exam.index)
        else:
            self.offset = min(self.offset, self.limit)

    def _prepare_passage(self, exam, index, area):
        key = index, area.width
        if self._passage_key != key:
            from tuhoc.exams.exam_pygame import wrap

            self._passage_key = key
            question = exam.exam['questions'][index]
            text_width = max(1, area.width - 32)
            rows = []
            y = 12
            title = question.get('fixed_section', '')
            if title:
                for line in wrap(exam.bold, title, text_width):
                    rows.append((line, exam.bold, y, False))
                    y += exam.bold.get_linesize() + 5
                y += 5
            for paragraph in question['fixed_passage'].splitlines():
                lines = wrap(exam.font, paragraph, text_width)
                for number, line in enumerate(lines):
                    rows.append((line, exam.font, y, number < len(lines) - 1))
                    y += exam.font.get_linesize() + 7
                y += 5
            self._passage_rows = rows
            self._passage_height = y + 12
        self.passage_limit = max(0, self._passage_height - area.height)
        self.passage_offset = min(self._passage_offsets.get(index, 0), self.passage_limit)
        self._passage_offsets[index] = self.passage_offset

    def _draw_passage(self, exam, surface, index, area):
        self._prepare_passage(exam, index, area)
        old_clip = surface.get_clip()
        surface.set_clip(area.clip(old_clip))
        try:
            pygame.draw.rect(surface, (255, 255, 255), area, border_radius=7)
            for line, font, top, justify in self._passage_rows:
                y = area.y + top - self.passage_offset
                if line and y + font.get_height() > area.y and y < area.bottom:
                    if justify:
                        exam._draw_passage_line(surface, line, area.x + 16, y, area.width - 32)
                    else:
                        exam._text(surface, line, area.x + 16, y, font)
        finally:
            surface.set_clip(old_clip)
        track = pygame.Rect(area.right - 5, area.y, 5, area.height)
        exam.draw_scrollbar(surface, 'fixed_passage', track, area.height,
                            self.passage_offset, self.passage_limit)

    def draw(self, exam, surface):
        reading_index = self.passage_index(exam)
        indices = self._question_range(exam, reading_index)
        reading = reading_index is not None
        area = exam.group_answer_area if reading else exam.read_area
        if reading:
            self._draw_passage(exam, surface, reading_index, exam.group_passage_area)
        else:
            self.passage_offset = self.passage_limit = 0
        self._prepare_answers(exam, area, indices, include_passage=not reading)
        old_clip = surface.get_clip()
        clip = area.clip(old_clip)
        surface.set_clip(clip)
        try:
            for index, top, height in zip(indices, self.tops, self.heights):
                y = area.y + top - self.offset
                if y + height <= area.y or y >= area.bottom:
                    continue
                block, actions, _ = self.frame(exam, index, area, include_passage=not reading)
                rect = pygame.Rect(area.x + 8, y, block.get_width(), height)
                surface.blit(block, rect)
                if index == exam.index:
                    pygame.draw.rect(surface, (51, 110, 211), rect, 2, border_radius=7)
                for hit, action in actions:
                    visible = hit.move(rect.x, y).clip(clip)
                    if visible:
                        exam.buttons.append((visible, lambda i=index, fn=action: self._act(exam, i, fn)))
        finally:
            surface.set_clip(old_clip)
        track = pygame.Rect(area.right - 5, area.y, 5, area.height)
        exam.draw_scrollbar(surface, 'body', track, area.height, self.offset, self.limit)

    def _act(self, exam, index, action):
        if self._pending_jump is not None:
            return
        self.select(exam, index)
        action()
