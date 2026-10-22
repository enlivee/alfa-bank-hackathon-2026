YES_VALUES = {"1", "y", "yes", "true", "да", "t", "истина", "+", "есть"}


def as_bool(value: object) -> bool:
    if value is None:
        return False
    return str(value).strip().lower() in YES_VALUES


def as_float(value: object) -> float | None:
    if value is None or str(value).strip() == "":
        return None
    text = str(value).replace(" ", "").replace(",", ".")
    try:
        return float(text)
    except ValueError:
        return None


def as_int(value: object) -> int | None:
    number = as_float(value)
    if number is None:
        return None
    return int(number)


def split_countries(value: object) -> list[str]:
    if not value:
        return []
    parts = [p.strip() for p in str(value).replace(";", ",").split(",")]
    return [p for p in parts if p]
