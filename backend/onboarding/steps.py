"""The steps of the first-run setup wizard.

Each step is one entry in ``STEPS``. A step declares:

* ``questions`` - what it asks. A question may carry ``show_if``: it is asked
  only when an earlier answer has one of the listed values. Answers are keyed
  ``"step.question"`` so any later step can read them.
* ``applies(ctx)`` - ``(True, "")`` when the step should run, or
  ``(False, reason)`` to skip it. This is how an earlier answer, or the state of
  the university, sends the setup in one direction rather than another.
* ``defaults(ctx)`` - the starting answers, read from the university's current
  configuration, so the wizard always shows what is really in force.
* ``notes(ctx)`` - facts to show (a DNS record to add, the chain that will be built).
* ``apply(ctx, answers)`` - configures the system using the ordinary services
  (settings, structure, grading, approval flows). The wizard adds no rules of its own.

``ctx`` is a ``Context``: the deployment mode, the tenant and all answers so far.
To add a step, add a dictionary here; the screens draw it without changes.
"""

import datetime
import re
from dataclasses import dataclass, field

from django.conf import settings
from django.db import connection

from core.exceptions import DomainError
from core.modules import MODULES


@dataclass
class Context:
    """What a step can look at: the mode, the university and every answer given so far."""

    mode: str
    tenant: object
    answers: dict = field(default_factory=dict)

    def get(self, key, default=None):
        """Return the answer stored under ``"step.question"``."""
        return self.answers.get(key, default)


# --- Structure templates ------------------------------------------------------

STRUCTURES = {
    "faculty_department": ("Faculties with departments", ["Faculty", "Department"]),
    "college_school_department": ("Colleges, schools and departments", ["College", "School", "Department"]),
    "school_department": ("Schools with departments", ["School", "Department"]),
    "faculty": ("Faculties only (programmes sit in the faculty)", ["Faculty"]),
    "custom": ("I will build it myself on the Structure screen", []),
}


def head_role_for(ctx):
    """Return the role that heads the unit where a student studies, judged from the structure.

    With departments it is the Head of Department; with faculties, schools or
    colleges only it is the Dean.
    """
    from academics.models import OrgLevel

    template = ctx.get("structure.template")
    if template and template != "custom":
        return "head_of_department" if "Department" in STRUCTURES[template][1] else "dean"
    names = {n.lower() for n in OrgLevel.objects.values_list("name", flat=True)}
    return "head_of_department" if "department" in names else "dean"


def _initials(name, taken):
    """Make a short unique unit code from a name, e.g. "Faculty of Computing" -> "FC"."""
    words = [w for w in re.split(r"[^A-Za-z0-9]+", name) if w and w.lower() not in {"of", "and", "the", "&"}]
    base = "".join(w[0] for w in words).upper()[:8] or "U"
    code, n = base, 2
    while code in taken:
        code, n = f"{base}{n}", n + 1
    taken.add(code)
    return code


# --- Step 1: address ------------------------------------------------------------


def _address_applies(ctx):
    return True, ""


def _address_defaults(ctx):
    primary = ctx.tenant.domains.filter(is_primary=True).first()
    return {"domain": primary.domain if primary else ""}


def _address_notes(ctx):
    from universities.services import dns_instructions, needs_dns

    domains = list(ctx.tenant.domains.order_by("-is_primary", "domain").values_list("domain", flat=True))
    if ctx.mode == "hosted":
        notes = [
            "You are on the hosted service: the University SIS team runs the servers, backups and upgrades.",
            "Your addresses: " + (", ".join(domains) or "none yet") + ". The platform team adds or changes them.",
        ]
    else:
        notes = [
            "You run this installation on your own server: your ICT team looks after backups and upgrades.",
            "Enter the address people will type, for example sis.niu.ac.ug. Any other name or IP that reaches "
            "the server also opens your university.",
        ]
    return {"notes": notes, "records": [dns_instructions(d) for d in domains if needs_dns(d)]}


def _address_apply(ctx, answers):
    from universities.services import add_domain, clean_domain

    if ctx.mode != "onprem" or not answers.get("domain"):
        return
    domain = clean_domain(answers["domain"])
    if not ctx.tenant.domains.filter(domain=domain).exists():
        add_domain(ctx.tenant, domain, make_primary=True)
    else:
        ctx.tenant.domains.update(is_primary=False)
        ctx.tenant.domains.filter(domain=domain).update(is_primary=True)


