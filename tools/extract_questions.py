#!/usr/bin/env python3
"""Extract the official Russian amateur-radio question pool into app data."""

from __future__ import annotations

import json
import io
import re
import sys
from pathlib import Path

if __package__:
    from .theory_content import theory_for
else:
    from theory_content import theory_for


TOPICS = [
    (1, 46, "Международные правила и терминология"),
    (47, 99, "Нормативные акты РФ"),
    (100, 129, "Работа в эфире"),
    (130, 149, "Виды радиосвязи"),
    (150, 386, "Теория радиосистем"),
    (387, 408, "Измерения и параметры"),
    (409, 419, "Безопасность"),
    (420, 426, "Электромагнитная совместимость"),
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

IMAGE_GROUPS = [
    ("cept-prefix-hint.png", 7, 0, (22, 23), "Подсказка с префиксами стран для временной работы по лицензии CEPT"),
    ("harec-belgium-license-hint.png", 11, 0, (32,), "Подсказка о соответствии сертификатов HAREC национальным лицензиям Бельгии"),
    ("signal-waveforms.png", 32, 0, (136, 263), "Три варианта формы электрического сигнала"),
    ("signal-spectra.png", 33, 0, (137, 138, 139, 140), "Четыре варианта спектров радиосигнала"),
    ("fm-spectrum.png", 35, 0, (141,), "Четыре варианта спектра частотно- или фазово-модулированного сигнала"),
    ("phase-spectrum.png", 35, 1, (142,), "Четыре варианта спектра многопозиционного фазово-модулированного сигнала"),
    ("fm-transmitter-blocks.png", 42, 0, (173, 174, 175, 176), "Функциональная схема FM-передатчика с пронумерованными блоками"),
    ("superheterodyne-blocks.png", 43, 1, (177, 178, 179, 180), "Функциональная схема супергетеродинного приёмника с пронумерованными блоками"),
    ("series-batteries.png", 58, 0, (249,), "Схема последовательного включения двух аккумуляторов для питания трансивера"),
    ("filter-topologies.png", 74, 0, (322, 323), "Четыре варианта схем электрических фильтров"),
    ("rectifier-circuits.png", 76, 0, (326, 327, 328), "Четыре варианта схем выпрямителей"),
    ("smoothing-circuits.png", 77, 1, (329,), "Четыре варианта схем сглаживания источника питания"),
    ("detector-circuits.png", 78, 0, (331, 332), "Два варианта схем детекторов модулированного сигнала"),
    ("receiver-conversions.png", 80, 0, (341, 342), "Два варианта структурной схемы супергетеродинного приёмника"),
    ("receiver-demodulation.png", 82, 0, (343, 344), "Два варианта структурной схемы приёмника для разных видов модуляции"),
    ("cw-ssb-transmitters.png", 85, 0, (353, 354), "Два варианта структурной схемы радиопередатчика"),
    ("fm-pll-transmitters.png", 87, 0, (355,), "Два варианта структурной схемы FM-передатчика с ФАПЧ"),
    ("two-tone-test-setup.png", 99, 0, (406,), "Два варианта схемы проверки линейности передатчика двухтональным сигналом"),
    ("two-tone-oscillograms.png", 100, 0, (407,), "Четыре варианта осциллограммы двухтонального испытательного сигнала"),
]

QUESTION_IMAGES = {
    question_number: (f"/questions/{filename}", alt)
    for filename, _page, _index, question_numbers, alt in IMAGE_GROUPS
    for question_number in question_numbers
}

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


def export_question_images(source: Path, output_dir: Path) -> None:
    import pdfplumber
    from PIL import Image

    output_dir.mkdir(parents=True, exist_ok=True)
    with pdfplumber.open(source) as pdf:
        for filename, page_number, image_index, _question_numbers, _alt in IMAGE_GROUPS:
            embedded = pdf.pages[page_number - 1].images[image_index]
            stream = embedded["stream"]
            width, height = embedded["srcsize"]
            filters = str(stream.attrs.get("Filter", ""))
            data = stream.get_data()
            if "DCTDecode" in filters:
                image = Image.open(io.BytesIO(data)).convert("RGB")
            else:
                image = Image.frombytes("RGB", (width, height), data)
            image.save(output_dir / filename, format="PNG", optimize=True)


def extract(source: Path) -> list[dict[str, object]]:
    import pdfplumber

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
            "image": QUESTION_IMAGES.get(number, (None, None))[0],
            "imageAlt": QUESTION_IMAGES.get(number, (None, None))[1],
            "source": "Экзаменационный справочник радиолюбителя, А. Н. Заморока, 2-е изд., 2020",
        })

    if [item["id"] for item in result] != list(range(1, 427)):
        raise RuntimeError(f"Question sequence is incomplete: got {len(result)} entries")
    return result


def main() -> None:
    if len(sys.argv) not in (3, 4):
        raise SystemExit("usage: extract_questions.py INPUT.pdf OUTPUT.json [IMAGE_DIR]")
    source, output = map(Path, sys.argv[1:3])
    data = extract(source)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    if len(sys.argv) == 4:
        image_dir = Path(sys.argv[3])
        export_question_images(source, image_dir)
        print(f"Exported {len(IMAGE_GROUPS)} question images to {image_dir}")
    counts = {category: sum(category in item["categories"] for item in data) for category in (1, 2, 3, 4)}
    print(f"Extracted {len(data)} questions; category pools: {counts}")


if __name__ == "__main__":
    main()
