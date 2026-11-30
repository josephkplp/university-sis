"""The catalogue of settings a university can change, with defaults and checks.

The *system* only defines which knobs exist; every university decides the
values. Reading a setting that was never changed returns its default.
"""

from decimal import Decimal, InvalidOperation

from .exceptions import DomainError
from .models import Setting


def _number(minimum=None, maximum=None):
    """Return a validator accepting a number within ``[minimum, maximum]``."""

    def check(value):
        try:
            number = Decimal(str(value))
        except InvalidOperation as exc:
            raise DomainError("Must be a number.", "bad_setting") from exc
        if minimum is not None and number < minimum:
            raise DomainError(f"Must be at least {minimum}.", "bad_setting")
        if maximum is not None and number > maximum:
            raise DomainError(f"Must be at most {maximum}.", "bad_setting")
        return float(number)

    return check


def _number_format(value):
    """Validate a student-number template using ``{year}``, ``{programme}`` and ``{seq}``."""
    if not isinstance(value, str) or "{seq" not in value:
        raise DomainError("The format must contain {seq}, e.g. {year}/{programme}/{seq:04d}.", "bad_setting")
    try:
        value.format(year="2026", programme="BSC", seq=1)
    except (KeyError, IndexError, ValueError) as exc:
        raise DomainError("Unknown placeholder. Use {year}, {programme} and {seq}.", "bad_setting") from exc
    return value


def _string_list(value):
    """Validate a non-empty list of short unique labels."""
    if not isinstance(value, list) or not value or not all(isinstance(v, str) and v.strip() for v in value):
        raise DomainError("Provide a non-empty list of names.", "bad_setting")
    cleaned = [v.strip().lower() for v in value]
    if len(set(cleaned)) != len(cleaned):
        raise DomainError("Names must be unique.", "bad_setting")
    return cleaned


def _boolean(value):
    """Validate a true/false value."""
    if not isinstance(value, bool):
        raise DomainError("Must be true or false.", "bad_setting")
    return value


# key -> (default, validator, human description)
DEFINITIONS = {
    "marks.coursework_max": (40, _number(1, 100), "Maximum coursework mark"),
    "marks.exam_max": (60, _number(1, 100), "Maximum exam mark"),
    "fees.clearance_percent": (100, _number(0, 100), "Percent of the invoice that must be paid to be cleared"),
    "registration.require_fee_clearance": (True, _boolean, "Block course registration until fees are cleared"),
    "registration.kinds": (
        ["normal", "retake", "supplementary", "missed"],
        _string_list,
        "Kinds of course registration a student can choose",
    ),
    "students.number_format": ("{year}/{programme}/{seq:04d}", _number_format, "Student number template"),
}


def get_setting(key):
    """Return the university's value for ``key`` or its default."""
    default = DEFINITIONS[key][0]
    row = Setting.objects.filter(key=key).first()
    return row.value if row else default


def get_number(key):
    """Return a numeric setting as a ``Decimal``."""
    return Decimal(str(get_setting(key)))


def set_setting(key, value):
    """Validate and store a university's value for ``key``."""
    if key not in DEFINITIONS:
        raise DomainError(f"Unknown setting '{key}'.", "unknown_setting")
    cleaned = DEFINITIONS[key][1](value)
    Setting.objects.update_or_create(key=key, defaults={"value": cleaned})
    return cleaned


def all_settings():
    """Return every setting as ``{key: {"value", "default", "description"}}``."""
    return {
        key: {"value": get_setting(key), "default": default, "description": description}
        for key, (default, _validator, description) in DEFINITIONS.items()
    }
