"""Module map and progress: what a student has done, what is left and what to take next.

Trimester universities admit students in any term, so "year 2, semester 1"
means nothing. The programme instead lists its modules with a *stage*, their
prerequisites and the terms they run in. A student's position is worked out
from approved results: passed, failed, in progress, offered, or still to do.
The next term's courses are proposed from that, whatever the intake date was.
"""

from academics.models import Semester
from results.models import Result

from .models import Curriculum, Offering, Registration


def build_progress(student):
    """Return a student's progress through the programme's module map.

    Returns:
        dict: ``modules`` (each with a ``state``), ``summary`` counts and credits,
        and ``proposal`` (modules to take in the current term, with offering ids).

    """
    entries = list(Curriculum.objects.filter(programme=student.programme).select_related("course").prefetch_related("course__prerequisites"))
    approved = Result.objects.filter(registration__student=student, status=Result.Status.APPROVED)
    passed = set(approved.filter(passed=True).values_list("registration__offering__course_id", flat=True))
    failed = set(approved.filter(passed=False).values_list("registration__offering__course_id", flat=True)) - passed
    regs = Registration.objects.filter(student=student)
    in_progress = set(regs.filter(status=Registration.Status.REGISTERED).values_list("offering__course_id", flat=True)) - passed - failed
    offered = set(regs.filter(status=Registration.Status.ASSIGNED).values_list("offering__course_id", flat=True)) - passed
    semester = Semester.objects.filter(is_current=True).first()
    running = {}
    if semester:
        running = {o.course_id: o for o in Offering.objects.filter(semester=semester)}

    modules, candidates = [], []
    for e in entries:
        c = e.course
        state = "passed" if c.id in passed else "failed" if c.id in failed else "in_progress" if c.id in in_progress else "offered" if c.id in offered else "remaining"
        row = {"curriculum": e.id, "course": c.id, "code": c.code, "title": c.title, "credits": c.credits, "stage": e.stage,
               "is_core": e.is_core, "offered_terms": e.offered_terms, "state": state, "reason": ""}
        if state in ("remaining", "failed"):
            missing = [p.code for p in c.prerequisites.all() if p.id not in passed]
            if missing:
                row["reason"] = f"Needs {', '.join(missing)} first"
            elif e.offered_terms and (not semester or semester.number not in e.offered_terms):
                row["reason"] = "Does not run this term"
            elif c.id not in running:
                row["reason"] = "Not on offer this term yet"
            elif not e.is_core and state == "remaining":
                row["reason"] = "Elective: you choose"
            else:
                candidates.append((0 if state == "failed" else 1, e.stage, c.code, row, running[c.id]))
        modules.append(row)

    limit = student.programme.max_credits_per_semester
    used = sum(m["credits"] for m in modules if m["state"] in ("in_progress", "offered"))
    proposal = []
    for _, _, _, row, offering in sorted(candidates, key=lambda x: x[:3]):
        if used + row["credits"] > limit:
            row["reason"] = "Would go over your credit limit this term"
            continue
        used += row["credits"]
        proposal.append({**row, "offering": offering.id})
    for row in modules:
        row["proposed"] = any(p["course"] == row["course"] for p in proposal)

    total = sum(m["credits"] for m in modules)
    done = sum(m["credits"] for m in modules if m["state"] == "passed")
    return {
        "modules": modules,
        "proposal": proposal,
        "summary": {
            "modules_total": len(modules), "modules_passed": sum(m["state"] == "passed" for m in modules),
            "credits_total": total, "credits_passed": done,
            "failed": sum(m["state"] == "failed" for m in modules),
            "core_remaining": sum(m["is_core"] and m["state"] in ("remaining", "failed") for m in modules),
            "percent": round(100 * done / total) if total else 0,
        },
    }
