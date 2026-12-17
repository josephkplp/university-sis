"""The catalogue of settings a university can change, with defaults and checks.

The *system* only defines which knobs exist; every university decides the
values. Reading a setting that was never changed returns its default.
"""

from decimal import Decimal, InvalidOperation

from .exceptions import DomainError
from .models import Setting
from .modules import MODULES, clean_modules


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
        value.format(year="2026", programme="BSC", seq=1, intake="JAN", univ="UNI")
    except (KeyError, IndexError, ValueError) as exc:
        raise DomainError("Unknown placeholder. Use {year}, {intake}, {programme}, {univ} and {seq}.", "bad_setting") from exc
    return value


def _text_list(value):
    """Validate a possibly empty list of short texts."""
    if not isinstance(value, list) or not all(isinstance(v, str) and v.strip() for v in value):
        raise DomainError("Provide a list of lines.", "bad_setting")
    return [v.strip() for v in value]


def _text(value):
    """Validate free text."""
    if not isinstance(value, str):
        raise DomainError("Provide text.", "bad_setting")
    return value


DOCUMENT_FIELDS = ("name", "student_number", "programme", "cgpa", "classification", "credits", "issued_on", "university", "signatory", "code")
DEFAULT_TEXTS = {
    "certificate": "This is to certify that\n\n{name}\n\n({student_number})\n\nhas satisfied the requirements of {university} and is awarded the {programme}, with a CGPA of {cgpa}{classification}.\n\nGiven on {issued_on}.",
    "transcript": "Official academic transcript of {name} ({student_number}), {programme}, {university}. Cumulative GPA {cgpa} over {credits} credits{classification}. Issued on {issued_on}.",
    "letter": "This letter confirms that {name} ({student_number}) has completed the requirements for the {programme} at {university}. The certificate will follow. Issued on {issued_on}.",
    "results": "Statement of approved results of {name} ({student_number}), {programme}, {university}, up to {issued_on}. Cumulative GPA {cgpa} over {credits} credits.",
}


def _document_text(value):
    """Validate a document template: text that uses only the known ``{fields}``."""
    import re

    text = _text(value)
    unknown = sorted(set(re.findall(r"\{(\w*)\}", text)) - set(DOCUMENT_FIELDS))
    if unknown or re.search(r"\{[^}\w]|\{\w*$", text):
        raise DomainError("Unknown field " + ", ".join("{" + u + "}" for u in unknown or ["?"]) + ". Use: " + " ".join("{" + f + "}" for f in DOCUMENT_FIELDS) + ".", "bad_setting")
    return text


OFFER_LETTER = (
    "{date}\n\n{name}\n\nRE: Admission to {programme} at {university}\n\nDear {first_name},\n\n"
    "We are pleased to offer you admission to {programme}, a programme of {duration} starting on {start_date}. "
    "Your registration number is {student_number}.\n\n{conditions}\n\n{payment_options}\n\n"
    "Yours sincerely,\n{signatory}"
)


def _string_list(value):
    """Validate a non-empty list of short unique labels."""
    if not isinstance(value, list) or not value or not all(isinstance(v, str) and v.strip() for v in value):
        raise DomainError("Provide a non-empty list of names.", "bad_setting")
    cleaned = [v.strip().lower() for v in value]
    if len(set(cleaned)) != len(cleaned):
        raise DomainError("Names must be unique.", "bad_setting")
    return cleaned


def _plans(value):
    """Validate payment plan lines: ``code | label | deposit % | parts | gap days``."""
    lines = _text_list(value)
    seen = set()
    for line in lines:
        bits = [b.strip() for b in line.split("|")]
        if len(bits) != 5 or not bits[0].isidentifier() or bits[0] == "full" or bits[0] in seen:
            raise DomainError(f"Plan line not understood: {line!r}. Use: code | label | deposit % | parts | days between.", "bad_setting")
        try:
            dep, parts, gap = int(bits[2]), int(bits[3]), int(bits[4])
        except ValueError:
            raise DomainError(f"Numbers expected in: {line!r}.", "bad_setting") from None
        if not (1 <= dep <= 100 and 1 <= parts <= 24 and 1 <= gap <= 365):
            raise DomainError(f"Numbers out of range in: {line!r}.", "bad_setting")
        seen.add(bits[0])
    return lines


def _boolean(value):
    """Validate a true/false value."""
    if not isinstance(value, bool):
        raise DomainError("Must be true or false.", "bad_setting")
    return value


def _choice(*options):
    """Return a validator accepting exactly one of ``options``."""

    def check(value):
        if value not in options:
            raise DomainError(f"Choose one of: {', '.join(options)}.", "bad_setting")
        return value

    return check


def _text(value):
    """Validate a short free-text value (empty allowed)."""
    if not isinstance(value, str) or len(value) > 1000:
        raise DomainError("Provide text of at most 1000 characters.", "bad_setting")
    return value.strip()


def _term_system(value):
    """Validate the teaching-term system and refuse a switch that would orphan existing terms.

    A university on *trimesters* has terms numbered 1-3. It cannot go back to
    *semesters* (1-2) while a third term still exists.
    """
    _choice("semester", "trimester")(value)
    if value == "semester":
        from academics.models import Semester  # lazy: tenant app

        if Semester.objects.filter(number__gt=2).exists():
            raise DomainError(
                "A term numbered 3 already exists, so the university cannot switch back to semesters.",
                "bad_setting",
            )
    return value