# --- Step 2: sign-in ------------------------------------------------------------


def _signin_defaults(ctx):
    return {
        "method": "both" if ctx.tenant.google_workspace_domain else "password",
        "google_domain": ctx.tenant.google_workspace_domain,
    }


def _signin_notes(ctx):
    notes = ["Accounts stay invite-only: nobody can register themselves, whichever method you choose."]
    if not (ctx.tenant.google_client_id or settings.GOOGLE_OAUTH_CLIENT_ID):
        notes.append(
            "Google sign-in also needs a Google OAuth client ID on the server "
            "(GOOGLE_OAUTH_CLIENT_ID). Until it is set, people sign in with passwords."
        )
    return {"notes": notes}


def _signin_apply(ctx, answers):
    from universities.services import clean_domain

    google = answers["method"] in {"google", "both"}
    ctx.tenant.google_workspace_domain = clean_domain(answers.get("google_domain")) if google else ""
    ctx.tenant.save(update_fields=["google_workspace_domain"])


# --- Step 3: structure ----------------------------------------------------------


def _structure_applies(ctx):
    from academics.models import OrgLevel, OrgUnit

    if OrgUnit.objects.exists() and "structure" not in ctx.answers.get("_done", []):
        levels = " > ".join(OrgLevel.objects.values_list("name", flat=True))
        return False, f"Your structure already exists ({levels}). Change it on the Structure screen."
    return True, ""


def _structure_notes(ctx):
    return {"notes": [
        "Choose the shape that matches your university. You can rename levels and add units later.",
        "This answer decides who approves requests in the last step: with departments, the Head of "
        "Department comes first; with faculties only, the Dean.",
    ]}


def _structure_apply(ctx, answers):
    from academics.models import OrgLevel, OrgUnit
    from academics.services import create_unit

    template = answers["template"]
    if template == "custom" or OrgUnit.objects.exists():
        return
    levels = []
    for rank, name in enumerate(STRUCTURES[template][1], start=1):
        level, _ = OrgLevel.objects.get_or_create(name=name, defaults={"rank": rank})
        levels.append(level)
    taken = set(OrgUnit.objects.values_list("code", flat=True))
    for name in answers.get("top_units") or []:
        create_unit(name=name, code=_initials(name, taken), level=levels[0])


def _modules_defaults(ctx):
    from core.modules import MODULES, enabled_modules

    on = set(enabled_modules())
    return {key: key in on for key in MODULES}


def _modules_apply(ctx, answers):
    """Switch on the chosen modules, adding what each one needs so the choice is always consistent."""
    from core.modules import MODULES
    from core.settings_registry import set_setting

    chosen = {key for key in MODULES if answers.get(key)}
    for key in list(chosen):
        chosen.update(MODULES[key][2])
    set_setting("modules.enabled", [key for key in MODULES if key in chosen])


# --- Step 4: calendar -----------------------------------------------------------


def _calendar_defaults(ctx):
    from core.settings_registry import get_setting

    today = datetime.date.today()
    start_year = today.year if today.month >= 7 else today.year - 1
    return {"term_system": get_setting("academics.term_system"), "year_label": f"{start_year}/{start_year + 1}",
            "first_term_start": ""}


def _calendar_notes(ctx):
    from academics.models import Semester

    notes = ["Semesters: two teaching terms a year. Trimesters: three, for example January, May and September."]
    if Semester.objects.exists():
        notes.append("Terms already exist, so no new term is created; manage them on the Structure screen.")
    else:
        notes.append("Give the first day of the current term to create it now and open registration.")
    return {"notes": notes}


def _calendar_apply(ctx, answers):
    from academics.models import Semester
    from core.settings_registry import set_setting

    set_setting("academics.term_system", answers["term_system"])
    if not re.fullmatch(r"\d{4}(/\d{4})?", answers["year_label"]):
        raise DomainError("Write the academic year like 2026/2027 (or 2027).", "bad_answer")
    start = answers.get("first_term_start")
    if start and not Semester.objects.exists():
        weeks = 15 if answers["term_system"] == "semester" else 12
        Semester.objects.create(
            year_label=answers["year_label"], number=1, start_date=start,
            end_date=start + datetime.timedelta(weeks=weeks), registration_open=True, is_current=True,
        )


