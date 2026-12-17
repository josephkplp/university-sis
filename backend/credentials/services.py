"""Clearance, document requests and verifiable documents.

The aim is that a graduate never has to guess: what is holding them is listed
by name, every status change is recorded, and a finished document can be
verified by anyone with its code.
"""

import secrets

from django.db import transaction
from django.utils import timezone

from access.models import RoleAssignment
from access.services import can, require
from approvals.services import start
from core.exceptions import DomainError
from core.notifications import notify
from core.settings_registry import get_number, get_setting
from fees.models import Invoice
from fees.services import balance
from results.services import build_transcript

from .models import ClearanceItem, ClearanceStatus, DocumentEvent, DocumentRequest, IssuedDocument

_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no 0/O/1/I so a printed code is easy to read
OPEN = (DocumentRequest.Status.SUBMITTED, DocumentRequest.Status.APPROVED, DocumentRequest.Status.READY,
        DocumentRequest.Status.DISPATCHED)

# Example list; each university edits its own.
DEFAULT_ITEMS = [
    ("fees", "Tuition and other fees", "No unpaid invoice.", ClearanceItem.Rule.FEES),
    ("department", "Department", "Coursework and project completed.", ClearanceItem.Rule.MANUAL),
    ("library", "Library", "All books returned.", ClearanceItem.Rule.MANUAL),
]


def seed_default_clearance():
    """Create the example clearance items in the current schema if none exist."""
    if ClearanceItem.objects.exists():
        return
    for order, (code, name, description, rule) in enumerate(DEFAULT_ITEMS, start=1):
        ClearanceItem.objects.create(code=code, name=name, description=description, rule=rule, order=order)


def new_code():
    """Return an unused verification code such as ``K7QF3M9XWA2B`` (12 characters)."""
    while True:
        code = "".join(secrets.choice(_ALPHABET) for _ in range(12))
        if not IssuedDocument.objects.filter(code=code).exists():
            return code


def pretty_code(code):
    """Return ``code`` in the printed form ``XXXX-XXXX-XXXX``."""
    return f"{code[:4]}-{code[4:8]}-{code[8:]}"


def _fees_cleared(student):
    """Return True when every invoice of ``student`` is fully paid."""
    return all(balance(inv) <= 0 for inv in Invoice.objects.filter(student=student))


def clearance_overview(student):
    """Return the student's clearance state as a list of items plus an overall flag.

    Each row: ``code``, ``name``, ``description``, ``cleared``, ``auto``, ``note``,
    ``office`` (the role that decides), ``decided_at``.
    """
    rows, statuses = [], {s.item_id: s for s in ClearanceStatus.objects.filter(student=student)}
    for item in ClearanceItem.objects.filter(is_active=True).select_related("office_role"):
        status = statuses.get(item.pk)
        auto = item.rule == ClearanceItem.Rule.FEES
        cleared = _fees_cleared(student) if auto else bool(status and status.cleared)
        rows.append(
            {
                "code": item.code, "name": item.name, "description": item.description,
                "cleared": cleared, "auto": auto, "note": status.note if status else "",
                "office": item.office_role.name if item.office_role else "",
                "decided_at": status.decided_at if status else None,
            }
        )
    return {"items": rows, "all_cleared": all(r["cleared"] for r in rows)}


def eligibility(student):
    """Return what the university's graduation rules say about ``student`` right now.

    Output: ``earned_credits``, ``required_credits``, ``cgpa``, ``min_cgpa`` and ``eligible``.
    A requirement set to 0 is not checked.
    """
    transcript = build_transcript(student)
    required, minimum = get_number("graduation.required_credits"), get_number("graduation.min_cgpa")
    from decimal import Decimal

    ok = transcript["credits_earned"] >= required and Decimal(transcript["cgpa"]) >= minimum
    return {
        "earned_credits": transcript["credits_earned"], "required_credits": int(required),
        "cgpa": transcript["cgpa"], "min_cgpa": format(minimum.normalize(), "f"), "eligible": ok,
        "classification": transcript["classification"],
    }


