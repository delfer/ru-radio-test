#!/usr/bin/env python3
"""Extract the official Russian amateur-radio question pool into app data."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pdfplumber

if __package__:
    from .theory_content import theory_for
else:
    from theory_content import theory_for


TOPICS = [
    (1, 43, "Международные правила и терминология"),
    (44, 97, "Нормативные акты РФ"),
    (98, 128, "Работа в эфире"),
    (129, 147, "Виды радиосвязи"),
    (148, 385, "Теория радиосистем"),
    (386, 407, "Измерения и параметры"),
    (408, 414, "Безопасность"),
    (415, 426, "Электромагнитная совместимость"),
]

HEADINGS = [
    "Международные правила, нормы и терминология, относящиеся к любительской службе",
    "Нормативные правовые акты Российской Федерации, касающиеся использования радиочастотного спектра РЭС любительской службы",
    "Правила и процедуры установления радиосвязи, ведения и окончания радиообмена",
    "Виды радиосвязи (телефония, телеграфия, цифровые виды связи и передача изображений)",
    "Теория радиосистем (передатчики, приемники, антенны и распространение радиоволн)",
    "Параметры и характеристики радиосистем, единицы измерений, приборы для проведения измерений",
    "Безопасность при эксплуатации РЭС любительской службы (излучение радиоволн, электро и пожарная безопасность, оказание первой медицинской помощи)",
    "Электромагнитная совместимость, предотвращение и устранение радиопомех",
]

def clean(value: str) -> str:
    value = value.replace("\u00ad", "").replace("", "-")
    value = re.sub(r"\s+", " ", value)
    return value.strip()


def topic_for(number: int) -> str:
    return next(name for start, end, name in TOPICS if start <= number <= end)


def categories_for(number: int) -> list[int]:
    categories = [1]
    if (1 <= number <= 38) or (47 <= number <= 98) or (100 <= number <= 374) or (387 <= number <= 426):
        categories.append(2)
    if (1 <= number <= 34) or (47 <= number <= 98) or (100 <= number <= 135) or (150 <= number <= 226) or (387 <= number <= 391) or (409 <= number <= 422):
        categories.append(3)
    if (1 <= number <= 17) or (47 <= number <= 98) or (100 <= number <= 135) or (150 <= number <= 226) or (387 <= number <= 391) or (409 <= number <= 422):
        categories.append(4)
    return categories


def visual_for(question: str) -> str | None:
    text = question.lower()
    if any(word in text for word in ("длина волны", "частот", "гармоник", "полоса пропускания")):
        return "spectrum"
    if any(word in text for word in ("диполь", "антенн", "противовес", "фидер")):
        return "antenna"
    if any(word in text for word in ("резистор", "конденсатор", "катушка", "напряжен", "ток в цепи", "сопротивлен")):
        return "circuit"
    if any(word in text for word in ("ионосфер", "распростран", "радиоволн", "отраж")):
        return "propagation"
    return None


def extract(source: Path) -> list[dict[str, object]]:
    with pdfplumber.open(source) as pdf:
        question_text = "\n".join((page.extract_text() or "") for page in pdf.pages[1:104])
        answer_text = "\n".join((page.extract_text() or "") for page in pdf.pages[104:])

    question_text = re.sub(r"(?m)^\s*\d+\s*$", "", question_text)
    for heading in HEADINGS:
        pattern = r"\s*".join(re.escape(part) for part in heading.split())
        question_text = re.sub(pattern, "", question_text, flags=re.MULTILINE)

    answers = {int(number): letter for number, letter in re.findall(r"\[(\d+)\]\s*([a-d])", answer_text)}
    if len(answers) != 426:
        raise RuntimeError(f"Expected 426 answers, got {len(answers)}")

    markers = list(re.finditer(r"Вопрос №\s*(\d+)", question_text))
    result: list[dict[str, object]] = []
    for index, marker in enumerate(markers):
        number = int(marker.group(1))
        block_end = markers[index + 1].start() if index + 1 < len(markers) else len(question_text)
        block = question_text[marker.end():block_end]
        parts = re.split(r"(?m)^\s*([a-d])\)\s*", block)
        if len(parts) != 9:
            raise RuntimeError(f"Question {number}: expected four options, split into {len(parts)} parts")
        question = clean(parts[0])
        option_map = {parts[i]: clean(parts[i + 1]) for i in range(1, len(parts), 2)}
        correct_letter = answers[number]
        topic = topic_for(number)
        result.append({
            "id": number,
            "question": question,
            "options": [option_map[letter] for letter in "abcd"],
            "correct": "abcd".index(correct_letter),
            "categories": categories_for(number),
            "topic": topic,
            "theory": theory_for(number),
            "visual": visual_for(question),
            "source": "Экзаменационный справочник радиолюбителя, А. Н. Заморока, 2-е изд., 2020",
        })

    if [item["id"] for item in result] != list(range(1, 427)):
        raise RuntimeError(f"Question sequence is incomplete: got {len(result)} entries")
    return result


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit("usage: extract_questions.py INPUT.pdf OUTPUT.json")
    source, output = map(Path, sys.argv[1:])
    data = extract(source)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    counts = {category: sum(category in item["categories"] for item in data) for category in (1, 2, 3, 4)}
    print(f"Extracted {len(data)} questions; category pools: {counts}")


if __name__ == "__main__":
    main()