# --- Step 5: grading ------------------------------------------------------------

FOUR_POINT = [("A", 80, "4.0", True), ("B+", 75, "3.5", True), ("B", 70, "3.0", True), ("C+", 65, "2.5", True),
              ("C", 60, "2.0", True), ("D", 50, "1.0", True), ("F", 0, "0.0", False)]
FOUR_POINT_CLASSES = [("First Class", "3.60"), ("Second Class Upper", "3.00"), ("Second Class Lower", "2.50"),
                      ("Pass", "2.00")]


def _grading_defaults(ctx):
    from core.settings_registry import get_setting

    split = f"{int(get_setting('marks.coursework_max'))}/{int(get_setting('marks.exam_max'))}"
    return {"scale": "keep", "split": split if split in {"40/60", "30/70", "50/50"} else "40/60"}


def _grading_notes(ctx):
    return {"notes": [
        "The 5-point scale (A = 5.0 from 80%) is common in Ugandan universities; the 4-point scale tops at 4.0.",
        "The Registrar can fine-tune every band and degree class later on the Grading screen.",
    ]}


def _grading_apply(ctx, answers):
    from core.settings_registry import set_setting
    from results.services import DEFAULT_BANDS, DEFAULT_CLASSES, replace_degree_classes, replace_grade_scale

    coursework, exam = (int(x) for x in answers["split"].split("/"))
    set_setting("marks.coursework_max", coursework)
    set_setting("marks.exam_max", exam)
    scale = answers["scale"]
    if scale == "keep":
        return
    bands, classes = (DEFAULT_BANDS, DEFAULT_CLASSES) if scale == "five_point" else (FOUR_POINT, FOUR_POINT_CLASSES)
    replace_grade_scale([{"letter": g, "min_score": m, "points": p, "is_pass": ok} for g, m, p, ok in bands])
    replace_degree_classes([{"name": n, "min_cgpa": c} for n, c in classes])


# --- Step 6: fees ---------------------------------------------------------------


def _fees_defaults(ctx):
    from core.settings_registry import get_setting

    return {"require_clearance": get_setting("registration.require_fee_clearance"),
            "clearance_percent": get_setting("fees.clearance_percent")}


def _fees_apply(ctx, answers):
    from core.settings_registry import set_setting

    set_setting("registration.require_fee_clearance", answers["require_clearance"])
    if answers["require_clearance"]:
        set_setting("fees.clearance_percent", answers["clearance_percent"])


# --- Step 7: approvals ----------------------------------------------------------

ROLE_LABELS = {"head_of_department": "Head of Department", "dean": "Dean", "registrar": "Registrar"}


def approval_chains(level, head):
    """Return ``{action: [role codes]}`` for a strictness ``level`` and the unit ``head`` role."""
    if level == "light":
        first = ["registrar"]
        return {a: list(first) for a in ("results.approve", "student.deenrol", "documents.issue",
                                          "student.programme_change")}
    upper = [head, "dean"] if level == "strict" and head == "head_of_department" else [head]
    return {
        "results.approve": [*upper, "registrar"],
        "student.deenrol": [head, "registrar"],
        "student.programme_change": [*upper, "registrar"],
        "documents.issue": ["registrar"],
    }


def _approvals_defaults(ctx):
    return {"level": "standard"}


def _approvals_notes(ctx):
    from approvals.registry import ACTIONS

    head = head_role_for(ctx)
    notes = [f"From your structure, the person who heads a student's unit is the {ROLE_LABELS[head]}."]
    for level, label in (("light", "Light"), ("standard", "Standard"), ("strict", "Strict")):
        chain = approval_chains(level, head)["results.approve"]
        if level == "strict" and chain == approval_chains("standard", head)["results.approve"]:
            notes.append("Strict: the same as Standard for your structure, because a "
                         f"{ROLE_LABELS[head]}'s unit has no academic level above it.")
            continue
        notes.append(f"{label}: publishing results needs " + " → ".join(ROLE_LABELS[r] for r in chain) + ".")
    notes.append("Whatever you choose, nobody approves their own request or two steps of the same request. "
                 f"{len(ACTIONS)} kinds of request are covered; edit any chain later on the Approval chains screen.")
    return {"notes": notes}


