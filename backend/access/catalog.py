"""The list of things the *code* can protect.

The system decides which permissions exist (each one guards real code).
Each university decides which of its **roles** hold which permissions.
"""

PERMISSIONS = {
    "structure.manage": "Manage units, programmes, courses, offerings, timetable and curriculum (within scope)",
    "staff.view": "View staff records",
    "students.view": "View student records and transcripts (within scope)",
    "students.manage": "Change student records such as year of study and fee category (within scope)",
    "admissions.manage": "Review, admit and reject applications (within scope)",
    "marks.enter": "Enter marks for the courses you teach",
    "marks.override": "Enter or change marks for any course in scope",
    "results.view": "View all results in scope",
    "fees.view": "View invoices and fee structures (within scope)",
    "fees.manage": "Manage fee categories and structures, issue invoices",
    "payments.record": "Record payments",
    "requests.create": "Start approval requests on behalf of students (e.g. de-enrolment)",
    "approvals.act": "Act on approval steps assigned to your role",
    "users.manage": "Create users and assign roles",
    "roles.manage": "Create and edit roles",
    "settings.manage": "Change university settings, approval chains and automation",
    "grading.manage": "Edit the grading scale, degree classes and mark limits",
    "clearance.manage": "Clear students on graduation clearance items (limited to the item's office role)",
    "documents.manage": "Process transcript, certificate and letter requests and issue verifiable documents",
    "tickets.handle": "Answer and close student help-desk tickets",
    "teaching.plan": "Choose the lecturer of each course and design the timetable (within scope)",
    "registration.coordinate": "Coordinate course registration: assign each student's courses, accept or reject registration and drop requests (within scope)",
    "channels.manage": "Create and revoke bank / mobile-money payment channels",
}

# Starting roles seeded for a new university. They are ordinary roles: the
# university can edit, rename, delete or extend them (only "admin" is protected
# so a university can never lock itself out).
DEFAULT_ROLES = {
    "admin": ("University Admin", list(PERMISSIONS), True),
    "registrar": (
        "Registrar",
        [
            "structure.manage", "staff.view", "students.view", "students.manage", "admissions.manage",
            "marks.override", "results.view", "fees.view", "requests.create", "approvals.act",
            "grading.manage", "clearance.manage", "documents.manage", "tickets.handle",
        ],
        False,
    ),
    "dean": (
        "Dean",
        ["structure.manage", "staff.view", "students.view", "results.view", "approvals.act", "requests.create", "teaching.plan"],
        False,
    ),
    "head_of_department": (
        "Head of Department",
        ["structure.manage", "staff.view", "students.view", "results.view", "approvals.act", "requests.create", "teaching.plan"],
        False,
    ),
    "assistant": ("Assistant", ["staff.view", "students.view", "results.view"], False),
    "lecturer": ("Lecturer", ["marks.enter", "students.view"], False),
    "coordinator": (
        "Programme Coordinator",
        ["marks.enter", "students.view", "registration.coordinate", "teaching.plan"],
        False,
    ),
    "chancellor": ("Chancellor", ["staff.view", "students.view", "results.view", "approvals.act"], False),
    "vice_chancellor": (
        "Vice Chancellor",
        ["structure.manage", "staff.view", "students.view", "results.view", "fees.view", "approvals.act", "requests.create"],
        False,
    ),
    "dvc_academic": (
        "Deputy Vice Chancellor (Academic Affairs)",
        ["structure.manage", "staff.view", "students.view", "results.view", "approvals.act", "requests.create"],
        False,
    ),
    "dvc_finance_admin": (
        "Deputy Vice Chancellor (Finance and Administration)",
        ["staff.view", "students.view", "fees.view", "approvals.act", "requests.create"],
        False,
    ),
    "university_secretary": ("University Secretary", ["staff.view", "students.view", "approvals.act"], False),
    "finance": (
        "Finance Officer",
        ["fees.view", "fees.manage", "payments.record", "students.view", "clearance.manage", "channels.manage"],
        False,
    ),
}

# Default approval chain for publishing results: one step by the Registrar role.
DEFAULT_RESULT_APPROVER = "registrar"