def holds_office_role(user, item):
    """Return True if ``user`` may clear ``item`` (holds its office role, or the item names none)."""
    if item.office_role_id is None:
        return True
    return RoleAssignment.objects.filter(user=user, role_id=item.office_role_id, is_active=True).exists()


@transaction.atomic
def set_clearance(student, item, cleared, note, user):
    """Clear (or un-clear) ``student`` on ``item`` and tell the student.

    Raises:
        DomainError: the item is automatic, or the user lacks the permission or the item's office role.

    """
    require(user, "clearance.manage", student.programme.unit)
    if item.rule == ClearanceItem.Rule.FEES:
        raise DomainError("This item is worked out automatically from the student's invoices.", "automatic_item")
    if not holds_office_role(user, item):
        raise DomainError(f"Only the {item.office_role.name} can clear this item.", "forbidden")
    status, _ = ClearanceStatus.objects.update_or_create(
        student=student, item=item,
        defaults={"cleared": bool(cleared), "note": note or "", "decided_by": user, "decided_at": timezone.now()},
    )
    notify(
        student.user,
        f"Clearance: {item.name}",
        ("Cleared." if cleared else f"Not cleared. {status.note}".strip()),
    )
    return status


def _log(request, status, note="", by=None):
    """Append a timeline event and tell the student what changed."""
    DocumentEvent.objects.create(request=request, status=status, note=note, by=by)
    label = DocumentRequest.Status(status).label
    notify(request.student.user, f"{request.get_kind_display()}: {label}", note)


@transaction.atomic
def request_document(student, kind, delivery, address="", note=""):
    """Open a document request and send it into the university's approval chain.

    Raises:
        DomainError: invalid delivery, missing address, an open request of the same
            kind, graduation rules not met (certificates), or clearance outstanding.
            The message always says *what* is missing.

    """
    if kind not in IssuedDocument.Kind.values:
        raise DomainError("Unknown document type.", "bad_kind")
    if kind == IssuedDocument.Kind.RESULTS:
        raise DomainError(
            "A statement of results needs no request: use 'Get my statement of results' and it is issued at once.", "self_service"
        )
    options = get_setting("documents.delivery_options")
    if delivery not in options:
        raise DomainError(f"Choose a delivery option: {', '.join(options)}.", "bad_delivery")
    if delivery == "courier" and not (address or "").strip():
        raise DomainError("Give the address the courier should deliver to.", "address_required")
    if DocumentRequest.objects.filter(student=student, kind=kind, status__in=OPEN).exists():
        raise DomainError("You already have an open request for this document.", "already_requested")
    if kind == IssuedDocument.Kind.CERTIFICATE:
        rules = eligibility(student)
        if not rules["eligible"]:
            raise DomainError(
                f"Not yet eligible: {rules['earned_credits']} of {rules['required_credits']} credits earned, "
                f"CGPA {rules['cgpa']} (minimum {rules['min_cgpa']}).",
                "not_eligible",
            )
        overview = clearance_overview(student)
        if not overview["all_cleared"]:
            held = ", ".join(r["name"] for r in overview["items"] if not r["cleared"])
            raise DomainError(f"Clearance is outstanding: {held}.", "not_cleared")
    request = DocumentRequest.objects.create(
        student=student, kind=kind, delivery=delivery, address=address or "", note=note or ""
    )
    if get_setting("documents.auto_issue"):
        request.document = issue_document(student, kind)
        request.status = DocumentRequest.Status.READY if delivery == "download" else DocumentRequest.Status.APPROVED
        request.save()
        _log(request, request.status, "Issued automatically under the university's rules (eligible and cleared).")
        return request
    approval = start(
        "documents.issue", student.user, f"{request.get_kind_display()} for {student.student_number}",
        subject_unit=student.programme.unit, payload={"document_request": request.pk},
    )
    _log(request, DocumentRequest.Status.SUBMITTED, f"Sent for approval (reference {approval.pk}).")
    return request


