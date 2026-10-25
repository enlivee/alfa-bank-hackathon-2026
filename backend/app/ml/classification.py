"""Rule-based baseline classification for news and bank materials."""

from __future__ import annotations

import re
from typing import Any


EVENT_TYPES: tuple[str, ...] = (
    "ставка",
    "регуляторика",
    "санкции",
    "сырьё",
    "налоги",
    "логистика",
    "макроэкономика",
)

INDUSTRY_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("Металлургия", ("металлург", "металлопродук", "сталь", "чугун", "ферросплав", "арматур")),
    ("Сельское хозяйство", ("сельхоз", "сельскохозяйств", "аграр", "агропром", "зерн", "урож", "пшениц")),
    ("Нефтегаз", ("нефт", "газодобыч", "нефтегаз", "углеводород")),
    ("Машиностроение", ("машиностро", "станкостро", "машин", "оборудован")),
    ("Строительство", ("строительств", "недвижимост", "стройк", "застройщик")),
    ("Финансы", ("банков", "кредитован", "финансов", "облигац", "ключев ставк")),
    ("ИТ", ("информационн технолог", "разработк программ", "цифровизац", "ит-компан", "программного обеспеч")),
)

TOPIC_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("ключевая ставка", ("ключев ставк", "процентн ставк", "дкп", "денежно кредит")),
    ("кредиты", ("кредит", "заем", "заём", "долгов", "финансирован")),
    ("облигации", ("облигац", "бондам", "бонды", "доходност")),
    ("санкции", ("санкц", "ограничен", "запрет", "эмбарго")),
    ("валютный контроль", ("валютн контрол", "валютн огранич", "расчет", "расчёт")),
    ("субсидии", ("субсиди", "льготн кредит", "господдерж", "гос поддерж")),
    ("экспорт", ("экспорт", "экспортёр", "экспортер", "квот")),
    ("импорт", ("импорт", "импортёр", "импортер")),
    ("пошлины", ("пошлин", "тамож")),
    ("налоги", ("налог", "ндпи", "демпфер", "налогов льгот")),
    ("налоговые льготы", ("налогов льгот", "налоговые льгот")),
    ("сырьевые цены", ("сырь", "нефт", "газ", "золот", "уголь", "удобрени", "металлопродук")),
    ("урожай", ("урож",)),
    ("зерно", ("зерн",)),
    ("пшеница", ("пшениц",)),
    ("удобрения", ("удобрени",)),
    ("арматура", ("арматур",)),
    ("сельское хозяйство", ("сельхоз", "аграр", "агропром")),
    ("логистика", ("логист", "поставк", "цепочк постав", "порт", "ржд", "фрахт")),
    ("фрахт", ("фрахт",)),
    ("порты", ("порт",)),
    ("поставки", ("поставк", "цепочк постав")),
    ("регулирование", ("регулятор", "законопроект", "закон", "правил", "квот", "тариф")),
    ("инфляция", ("инфляц", "потребительск цен")),
    ("валютный рынок", ("курс рубл", "девальвац", "обменн курс")),
    ("рынок труда", ("рынок труд", "заработн плат", "занятост", "кадр", "безработиц")),
    ("ВВП и экономический рост", ("ввп", "макроэконом", "экономическ рост")),
    ("спрос и потребление", ("потреблен", "спрос", "розничн продаж")),
)

EVENT_TYPE_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("санкции", ("санкц", "эмбарго", "внешн ограничен", "валютн контрол")),
    ("налоги", ("налог", "ндпи", "демпфер", "налогов льгот")),
    ("регуляторика", ("регулятор", "субсиди", "льготн кредит", "господдерж", "квот", "закон", "пошлин", "тариф", "правил", "экспортн документ")),
    ("ставка", ("ключев ставк", "процентн ставк", "денежно кредит", "дкп", "кредитован", "облигац")),
    ("логистика", ("логист", "порт", "ржд", "фрахт", "цепочк постав", "поставк")),
    ("сырьё", ("сырь", "нефт", "газ", "золот", "уголь", "удобрени", "металлопродук", "урож", "зерн", "пшениц")),
    ("макроэкономика", ("инфляц", "ввп", "макроэконом", "экономическ рост", "рынок труд", "потреблен")),
)