def _delivery_options(value):
    """Validate the list of ways a document can be delivered."""
    cleaned = _string_list(value)
    unknown = sorted(set(cleaned) - {"download", "collect", "courier"})
    if unknown:
        raise DomainError("Delivery options can be download, collect or courier.", "bad_setting")
    return cleaned


#: Settings the registrar may change (they hold ``grading.manage``); all others need ``settings.manage``.
GRADING_KEYS = frozenset(
    {"marks.coursework_max", "marks.exam_max", "grading.retake_policy", "graduation.required_credits",
     "graduation.min_cgpa", "documents.certificate_text", "documents.transcript_text", "documents.letter_text",
     "documents.results_text", "documents.signatory_name", "documents.signatory_title", "documents.footer",
     "documents.auto_issue"}
)

# key -> (default, validator, human description)
DEFINITIONS = {
    "marks.coursework_max": (40, _number(1, 100), "Maximum coursework mark"),
    "marks.exam_max": (60, _number(1, 100), "Maximum exam mark"),
    "fees.clearance_percent": (100, _number(0, 100), "Percent of the invoice that must be paid to be cleared"),
    "registration.require_fee_clearance": (True, _boolean, "Block course registration until fees are cleared"),
    "modules.enabled": (
        list(MODULES),
        clean_modules,
        "The parts of the system this university uses (see Modules)",
    ),
    "registration.mode": (
        "self",
        _choice("self", "request", "assigned"),
        "How students get their courses: self (they register), request (a coordinator accepts or rejects), assigned (a coordinator assigns the term's courses and the student accepts)",
    ),
    "registration.allow_register": (True, _boolean, "Let students register for courses themselves"),
    "registration.allow_drop": (True, _boolean, "Let students drop courses themselves while registration is open"),
    "registration.kinds": (
        ["normal", "retake", "supplementary", "missed"],
        _string_list,
        "Kinds of course registration a student can choose",
    ),
    "academics.term_system": (
        "semester",
        _term_system,
        "Teaching year is split into semesters (2) or trimesters (3)",
    ),
    "grading.retake_policy": (
        "latest",
        _choice("latest", "best", "all"),
        "Which attempt of a repeated course counts towards the CGPA (latest, best or all)",
    ),
    "graduation.required_credits": (0, _number(0, 1000), "Credits a student must earn to receive a certificate (0 = not checked)"),
    "graduation.min_cgpa": (0, _number(0, 10), "Minimum CGPA to receive a certificate (0 = not checked)"),
    "fees.payment_plans": (
        ["instalments | 10% deposit, then 3 monthly parts | 10 | 3 | 30"], _plans,
        "Ways to pay a term's fees besides all at once, one per line: code | label | deposit percent | number of parts | days between parts. Leave empty to allow only full payment",
    ),
    "fees.deposit_days": (7, _number(1, 60), "Days after choosing a plan within which the deposit is due"),
    "fees.prn_valid_days": (7, _number(1, 90), "Days a PRN stays valid after the student generates it"),
    "fees.payment_instructions": (
        "Generate a PRN for the amount you want to pay, then pay exactly that amount at a partner bank or mobile-money agent and quote the PRN.",
        _text,
        "Text shown to students under their PRN",
    ),
    "documents.delivery_options": (
        ["download", "collect", "courier"],
        _delivery_options,
        "Ways a graduate can receive a document (download, collect, courier)",
    ),
    "documents.results_statement": (
        True,
        _boolean,
        "Let continuing students generate a verifiable statement of their results themselves, with no approval",
    ),
    "documents.certificate_text": (DEFAULT_TEXTS["certificate"], _document_text, "Wording of the degree certificate. Fields: " + " ".join("{" + f + "}" for f in DOCUMENT_FIELDS)),
    "documents.transcript_text": (DEFAULT_TEXTS["transcript"], _document_text, "Wording above the transcript table (the table itself is automatic)"),
    "documents.letter_text": (DEFAULT_TEXTS["letter"], _document_text, "Wording of the letter of completion"),
    "documents.results_text": (DEFAULT_TEXTS["results"], _document_text, "Wording of the statement of results"),
    "documents.signatory_name": ("", _text, "Name printed under the signature on documents"),
    "documents.signatory_title": ("Academic Registrar", _text, "Title printed under the signature on documents"),
    "documents.footer": ("", _text, "Line printed at the foot of every document (for example the verification instructions)"),
    "documents.auto_issue": (False, _boolean, "Issue a requested document at once when the student is eligible and cleared, with no approval step"),
    "support.response_hours": (48, _number(1, 720), "Hours within which the office should first reply to a help-desk ticket"),
    "students.number_format": (
        "{year}/{programme}/{seq:04d}", _number_format,
        "Student number template: {year}, {intake} (month of the intake, e.g. JAN), {programme}, {univ} and {seq}",
    ),
    "admissions.two_stage": (False, _boolean, "Admit provisionally first; full admission once every condition is met"),
    "admissions.conditions": ([], _text_list, "Conditions to meet for full admission, one per line"),
    "admissions.payment_options": ([], _text_list, "Fee payment options shown in the offer letter, one per line"),
    "admissions.signatory": ("Academic Registrar", _text, "Who signs the offer letter"),
    "admissions.offer_letter": (
        OFFER_LETTER, _text,
        "Offer letter text. Fields: {date} {name} {first_name} {programme} {duration} {start_date} {student_number} {university} {conditions} {payment_options} {signatory}",
    ),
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
