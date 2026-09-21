import json
import math
import re
import unittest
from pathlib import Path

from tools.extract_questions import QUESTION_IMAGES, categories_for, topic_for
from tools.theory_content import theory_for

ROOT = Path(__file__).resolve().parents[1]
QUESTIONS = json.loads((ROOT / 'app/data/questions.json').read_text())


class QuestionDataTests(unittest.TestCase):
    def test_complete_pool_and_assets(self):
        self.assertEqual([q['id'] for q in QUESTIONS], list(range(1, 427)))
        for q in QUESTIONS:
            with self.subTest(question=q['id']):
                self.assertEqual(len(q['options']), 4)
                self.assertEqual(len(set(q['options'])), 4)
                self.assertTrue(all(option.strip() for option in q['options']))
                self.assertIn(q['correct'], range(4))
                self.assertTrue(q['question'].strip())
                self.assertEqual(q['theory'], theory_for(q['id']))
                self.assertEqual(q['topic'], topic_for(q['id']))
                self.assertEqual(q['categories'], categories_for(q['id']))
                self.assertEqual(q['image'], QUESTION_IMAGES.get(q['id'], (None, None))[0])
                if q['image']:
                    self.assertTrue((ROOT / 'public' / q['image'].lstrip('/')).is_file())
                    self.assertTrue(q['imageAlt'])

    def test_topic_boundaries_from_official_pdf(self):
        # First question after each section heading in exam-voprosy2023.pdf.
        sections = [(1, 46), (47, 99), (100, 129), (130, 149),
                    (150, 386), (387, 408), (409, 419), (420, 426)]
        for start, end in sections:
            self.assertEqual(topic_for(start), topic_for(end))
            if start > 1:
                self.assertNotEqual(topic_for(start - 1), topic_for(start))

    def test_category_pool_sizes(self):
        self.assertEqual({c: sum(c in q['categories'] for q in QUESTIONS) for c in (1, 2, 3, 4)},
                         {1: 426, 2: 405, 3: 218, 4: 201})

    def test_callsigns_and_theory_follow_the_phonetic_table(self):
        # Handbook, printed p.100: V/Ж/Жук, W/В/Василий; this is not transliteration.
        alphabet = {'Роман': 'R', 'Жук': 'V', 'Василий': 'W', 'Знак': 'X',
                    'Дмитрий': 'D', 'Анна': 'A', 'Галина': 'G', 'Зинаида': 'Z',
                    'Ульяна': 'U', 'Щука': 'Q', 'Иван': 'I', 'Иван-Краткий': 'J', 'Три': '3'}
        for number in (61, 62, 63):
            q = QUESTIONS[number - 1]
            spoken = re.search(r'"([^"]+)"', q['question']).group(1)
            words = spoken.replace('Иван-Краткий', 'ИванКраткий').replace(' ', '').split('-')
            decoded = ''.join(alphabet[word.replace('ИванКраткий', 'Иван-Краткий')] for word in words)
            self.assertEqual(q['options'][q['correct']], decoded)
            for word, letter in re.findall(r'([А-Яа-яЁё-]+)=([A-Z])', q['theory']):
                self.assertEqual(letter, alphabet[word])

    def test_numerical_answers_against_calculations(self):
        calculations = {
            247: 13.5 / 0.5, 248: 13.8 - 0.1 * 30,
            306: 3 + 2, 307: 1 / (1 / 8 + 1 / 8),
            308: 3 + 2, 309: 1 / (1 / 12 + 1 / 12),
            310: 3 + 2, 311: 1 / (3 / 9),
            330: round(20 * math.log10(50 / 10)),
            395: 22060 + 8000, 399: 5 * 10 ** (20 / 10),
            426: 3 * 14,
        }
        for number, calculated in calculations.items():
            q = QUESTIONS[number - 1]
            answer = float(re.search(r'[\d.,]+', q['options'][q['correct']]).group().replace(',', '.'))
            with self.subTest(question=number):
                self.assertAlmostEqual(answer, calculated)


if __name__ == '__main__':
    unittest.main()
