#!/usr/bin/env python3
"""Extract the official Russian amateur-radio question pool into app data."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pdfplumber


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

TOPIC_THEORY = {
    "Международные правила и терминология": (
        "Любительская служба предназначена для самообучения, взаимной связи и технических исследований, "
        "которые проводятся без извлечения материальной выгоды. Международные определения и правила ITU "
        "помогают всем операторам одинаково понимать назначение станций, служб и видов передач."
    ),
    "Нормативные акты РФ": (
        "Работа любительской станции в России определяется разрешёнными полосами, категорией оператора, "
        "позывным и установленными параметрами излучения. В экзаменационных задачах важно отличать право "
        "использовать полосу от обязанности соблюдать ограничения по мощности и виду работы."
    ),
    "Работа в эфире": (
        "Правильный радиообмен начинается с прослушивания частоты. Вызов делают кратко, позывные передают "
        "разборчиво, а связь завершают идентификацией станции. Q-коды и фонетический алфавит сокращают обмен, "
        "но не заменяют обязательный позывной."
    ),
    "Виды радиосвязи": (
        "Вид радиосвязи определяется способом модуляции несущей и характером передаваемой информации. "
        "AM меняет амплитуду, FM — частоту, SSB передаёт одну боковую полосу, а CW формирует телеграфные посылки."
    ),
    "Теория радиосистем": (
        "Передатчик формирует и усиливает радиосигнал, линия питания подводит его к антенне, а антенна "
        "преобразует ток высокой частоты в электромагнитную волну. Приёмник выполняет обратную цепочку: "
        "выделяет, усиливает и демодулирует полезный сигнал."
    ),
    "Измерения и параметры": (
        "Измерительный прибор подключают так, чтобы он как можно меньше влиял на цепь: амперметр — последовательно, "
        "вольтметр — параллельно. Мощность, частоту, сопротивление и КСВ оценивают подходящими приборами и в их единицах."
    ),
    "Безопасность": (
        "Безопасность важнее сохранности аппаратуры: сначала устраняют источник опасности и снимают напряжение, "
        "затем помогают пострадавшему и вызывают экстренные службы. Антенны размещают вдали от ЛЭП, а станцию заземляют."
    ),
    "Электромагнитная совместимость": (
        "Помехи устраняют у источника: проверяют экранирование и заземление, применяют фильтры и ферриты, "
        "исключают перевозбуждение усилителя. Нельзя компенсировать техническую неисправность только снижением громкости приёмника."
    ),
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


def explanation_for(question: str, answer: str, topic: str) -> str:
    text = question.lower()
    if "длина волны" in text:
        principle = "Используйте приближённую связь λ (м) = 300 / f (МГц): чем выше частота, тем короче волна."
    elif "гармоник" in text:
        principle = "Частота гармоники равна частоте основного сигнала, умноженной на номер гармоники."
    elif any(word in text for word in ("закон ома", "напряжен", "ток в цепи", "сопротивлен")):
        principle = "Связь величин задаёт закон Ома: U = I·R; электрическая мощность P = U·I."
    elif "конденсатор" in text:
        principle = "Ёмкостное сопротивление Xc = 1/(2πfC), поэтому оно уменьшается при росте частоты или ёмкости."
    elif any(word in text for word in ("катушка", "индуктив")):
        principle = "Индуктивное сопротивление XL = 2πfL и увеличивается с частотой и индуктивностью."
    elif any(word in text for word in ("ксв", "стояч")):
        principle = "КСВ показывает согласование линии и нагрузки: идеальное значение равно 1, рост означает больше отражённой мощности."
    elif any(word in text for word in ("децибел", "дб")):
        principle = "Децибел выражает логарифмическое отношение: для мощности используют 10·log₁₀(P₂/P₁)."
    elif any(word in text for word in ("ssb", "однополос", "am ", "амплитудн", "fm ", "частотн", "модуляц")):
        principle = "Сравнивайте, какой параметр несущей изменяется и сколько спектра занимает сигнал; SSB экономит полосу и мощность несущей."
    elif any(word in text for word in ("позывн", "cq", "q-код", "радиообмен")):
        principle = "Позывной однозначно идентифицирует станцию; сокращения помогают вести обмен, но не отменяют идентификацию."
    elif any(word in text for word in ("первая помощь", "поражен", "электричес", "заземлен")):
        principle = "Сначала безопасно прекратите действие опасного фактора, не касаясь пострадавшего под напряжением, затем оцените состояние и вызывайте помощь."
    elif any(word in text for word in ("помех", "фильтр", "феррит", "экранир")):
        principle = "Ищите путь проникновения помехи и подавляйте её у источника фильтрацией, экранированием, заземлением или ферритами."
    elif any(word in text for word in ("диполь", "антенн", "фидер")):
        principle = "Размер и питание антенны связаны с длиной волны; согласование уменьшает отражение энергии обратно в фидер."
    elif any(word in text for word in ("ионосфер", "распростран", "радиоволн")):
        principle = "Характер распространения зависит от частоты, времени суток и состояния ионосферы: КВ могут возвращаться к Земле, УКВ обычно распространяются в пределах радиовидимости."
    else:
        principle = TOPIC_THEORY[topic]
    return f"{principle} Для этого вопроса запомните формулировку: «{answer}»."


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
        correct_answer = option_map[correct_letter]
        topic = topic_for(number)
        result.append({
            "id": number,
            "question": question,
            "options": [option_map[letter] for letter in "abcd"],
            "correct": "abcd".index(correct_letter),
            "categories": categories_for(number),
            "topic": topic,
            "theory": explanation_for(question, correct_answer, topic),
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