def _approvals_apply(ctx, answers):
    from access.models import Role
    from approvals.models import ApprovalFlow, ApprovalStep
    from approvals.registry import ACTIONS

    roles = {r.code: r for r in Role.objects.filter(code__in=list(ROLE_LABELS))}
    for action, chain in approval_chains(answers["level"], head_role_for(ctx)).items():
        flow, _ = ApprovalFlow.objects.get_or_create(action=action, defaults={"name": ACTIONS[action]["label"]})
        flow.steps.all().delete()
        order = 0
        for code in chain:
            if code in roles:
                order += 1
                ApprovalStep.objects.create(flow=flow, order=order, role=roles[code], label=ROLE_LABELS[code])


# --- The registry ---------------------------------------------------------------


def _always(ctx):
    return True, ""


def _no_notes(ctx):
    return {"notes": []}


STEPS = [
    {
        "key": "address", "title": "Where people will find you",
        "intro": "How this installation is run, and the web address of your university.",
        "questions": [
            {"key": "domain", "label": "Your web address", "type": "text", "required": False,
             "help": "For example sis.niu.ac.ug", "modes": ["onprem"]},
        ],
        "applies": _address_applies, "defaults": _address_defaults, "notes": _address_notes, "apply": _address_apply,
    },
    {
        "key": "signin", "title": "How people sign in",
        "intro": "Use passwords, your Google Workspace accounts, or both.",
        "questions": [
            {"key": "method", "label": "Sign-in method", "type": "choice", "options": [
                {"value": "password", "label": "Email and password"},
                {"value": "google", "label": "Google Workspace accounts", "help": "Best if staff and students already have university Google accounts."},
                {"value": "both", "label": "Both"},
            ]},
            {"key": "google_domain", "label": "Your Google Workspace domain", "type": "text",
             "help": "The part after @ in your university email, e.g. niu.ac.ug",
             "show_if": {"signin.method": ["google", "both"]}},
        ],
        "applies": _always, "defaults": _signin_defaults, "notes": _signin_notes, "apply": _signin_apply,
    },
    {
        "key": "structure", "title": "Your structure",
        "intro": "The levels of your university and its top-level units.",
        "questions": [
            {"key": "template", "label": "How is your university organised?", "type": "choice",
             "options": [{"value": k, "label": label} for k, (label, _) in STRUCTURES.items()]},
            {"key": "top_units", "label": "Top-level units, one per line", "type": "lines",
             "help": "For example: Faculty of Computing and Technology",
             "show_if": {"structure.template": [k for k in STRUCTURES if k != "custom"]}},
        ],
        "applies": _structure_applies, "defaults": lambda ctx: {"template": "faculty_department", "top_units": []},
        "notes": _structure_notes, "apply": _structure_apply,
    },
    {
        "key": "calendar", "title": "Your teaching year",
        "intro": "How the year is split into terms, and the term you are in now.",
        "questions": [
            {"key": "term_system", "label": "Terms per year", "type": "choice", "options": [
                {"value": "semester", "label": "Semesters (2 a year)"},
                {"value": "trimester", "label": "Trimesters (3 a year)"},
            ]},
            {"key": "year_label", "label": "Academic year", "type": "text", "help": "For example 2026/2027"},
            {"key": "first_term_start", "label": "First day of the current term (optional)", "type": "date",
             "required": False},
        ],
        "applies": _always, "defaults": _calendar_defaults, "notes": _calendar_notes, "apply": _calendar_apply,
    },
    {
        "key": "modules", "optional": True, "title": "What do you want to start with?",
        "intro": "Switch on only the parts you need. Anything you already run well elsewhere, such as an admission portal, can stay as it is and be added or connected later.",
        "questions": [
            {"key": key, "label": f"{name}: {text}", "type": "boolean"} for key, (name, text, _n, _p) in MODULES.items()
        ],
        "applies": _always, "defaults": _modules_defaults, "notes": _no_notes, "apply": _modules_apply,
    },
    {
        "key": "grading", "title": "Marks and grades",
        "intro": "How marks are split and which grading scale you use.",
        "questions": [
            {"key": "split", "label": "Coursework / exam split", "type": "choice", "options": [
                {"value": "40/60", "label": "40% coursework, 60% exam"},
                {"value": "30/70", "label": "30% coursework, 70% exam"},
                {"value": "50/50", "label": "50% coursework, 50% exam"},
            ]},
            {"key": "scale", "label": "Grading scale", "type": "choice", "options": [
                {"value": "keep", "label": "Keep the current scale"},
                {"value": "five_point", "label": "5-point scale (A = 5.0)"},
                {"value": "four_point", "label": "4-point scale (A = 4.0)"},
            ]},
        ],
        "applies": _always, "defaults": _grading_defaults, "notes": _grading_notes, "apply": _grading_apply,
    },
    {
        "key": "fees", "title": "Fees and registration",
        "intro": "Whether students must pay before they register for courses.",
        "questions": [
            {"key": "require_clearance", "label": "Students must be cleared on fees before registering", "type": "boolean"},
            {"key": "clearance_percent", "label": "Percent of the invoice that must be paid", "type": "number",
             "min": 0, "max": 100, "show_if": {"fees.require_clearance": [True]}},
        ],
        "applies": _always, "defaults": _fees_defaults, "notes": _no_notes, "apply": _fees_apply,
    },
    {
        "key": "approvals", "title": "Who approves what",
        "intro": "How many people must agree before results are published or a student's record changes.",
        "questions": [
            {"key": "level", "label": "How strict should approvals be?", "type": "choice", "options": [
                {"value": "light", "label": "Light: the Registrar alone"},
                {"value": "standard", "label": "Standard: the unit head, then the Registrar"},
                {"value": "strict", "label": "Strict: every level of the hierarchy, then the Registrar"},
            ]},
        ],
        "applies": _always, "defaults": _approvals_defaults, "notes": _approvals_notes, "apply": _approvals_apply,
    },
]