def render_document(kind, snap, code=""):
    """Fill the registrar's template for ``kind`` with the facts in ``snap``; return the frozen wording.

    The result holds the ``text``, the ``signatory`` line and the ``footer``. It is saved in the
    document's snapshot at issue, so changing a template later never alters a document already handed out.
    """
    from django.db import connection

    texts = {"certificate": "documents.certificate_text", "transcript": "documents.transcript_text",
             "letter": "documents.letter_text", "results": "documents.results_text"}
    values = {
        "name": snap["name"], "student_number": snap["student_number"], "programme": snap["programme"],
        "cgpa": snap["cgpa"], "classification": f", {snap['classification']}" if snap.get("classification") else "",
        "credits": snap["credits_earned"], "issued_on": snap["issued_on"],
        "university": getattr(connection.tenant, "name", ""), "code": pretty_code(code) if code else "",
    }
    signatory = ", ".join(x for x in (get_setting("documents.signatory_name"), get_setting("documents.signatory_title")) if x)
    values["signatory"] = signatory
    text = get_setting(texts[kind])
    for key, value in values.items():
        text = text.replace("{" + key + "}", str(value))
    return {"text": text, "signatory": signatory, "footer": get_setting("documents.footer")}


def preview_document(kind):
    """Render ``kind`` with sample facts, so the registrar can see a template before using it."""
    sample = {
        "name": "Sample Student", "student_number": "2026/BSC-CS/0001", "programme": "Bachelor of Science in Computer Science",
        "cgpa": "4.12", "classification": "First Class", "credits_earned": 120, "issued_on": timezone.localdate().isoformat(),
    }
    return render_document(kind, sample, "ABCD1234EFGH")


def issue_document(student, kind, issued_by=None):
    """Create the verifiable document with a frozen snapshot of the student's record."""
    transcript = build_transcript(student)
    base = {
        "name": transcript["name"], "student_number": transcript["student_number"],
        "programme": transcript["programme"], "cgpa": transcript["cgpa"],
        "classification": transcript["classification"], "credits_earned": transcript["credits_earned"],
        "issued_on": timezone.localdate().isoformat(),
    }
    if kind == IssuedDocument.Kind.TRANSCRIPT:
        base["transcript"] = transcript
    code = new_code()
    base["rendered"] = render_document(kind, base, code)
    return IssuedDocument.objects.create(code=code, kind=kind, student=student, snapshot=base, issued_by=issued_by)


def issue_results_statement(student):
    """Issue, at once, a verifiable statement of the student's approved results to date.

    Continuing students need to show employers and other institutions their
    results before they graduate. The statement holds only results the
    university has already approved, carries a code and QR that anyone can
    check, and needs no approval or clearance because it states nothing that
    is not already official. Asking again on the same day with no change
    returns the same document.

    Raises:
        DomainError: ``disabled`` (the university switched it off),
            ``not_active`` (suspended or withdrawn), ``no_results`` (nothing approved yet).

    """
    if not get_setting("documents.results_statement"):
        raise DomainError("Your university has not switched on instant statements of results.", "disabled")
    if student.status not in ("active", "graduated"):
        raise DomainError("Statements of results are available to active students and graduates.", "not_active")
    transcript = build_transcript(student)
    if not transcript["terms"]:
        raise DomainError("You have no approved results yet.", "no_results")
    today = timezone.localdate().isoformat()
    existing = IssuedDocument.objects.filter(student=student, kind=IssuedDocument.Kind.RESULTS, revoked=False).first()
    if (
        existing
        and existing.snapshot.get("issued_on") == today
        and existing.snapshot.get("cgpa") == transcript["cgpa"]
        and existing.snapshot.get("credits_earned") == transcript["credits_earned"]
    ):
        return existing
    document = issue_document(student, IssuedDocument.Kind.RESULTS)
    document.snapshot["transcript"] = transcript
    document.snapshot["interim"] = student.status == "active"
    document.save(update_fields=["snapshot"])
    return document


