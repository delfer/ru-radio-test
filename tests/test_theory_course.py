"""Guard the complete course and question-to-lesson links against omissions."""
import json
import re
import unittest
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

from tools.build_theory import course_data, lesson_id_for

ROOT = Path(__file__).resolve().parents[1]
COURSE = json.loads((ROOT / 'app/data/theory.json').read_text())
QUESTIONS = json.loads((ROOT / 'app/data/questions.json').read_text())


class TheoryCourseTests(unittest.TestCase):
    def test_every_question_has_exactly_one_complete_lesson(self):
        counts = Counter(qid for lesson in COURSE['lessons'] for qid in lesson['questionIds'])
        self.assertEqual(counts, Counter(range(1, 427)))
        for question in QUESTIONS:
            self.assertEqual(question['theoryTopicId'], lesson_id_for(question['id']))
        self.assertEqual(COURSE, course_data(), 'Generated course is stale')

    def test_teaching_content_and_sources_are_resolvable(self):
        for lesson in COURSE['lessons']:
            with self.subTest(lesson=lesson['id']):
                self.assertGreaterEqual(sum(b['kind'] == 'heading' for b in lesson['blocks']), 3)
                self.assertGreaterEqual(len(' '.join(b.get('text', '') for b in lesson['blocks']).split()), 110)
                self.assertTrue(lesson['sourceIds'])
                for source in lesson['sourceIds']:
                    self.assertIn(source, COURSE['sources'])
                    self.assertTrue(COURSE['sources'][source]['url'].startswith('https://'))
                for block in lesson['blocks']:
                    if block['kind'] == 'heading':
                        self.assertNotIn('\n', block['text'])
                    if block['kind'] == 'figure':
                        asset = ROOT / 'public' / block['src'].lstrip('/')
                        self.assertTrue(asset.is_file())
                        self.assertTrue(block['alt'])
                        svg = ET.parse(asset).getroot()
                        self.assertIsNotNone(svg.find('{http://www.w3.org/2000/svg}title'))
                    if block['kind'] == 'table':
                        self.assertTrue(all(len(row) == len(block['headers']) for row in block['rows']))

    def test_known_exam_simplifications_are_explicit(self):
        for question_id, phrase in [(148, 'Карсон'), (269, 'КПД'), (360, 'упрощение'),
                                    (374, 'физической'), (413, 'меньшие токи')]:
            question = QUESTIONS[question_id - 1]
            lesson = next(l for l in COURSE['lessons'] if l['id'] == question['theoryTopicId'])
            combined = question['theory'] + json.dumps(lesson['blocks'], ensure_ascii=False)
            self.assertIn(phrase, combined)

    def test_offline_cache_includes_every_teaching_figure(self):
        worker = (ROOT / 'public/sw.js').read_text()
        figures = {b['src'] for l in COURSE['lessons'] for b in l['blocks'] if b['kind'] == 'figure'}
        self.assertEqual(len(figures), 17)
        for figure in figures:
            self.assertIn(f"'{figure}'", worker)
        self.assertFalse(any('visual' in q for q in QUESTIONS))


if __name__ == '__main__':
    unittest.main()