BY_KEY = {step["key"]: step for step in STEPS}


# --- Answer checking ------------------------------------------------------------


def visible(question, ctx, step_key, pending):
    """Return True if ``question`` is asked, given the deployment mode and the answers so far."""
    if "modes" in question and ctx.mode not in question["modes"]:
        return False
    for key, allowed in (question.get("show_if") or {}).items():
        value = pending.get(key.split(".", 1)[1]) if key.startswith(f"{step_key}.") else ctx.get(key)
        if value not in allowed:
            return False
    return True


def clean_answer(question, value):
    """Check one answer against its question and return the cleaned value."""
    kind, label = question["type"], question["label"]
    required = question.get("required", True)
    empty = value is None or value == "" or value == []
    if empty:
        if required and kind != "boolean":
            raise DomainError(f"Please answer: {label}.", "missing_answer")
        return [] if kind == "lines" else ("" if kind in {"text", "date"} else None)
    if kind == "choice":
        if value not in [o["value"] for o in question["options"]]:
            raise DomainError(f"Choose one of the options for: {label}.", "bad_answer")
        return value
    if kind == "boolean":
        if not isinstance(value, bool):
            raise DomainError(f"Answer yes or no: {label}.", "bad_answer")
        return value
    if kind == "number":
        try:
            number = float(value)
        except (TypeError, ValueError) as exc:
            raise DomainError(f"Enter a number: {label}.", "bad_answer") from exc
        if not question.get("min", number) <= number <= question.get("max", number):
            raise DomainError(f"{label}: between {question['min']} and {question['max']}.", "bad_answer")
        return number
    if kind == "date":
        try:
            return datetime.date.fromisoformat(str(value))
        except ValueError as exc:
            raise DomainError(f"Enter a date (YYYY-MM-DD): {label}.", "bad_answer") from exc
    if kind == "lines":
        lines = value if isinstance(value, list) else str(value).splitlines()
        lines = [str(v).strip() for v in lines if str(v).strip()]
        if len(lines) > 30 or any(len(v) > 200 for v in lines):
            raise DomainError(f"Up to 30 lines of at most 200 characters: {label}.", "bad_answer")
        if len({v.lower() for v in lines}) != len(lines):
            raise DomainError(f"Each line must be different: {label}.", "bad_answer")
        return lines
    if not isinstance(value, str) or len(value) > 200:
        raise DomainError(f"Enter text of at most 200 characters: {label}.", "bad_answer")
    return value.strip()


def current_context():
    """Build the ``Context`` for the university the request is for."""
    from .models import SetupState

    state = SetupState.get()
    return Context(mode=settings.DEPLOYMENT_MODE, tenant=connection.tenant,
                   answers={**state.answers, "_done": list(state.done)})