def on_document_approved(request, decided_by):
    """Approval handler: issue the document and move the request on.

    Digital copies are ``ready`` at once; collection and courier requests wait
    for the registry to prepare them (``approved``).
    """
    doc_request = DocumentRequest.objects.select_for_update().get(pk=request.payload["document_request"])
    doc_request.document = issue_document(doc_request.student, doc_request.kind, decided_by)
    doc_request.status = (
        DocumentRequest.Status.READY if doc_request.delivery == "download" else DocumentRequest.Status.APPROVED
    )
    doc_request.save()
    _log(doc_request, doc_request.status, "Approved.", decided_by)


def on_document_rejected(request, decided_by, note=""):
    """Approval handler: close the request and record the reason."""
    doc_request = DocumentRequest.objects.select_for_update().get(pk=request.payload["document_request"])
    doc_request.status, doc_request.note = DocumentRequest.Status.REJECTED, note
    doc_request.save()
    _log(doc_request, DocumentRequest.Status.REJECTED, note or "Rejected.", decided_by)


# What the registry may do next from each status (collect and courier flows).
_NEXT = {
    DocumentRequest.Status.APPROVED: {"ready", "dispatched", "completed"},
    DocumentRequest.Status.READY: {"dispatched", "completed"},
    DocumentRequest.Status.DISPATCHED: {"completed"},
}


@transaction.atomic
def advance_request(doc_request, status, user, tracking_ref="", note=""):
    """Move an approved request along (ready -> dispatched -> completed) and record it.

    Raises:
        DomainError: not allowed from the current status, a courier dispatch without a tracking reference,
            or the user lacks ``documents.manage`` over the student's unit.

    """
    require(user, "documents.manage", doc_request.student.programme.unit)
    allowed = _NEXT.get(doc_request.status, set())
    if status not in allowed:
        raise DomainError(f"A request that is '{doc_request.status}' cannot move to '{status}'.", "bad_transition")
    if status == "dispatched" and doc_request.delivery != "courier":
        raise DomainError("Only courier requests are dispatched.", "bad_transition")
    if status == "dispatched" and not tracking_ref.strip():
        raise DomainError("Enter the courier tracking reference so the graduate can follow it.", "tracking_required")
    doc_request.status = status
    if tracking_ref:
        doc_request.tracking_ref = tracking_ref.strip()
    doc_request.save()
    _log(doc_request, status, note or (f"Tracking: {doc_request.tracking_ref}" if tracking_ref else ""), user)
    return doc_request


def revoke_document(document, reason, user):
    """Mark a document as no longer valid (e.g. issued in error); verification then says so."""
    if not can(user, "documents.manage", document.student.programme.unit):
        raise DomainError("You do not have permission to do this here.", "forbidden")
    if not reason.strip():
        raise DomainError("Give a reason; it is shown to anyone who verifies the document.", "reason_required")
    document.revoked, document.revoked_reason = True, reason.strip()
    document.save(update_fields=["revoked", "revoked_reason"])
    return document


def verify(code):
    """Return the public facts about a document code, or raise ``unknown_code``.

    Only what a verifier needs is returned (name, programme, classification,
    issue date, validity): no student number, address or phone.
    """
    cleaned = (code or "").replace("-", "").replace(" ", "").upper()
    document = IssuedDocument.objects.filter(code=cleaned).select_related("student").first()
    if document is None:
        raise DomainError("No document has this code.", "unknown_code")
    snap = document.snapshot
    return {
        "valid": not document.revoked,
        "revoked_reason": document.revoked_reason if document.revoked else "",
        "kind": document.get_kind_display(),
        "name": snap["name"], "programme": snap["programme"],
        "classification": snap.get("classification", ""),
        "cgpa": snap["cgpa"] if document.kind in (IssuedDocument.Kind.TRANSCRIPT, IssuedDocument.Kind.RESULTS) else None,
        "interim": bool(snap.get("interim")),
        "issued_on": snap["issued_on"],
        "code": pretty_code(document.code),
    }
