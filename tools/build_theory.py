#!/usr/bin/env python3
"""Compile the curated course, verify complete coverage, and sync question links."""
from __future__ import annotations

import json
import re
from pathlib import Path

if __package__:
    from .lesson_content import CHAPTERS, LESSONS, SOURCES, CHECKS
    from .theory_content import _expand, theory_for
else:
    from lesson_content import CHAPTERS, LESSONS, SOURCES, CHECKS
    from theory_content import _expand, theory_for

ROOT = Path(__file__).resolve().parents[1]


def blocks_for(body: str) -> list[dict]:
    blocks = []
    body = re.sub(r'(?m)^(## [^\n]+)\n(?!\n)', r'\1\n\n', body)
    for part in body.split('\n\n'):
        part = part.strip()
        if not part:
            continue
        if part.startswith('## '):
            blocks.append(dict(kind='heading', text=part[3:]))
        elif part.startswith('!['):
            match = re.fullmatch(r'!\[(.+)\]\((/theory/[^)]+)\)', part)
            if not match:
                raise ValueError(f'Invalid figure: {part}')
            blocks.append(dict(kind='figure', alt=match[1], src=match[2], credit='Авторская учебная схема · Радиозачёт'))
        elif part.startswith('|'):
            rows = [[cell.strip() for cell in row.strip('|').split('|')] for row in part.splitlines()]
            if len({len(row) for row in rows}) != 1:
                raise ValueError(f'Uneven table: {part}')
            blocks.append(dict(kind='table', headers=rows[0], rows=rows[1:]))
        elif part.startswith('- '):
            blocks.append(dict(kind='list', items=[line[2:] for line in part.splitlines()]))
        elif part.startswith('> '):
            blocks.append(dict(kind='note', text=part[2:]))
        elif part.startswith('Формула: '):
            blocks.append(dict(kind='formula', text=part[9:]))
        else:
            blocks.append(dict(kind='paragraph', text=part))
    return blocks


def course_data() -> dict:
    lessons = []
    mapped: dict[int, str] = {}
    ids = set()
    for item in LESSONS:
        if item['id'] in ids:
            raise ValueError(f'Duplicate lesson: {item["id"]}')
        ids.add(item['id'])
        question_ids = _expand(item['questionSpec'])
        for number in question_ids:
            if number in mapped:
                raise ValueError(f'Question {number} assigned twice')
            mapped[number] = item['id']
        if any(source not in SOURCES for source in item['sourceIds']):
            raise ValueError(f'Unknown source: {item["id"]}')
        blocks = blocks_for(item['body'])
        words = len(item['body'].split())
        if words < 170 or sum(b['kind'] == 'heading' for b in blocks) < 3:
            raise ValueError(f'Underdeveloped lesson: {item["id"]}')
        lessons.append(dict(id=item['id'], title=item['title'], chapter=item['chapter'],
                            questionIds=question_ids, sourceIds=item['sourceIds'],
                            selfCheck=CHECKS[item['id']], summary=blocks[0]['text'], minutes=max(2, round(words / 140)), blocks=blocks))
    if set(mapped) != set(range(1, 427)):
        raise ValueError('Every one of the 426 questions must have exactly one lesson')
    lessons.sort(key=lambda lesson: CHAPTERS.index(lesson['chapter']))
    return dict(version=1, reviewedAt='2026-09-21', chapters=CHAPTERS,
                authorship='Авторские объяснения и схемы Радиозачёта. Источники — для проверки фактов и дальнейшего изучения; тексты книг не воспроизводятся.',
                sources=SOURCES, lessons=lessons)


def lesson_id_for(number: int) -> str:
    for item in LESSONS:
        if number in _expand(item['questionSpec']):
            return item['id']
    raise ValueError(f'No lesson for question {number}')


def main() -> None:
    course = course_data()
    for lesson in course['lessons']:
        for block in lesson['blocks']:
            if block['kind'] == 'figure' and not (ROOT / 'public' / block['src'].lstrip('/')).is_file():
                raise ValueError(f'Missing figure: {block["src"]}')
    (ROOT / 'app/data/theory.json').write_text(json.dumps(course, ensure_ascii=False, indent=2) + '\n')
    questions_path = ROOT / 'app/data/questions.json'
    questions = json.loads(questions_path.read_text())
    for q in questions:
        q['theoryTopicId'] = lesson_id_for(q['id'])
        q['theory'] = theory_for(q['id'])
        q.pop('visual', None)
        q['source'] = 'СРР · перечень экзаменационных вопросов, 2023'
    questions_path.write_text(json.dumps(questions, ensure_ascii=False, separators=(',', ':')))
    lines = ['# Карта учебных тем', '', 'Все 426 вопросов распределены по 66 темам без пропусков и повторных назначений.', '',
             '| Раздел | Тема | Вопросы |', '| --- | --- | --- |']
    lines.extend(f'| {l["chapter"]} | {l["title"]} | {", ".join(map(str, l["questionIds"]))} |' for l in course['lessons'])
    (ROOT / 'docs/theory-map.md').write_text('\n'.join(lines) + '\n')
    print(f'{len(course["lessons"])} lessons, {len(questions)} linked questions, {len(SOURCES)} sources')


if __name__ == '__main__':
    main()
