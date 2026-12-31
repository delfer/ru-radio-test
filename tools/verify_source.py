"""Download the SRR pool if missing, retain the PDF and check all questions and images."""
import io
import json
import re
from pathlib import Path
from urllib.request import urlopen

import fitz
from PIL import Image
from extract_questions import extract

ROOT = Path(__file__).resolve().parents[1]
URL = 'https://r9c.srr.ru/wp-content/uploads/2026/02/exam-voprosy2023.pdf'
PDF = ROOT / 'docs/exam-voprosy2023.pdf'


def main():
    if not PDF.exists():
        with urlopen(URL, timeout=60) as response:
            data = response.read()
        if not data.startswith(b'%PDF-'):
            raise ValueError('Expected PDF from SRR')
        PDF.write_bytes(data)
    source = extract(PDF)
    current = json.loads((ROOT / 'app/data/questions.json').read_text())
    if len(current) != len(source):
        raise ValueError(f'Expected {len(source)} questions, got {len(current)}')
    errors = []
    for expected, actual in zip(source, current):
        for field in ('id', 'question', 'options', 'correct', 'image', 'imageAlt'):
            if expected[field] != actual.get(field):
                errors.append(f"#{expected['id']} {field}")
    # Read placement independently of the hand-written IMAGE_GROUPS mapping.
    illustrated = []
    with fitz.open(PDF) as doc:
        cover = ' '.join(doc[0].get_text().split())
        ranges = re.findall(r'Номера вопросов: ([0-9, -]+)\.', cover)
        if len(ranges) != 4:
            raise ValueError('Missing category ranges on the cover')
        for category, spec in enumerate(reversed(ranges), 1):
            pool = set()
            for span in spec.split(','):
                start, end = map(int, span.split('-'))
                pool.update(range(start, end + 1))
            if pool != {q['id'] for q in current if category in q['categories']}:
                errors.append(f'category {category}')

        number = None
        for page in doc:
            events = [(block[1], int(match[1]), None) for block in page.get_text('blocks')
                      if (match := re.search(r'Вопрос №\s*(\d+)', block[4]))]
            events.extend((img['bbox'][1], 0, img['xref']) for img in page.get_image_info(xrefs=True))
            for _, heading, xref in sorted(events):
                if heading:
                    number = heading
                    continue
                illustrated.append(number)
                path = current[number - 1]['image'] if number else None
                if not path:
                    errors.append(f'Unexpected image on page {page.number + 1}')
                    continue
                data = doc.extract_image(xref)['image']
                with Image.open(io.BytesIO(data)) as original, Image.open(ROOT / 'public' / path.lstrip('/')) as app:
                    if original.size != app.size or original.convert('RGBA').tobytes() != app.convert('RGBA').tobytes():
                        errors.append(f'#{number} {path}')
    if illustrated != [q['id'] for q in current if q['image']]:
        errors.append('Illustrated question list')
    if errors:
        raise SystemExit('Differences: ' + ', '.join(errors))
    print(f'Matched {len(source)} questions, 4 categories and {len(illustrated)} image placements')


if __name__ == '__main__':
    main()