EVENT_TYPE_ALIASES = {
    "rate": "ставка",
    "interest rate": "ставка",
    "sanctions": "санкции",
    "commodities": "сырьё",
    "raw materials": "сырьё",
    "сырье": "сырьё",
    "tax": "налоги",
    "taxes": "налоги",
    "logistics": "логистика",
    "regulation": "регуляторика",
    "regulatory": "регуляторика",
    "macroeconomics": "макроэкономика",
}

INDUSTRY_ALIASES = {
    "нефтегазовая отрасль": "Нефтегаз",
    "нефтегазовая промышленность": "Нефтегаз",
    "информационные технологии": "ИТ",
    "айти": "ИТ",
    "финансы и банки": "Финансы",
    "банки": "Финансы",
    "апк": "Сельское хозяйство",
    "агропромышленный комплекс": "Сельское хозяйство",
}


def _normalise(value: Any) -> str:
    return " ".join(re.findall(r"[\w\u0400-\u04FF]+", str(value or "").lower()))


def _matches(text: str, terms: tuple[str, ...]) -> bool:
    text_tokens = text.split()
    for term in terms:
        term_tokens = _normalise(term).split()
        if not term_tokens:
            continue
        for start in range(len(text_tokens) - len(term_tokens) + 1):
            if all(
                text_tokens[start + offset].startswith(term_token)
                for offset, term_token in enumerate(term_tokens)
            ):
                return True
    return False


def _unique_strings(values: Any) -> list[str]:
    if not isinstance(values, (list, tuple, set)):
        return []
    result: list[str] = []
    seen: set[str] = set()
    for value in values:
        if not isinstance(value, str):
            continue
        label = value.strip()
        key = _normalise(label)
        if label and key not in seen:
            seen.add(key)
            result.append(label)
    return result


def _canonical_industries(values: Any) -> list[str]:
    labels = _unique_strings(values)
    canonical = [
        INDUSTRY_ALIASES.get(_normalise(label), label)
        for label in labels
    ]
    return _unique_strings(canonical)


def classify_material(material: dict[str, Any]) -> dict[str, Any]:
    """Enrich a material while keeping event_type within the agreed closed taxonomy.

    Source-provided industries/topics are preserved. Missing labels are inferred by
    rules. Unknown legacy event labels are not returned as event_type; the content
    rules determine the canonical macro-category instead.
    """
    enriched = dict(material)
    content = _normalise(
        " ".join(
            str(material.get(field) or "")
            for field in ("title", "text", "body")
        )
    )
    existing_industries = _canonical_industries(material.get("industries"))
    existing_topics = _unique_strings(material.get("topics"))
    inferred_industries = [
        label for label, terms in INDUSTRY_RULES if _matches(content, terms)
    ]
    inferred_topics = [
        label for label, terms in TOPIC_RULES if _matches(content, terms)
    ]
    enriched["industries"] = _unique_strings(existing_industries + inferred_industries)
    enriched["topics"] = _unique_strings(existing_topics + inferred_topics)

    source_event_type = material.get("event_type")
    normalized_source_type = _normalise(source_event_type)
    canonical_source_type = None
    if isinstance(source_event_type, str) and source_event_type.strip():
        source_label = source_event_type.strip().lower()
        if source_label in EVENT_TYPES:
            canonical_source_type = source_label
        else:
            canonical_source_type = EVENT_TYPE_ALIASES.get(normalized_source_type)
    inferred_event_type = next(
        (label for label, terms in EVENT_TYPE_RULES if _matches(content, terms)),
        None,
    )
    enriched["event_type"] = canonical_source_type or inferred_event_type
    return enriched


def classify_materials(materials: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Classify a batch without changing the original material records."""
    return [classify_material(material) for material in materials]
