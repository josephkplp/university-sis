"""The full NIU demonstration university, built for presenting the system.

Public facts come from niu.ac.ug (read on 16 December 2026): the five faculties
on the home page, the programmes listed on /study/ and
/niu-certificate-diploma-programmes/, three terms a year (January, May,
September), and the fee ranges on /fee-structure/. NIU does not publish its
course units, so every course unit, person, mark and payment below is
**invented for the demonstration**. Sample accounts use the reserved ``.test``
domain. Nothing here claims that NIU uses or endorses this system.

Everything is created through the same services the screens use (wizard,
registration rules, marks, approval chains, invoices, payments, help desk,
documents), so the demonstration behaves exactly like real use.
"""

import datetime
import random
from decimal import Decimal

PASSWORD = "Demo@12345"

# --- Public catalogue: faculties and programmes -----------------------------------------------------------------
# (code, name, terms). NIU runs three terms a year: certificates and diplomas take two years (6 terms),
# bachelor's degrees three (9), master's degrees two (6) and postgraduate diplomas one (3).

BUSINESS = "Faculty of Business and Management"
HEALTH = "Faculty of Nursing, Midwifery and Health Sciences"
COMPUTING = "Faculty of Computing and Technology"
DEVELOPMENT = "Faculty of International Development"
EDUCATION = "Faculty of Education and Social Sciences"

FACULTY_CODES = {BUSINESS: "FBM", HEALTH: "FNMHS", COMPUTING: "FCT", DEVELOPMENT: "FID", EDUCATION: "FESS"}

CATALOGUE = {
    BUSINESS: [
        ("CERT-AF", "Certificate in Accounting and Finance", 6),
        ("CERT-BA", "Certificate in Business Administration", 6),
        ("CERT-CCF", "Certificate in Customs Clearing and Forwarding", 6),
        ("CERT-SS", "Certificate in Secretarial Studies", 6),
        ("CERT-HIC", "Certificate in Hotel and Institutional Catering", 6),
        ("CERT-PLM", "Certificate in Procurement and Logistics Management", 6),
        ("DIP-AF", "Diploma in Accounting and Finance", 6),
        ("DIP-PLM", "Diploma in Procurement and Logistics Management", 6),
        ("DIP-CCF", "Diploma in Customs Clearing and Forwarding", 6),
        ("BBA", "Bachelor of Business Administration", 9),
        ("B-ACC", "Bachelor of Accounting", 9),
        ("B-BF", "Bachelor of Banking and Finance", 9),
        ("B-HRM", "Bachelor of Human Resource Management", 9),
        ("B-LSCM", "Bachelor of Logistics and Supply Chain Management", 9),
        ("B-PM", "Bachelor of Project Management", 9),
        ("B-EPM", "Bachelor of Entrepreneurship and Project Management", 9),
        ("B-EOG", "Bachelor of Energy, Oil and Gas Management", 9),
        ("B-ETH", "Bachelor of Event, Tourism and Hospitality Management", 9),
        ("PGD-HRM", "Postgraduate Diploma in Human Resource Management", 3),
        ("PGD-PPM", "Postgraduate Diploma in Project Planning and Management", 3),
        ("PGD-SCM", "Postgraduate Diploma in Supply Chain Management", 3),
        ("PGD-DM", "Postgraduate Diploma in Digital Marketing", 3),
        ("PGD-EOG", "Postgraduate Diploma in Energy, Oil and Gas Management", 3),
        ("MBA", "Master of Business Administration", 6),
        ("EMBA", "Executive Master of Business Administration", 6),
        ("MBA-AFI", "MBA in Accounting, Finance and Investment", 6),
        ("MBA-HRM", "MBA in Human Resource Management", 6),
        ("MBA-ESB", "MBA in Entrepreneurship and Small Business Management", 6),
        ("MBA-LSCM", "MBA in Logistics and Supply Chain Management", 6),
        ("MBA-SMDT", "MBA in Strategic Marketing and Digital Transformation", 6),
        ("MBA-TH", "MBA in Tourism and Hospitality Management", 6),
        ("MBA-EOG", "MBA in Energy, Oil and Gas Management", 6),
        ("MBA-EM", "MBA in Environmental Management", 6),
        ("MBA-WIF", "MBA Women in Finance", 6),
    ],
    HEALTH: [
        ("CERT-EN", "Certificate in Enrolled Nursing", 6),
        ("CERT-EM", "Certificate in Enrolled Midwifery", 6),
        ("DIP-NUR", "Diploma in Nursing (Direct Entry)", 6),
        ("DIP-NUR-X", "Diploma in Nursing (Extension)", 6),
        ("DIP-MID", "Diploma in Midwifery (Direct Entry)", 6),
        ("DIP-MID-X", "Diploma in Midwifery (Extension)", 6),
        ("BSC-PH", "Bachelor of Science in Public Health", 9),
        ("BSC-HP", "Bachelor of Science in Health Promotion", 9),
        ("PGD-PH", "Postgraduate Diploma in Public Health", 3),
        ("MPH", "Master of Public Health", 6),
    ],
    COMPUTING: [
        ("CERT-ICT", "Certificate in Information and Communication Technology", 6),
        ("CERT-CS", "Certificate in Computer Science", 6),
        ("DIP-CIS", "Diploma in Computing and Information Systems", 6),
        ("BSC-CS", "Bachelor of Science in Computer Science", 9),
        ("BSC-IT", "Bachelor of Science in Information Technology", 9),
        ("BSC-SE", "Bachelor of Science in Software Engineering", 9),
        ("BSC-AI", "Bachelor of Science in Artificial Intelligence", 9),
        ("BSC-DS", "Bachelor of Science in Data Science", 9),
        ("BSC-CY", "Bachelor of Science in Cyber Security", 9),
        ("BSC-NCC", "Bachelor of Science in Networking and Cloud Computing", 9),
        ("MSC-CS", "Master of Science in Computer Science", 6),
        ("MSC-AI", "Master of Science in Artificial Intelligence", 6),
        ("MSC-DS", "Master of Science in Data Science", 6),
        ("MSC-CY", "Master of Science in Cyber Security", 6),
        ("MSC-IST", "Master of Science in Information Systems and Technology", 6),
        ("MSC-ICT4D", "Master of Science in ICT for Development", 6),
        ("MSC-IOT", "Master of Science in Internet of Things", 6),
    ],
    DEVELOPMENT: [
        ("CERT-PA", "Certificate in Public Administration", 6),
        ("CERT-SW", "Certificate in Social Work and Social Administration", 6),
        ("CERT-JMC", "Certificate in Journalism and Mass Communication", 6),
        ("DIP-SW", "Diploma in Social Work and Social Administration", 6),
        ("DIP-JMC", "Diploma in Journalism and Mass Communication", 6),
        ("BA-DS", "Bachelor of Arts in Development Studies", 9),
        ("BA-IR", "Bachelor of Arts in International Relations", 9),
        ("BA-JMC", "Bachelor of Arts in Journalism and Mass Communication", 9),
        ("BA-ME", "Bachelor of Arts in Monitoring and Evaluation", 9),
        ("BA-PA", "Bachelor of Arts in Public Administration", 9),
        ("BA-SW", "Bachelor of Arts in Social Work and Social Administration", 9),
        ("BA-SCJ", "Bachelor of Arts in Security, Criminology and Social Justice", 9),
        ("MA-ID", "Master of Arts in International Development", 6),
        ("MA-IR", "Master of Arts in International Relations", 6),
        ("MA-CCS", "Master of Arts in Climate Change and Sustainability", 6),
    ],
    EDUCATION: [
        ("BED", "Bachelor of Education (Arts and Sciences)", 9),
    ],
}

FACULTIES = list(CATALOGUE)


def level_of(code):
    """Return the award level of a programme from its code."""
    prefix = code.split("-")[0]
    if prefix == "CERT":
        return "Certificate"
    if prefix == "DIP":
        return "Diploma"
    if prefix == "PGD":
        return "Postgraduate Diploma"
    if prefix in {"MBA", "EMBA", "MSC", "MA", "MPH"}:
        return "Master's"
    return "Bachelor's"


# Tuition per term in UGX, from the published ranges on niu.ac.ug/fee-structure (national students, 2026).
TUITION = {
    "Certificate": 600_000, "Diploma": 750_000, "Bachelor's": 1_300_000,
    "Postgraduate Diploma": 1_500_000, "Master's": 1_200_000,
}

# --- Course units (illustrative: NIU does not publish them) ---------------------------------------------------
# (code, title, credits, owning faculty, prerequisite code or None)

COURSES = [
    ("GEN1101", "Communication Skills", 3, EDUCATION, None),
    ("GEN1301", "Entrepreneurship and Innovation", 3, EDUCATION, None),
    ("CSC1101", "Introduction to Programming", 4, COMPUTING, None),
    ("CSC1102", "Discrete Mathematics", 4, COMPUTING, None),
    ("CSC1103", "Computer Organisation and Architecture", 4, COMPUTING, None),
    ("CSC1201", "Data Structures and Algorithms", 4, COMPUTING, "CSC1101"),
    ("CSC1202", "Database Systems", 4, COMPUTING, None),
    ("CSC1203", "Web Technologies", 4, COMPUTING, None),
    ("MTH1201", "Linear Algebra", 3, COMPUTING, None),
    ("CSC1301", "Object-Oriented Programming", 4, COMPUTING, "CSC1101"),
    ("CSC1302", "Operating Systems", 4, COMPUTING, None),
    ("CSC1303", "Networking Fundamentals", 4, COMPUTING, None),
    ("CSC2101", "Design and Analysis of Algorithms", 4, COMPUTING, "CSC1201"),
    ("CSC2102", "Software Engineering", 4, COMPUTING, None),
    ("CSC2103", "Mobile Application Development", 4, COMPUTING, "CSC1301"),
    ("STA2101", "Probability and Statistics", 3, COMPUTING, None),
    ("BUS1101", "Principles of Management", 4, BUSINESS, None),
    ("ACC1101", "Financial Accounting I", 4, BUSINESS, None),
    ("ECO1101", "Microeconomics", 4, BUSINESS, None),
    ("BUS1201", "Principles of Marketing", 4, BUSINESS, None),
    ("ACC1201", "Financial Accounting II", 4, BUSINESS, "ACC1101"),
    ("ECO1201", "Macroeconomics", 4, BUSINESS, None),
    ("BUS1202", "Business Mathematics", 3, BUSINESS, None),
    ("BUS1301", "Organisational Behaviour", 4, BUSINESS, None),
    ("BUS1302", "Business Law", 4, BUSINESS, None),
    ("ACC1301", "Cost Accounting", 4, BUSINESS, "ACC1201"),
    ("BUS2101", "Human Resource Management", 4, BUSINESS, None),
    ("BUS2102", "Operations Management", 4, BUSINESS, None),
    ("FIN2101", "Corporate Finance", 4, BUSINESS, None),
    ("BUS2103", "Business Research Methods", 3, BUSINESS, None),
    ("MBA7101", "Managerial Economics", 4, BUSINESS, None),
    ("MBA7102", "Accounting for Managers", 4, BUSINESS, None),
    ("MBA7103", "Organisational Leadership", 4, BUSINESS, None),
    ("MBA7104", "Business Research Methods (MBA)", 4, BUSINESS, None),
    ("PHS1101", "Introduction to Public Health", 4, HEALTH, None),
    ("PHS1102", "Human Anatomy and Physiology", 4, HEALTH, None),
    ("PHS1103", "Health Communication", 3, HEALTH, None),
    ("PHS1201", "Epidemiology I", 4, HEALTH, None),
    ("PHS1202", "Biostatistics I", 4, HEALTH, None),
    ("PHS1203", "Environmental Health", 4, HEALTH, None),
    ("PHS1204", "Human Nutrition", 3, HEALTH, None),
    ("PHS1301", "Community Health", 4, HEALTH, None),
    ("PHS1302", "Health Promotion", 4, HEALTH, None),
    ("PHS1303", "Primary Health Care", 4, HEALTH, None),
    ("PHS2101", "Epidemiology II", 4, HEALTH, "PHS1201"),
    ("PHS2102", "Health Systems and Policy", 4, HEALTH, None),
    ("PHS2103", "Reproductive Health", 4, HEALTH, None),
    ("PHS2104", "Research Methods in Health", 3, HEALTH, None),
    ("NUR1101", "Fundamentals of Nursing", 4, HEALTH, None),
    ("NUR1102", "Anatomy and Physiology for Nurses", 4, HEALTH, None),
    ("NUR1103", "Microbiology", 3, HEALTH, None),
    ("NUR1104", "Nursing Ethics and Professionalism", 3, HEALTH, None),
    ("DEV1101", "Introduction to Development Studies", 4, DEVELOPMENT, None),
    ("DEV1102", "Sociology of Development", 4, DEVELOPMENT, None),
    ("DEV1201", "Theories of Development", 4, DEVELOPMENT, None),
    ("DEV1202", "Gender and Development", 4, DEVELOPMENT, None),
    ("DEV1203", "Rural Development", 4, DEVELOPMENT, None),
    ("DEV1204", "Political Economy of Africa", 3, DEVELOPMENT, None),
    ("DEV1301", "Project Planning and Management", 4, DEVELOPMENT, None),
    ("DEV1302", "Monitoring and Evaluation", 4, DEVELOPMENT, None),
    ("DEV1303", "Population and Development", 4, DEVELOPMENT, None),
    ("DEV2101", "Development Policy Analysis", 4, DEVELOPMENT, None),
    ("DEV2102", "Climate Change and Development", 4, DEVELOPMENT, None),
    ("DEV2103", "NGO Management", 4, DEVELOPMENT, None),
    ("DEV2104", "Research Methods in Development", 3, DEVELOPMENT, None),
    ("EDU1101", "Foundations of Education", 4, EDUCATION, None),
    ("EDU1102", "Educational Psychology", 4, EDUCATION, None),
    ("EDU1103", "Curriculum Studies", 4, EDUCATION, None),
]

_CS = {
    (1, 1): ["CSC1101", "CSC1102", "CSC1103", "GEN1101"],
    (1, 2): ["CSC1201", "CSC1202", "CSC1203", "MTH1201"],
    (1, 3): ["CSC1301", "CSC1302", "CSC1303", "GEN1301"],
    (2, 1): ["CSC2101", "CSC2102", "CSC2103", "STA2101"],
}
CURRICULA = {
    "BSC-CS": _CS,
    "BSC-IT": _CS,
    "BSC-SE": _CS,
    "BBA": {
        (1, 1): ["BUS1101", "ACC1101", "ECO1101", "GEN1101"],
        (1, 2): ["BUS1201", "ACC1201", "ECO1201", "BUS1202"],
        (1, 3): ["BUS1301", "BUS1302", "ACC1301", "GEN1301"],
        (2, 1): ["BUS2101", "BUS2102", "FIN2101", "BUS2103"],
    },
    "BSC-PH": {
        (1, 1): ["PHS1101", "PHS1102", "PHS1103", "GEN1101"],
        (1, 2): ["PHS1201", "PHS1202", "PHS1203", "PHS1204"],
        (1, 3): ["PHS1301", "PHS1302", "PHS1303", "GEN1301"],
        (2, 1): ["PHS2101", "PHS2102", "PHS2103", "PHS2104"],
    },
    "BA-DS": {
        (1, 1): ["DEV1101", "DEV1102", "ECO1101", "GEN1101"],
        (1, 2): ["DEV1201", "DEV1202", "DEV1203", "DEV1204"],
        (1, 3): ["DEV1301", "DEV1302", "DEV1303", "GEN1301"],
        (2, 1): ["DEV2101", "DEV2102", "DEV2103", "DEV2104"],
    },
    "DIP-NUR": {(1, 1): ["NUR1101", "NUR1102", "NUR1103", "NUR1104"]},
    "BED": {(1, 1): ["EDU1101", "EDU1102", "EDU1103", "GEN1101"]},
    "MBA": {(1, 1): ["MBA7101", "MBA7102", "MBA7103", "MBA7104"]},
}

# --- People ----------------------------------------------------------------------------------------------------

STAFF = [
    # (email, first, last, role, faculty or None, position, title)
    ("chancellor@niu.test", "Sam", "Wanyama", "chancellor", None, "member", "Chancellor"),
    ("vc@niu.test", "Dr. Annet", "Kiggundu", "vice_chancellor", None, "head", "Vice Chancellor"),
    ("dvc.academic@niu.test", "Prof. Simon", "Mukwaya", "dvc_academic", None, "member",
     "Deputy Vice Chancellor, Academic Affairs"),
    ("dvc.finance@niu.test", "Dr. Janet", "Nakacwa", "dvc_finance_admin", None, "member",
     "Deputy Vice Chancellor, Finance and Administration"),
    ("secretary@niu.test", "Moses", "Bukenya", "university_secretary", None, "member", "University Secretary"),
    ("coordinator.computing@niu.test", "Lydia", "Ssemwogerere", "coordinator", COMPUTING, "member",
     "Programme Coordinator, Computing"),
    ("registrar@niu.test", "Grace", "Namubiru", "registrar", None, "member", "Academic Registrar"),
    ("finance@niu.test", "Felix", "Okello", "finance", None, "member", "Bursar"),
    ("dean.computing@niu.test", "Daniel", "Mugisha", "dean", COMPUTING, "head", "Dean, Computing and Technology"),
    ("dean.business@niu.test", "Ruth", "Achieng", "dean", BUSINESS, "head", "Dean, Business and Management"),
    ("dean.health@niu.test", "Christine", "Apio", "dean", HEALTH, "head",
     "Dean, Nursing, Midwifery and Health Sciences"),
    ("dean.development@niu.test", "Patrick", "Ssali", "dean", DEVELOPMENT, "head", "Dean, International Development"),
    ("dean.education@niu.test", "Harriet", "Namayanja", "dean", EDUCATION, "head",
     "Dean, Education and Social Sciences"),
]

DEANS = {faculty: email for email, _, _, role, faculty, _, _ in STAFF if role == "dean"}

LECTURERS = {
    # faculty: (email, first, last, staff number)
    COMPUTING: ("lecturer@niu.test", "Lydia", "Nakato", "NIU-S-001"),
    BUSINESS: ("lecturer.business@niu.test", "Andrew", "Byaruhanga", "NIU-S-002"),
    HEALTH: ("lecturer.health@niu.test", "Joyce", "Adongo", "NIU-S-003"),
    DEVELOPMENT: ("lecturer.development@niu.test", "Paul", "Ochieng", "NIU-S-004"),
    EDUCATION: ("lecturer.education@niu.test", "Rose", "Kabasinguzi", "NIU-S-005"),
}

# Continuing students entered in September 2025 and are in their second year; new students entered
# in September 2026. (email, first, last, programme, how much of this term's fees is paid)
CONTINUING = [
    ("student@niu.test", "Sarah", "Nansubuga", "BSC-CS", 0.6),
    ("brian.ssemakula@niu.test", "Brian", "Ssemakula", "BSC-CS", 0.3),  # below the 50% rule: cannot accept his courses
    ("joan.atim@niu.test", "Joan", "Atim", "BSC-CS", 1.0),
    ("isaac.kato@niu.test", "Isaac", "Kato", "BSC-IT", 1.0),
    ("peter.okot@niu.test", "Peter", "Okot", "BBA", 0.75),
    ("esther.nambi@niu.test", "Esther", "Nambi", "BBA", 1.0),
    ("mercy.akello@niu.test", "Mercy", "Akello", "BSC-PH", 0.5),
    ("samuel.wasswa@niu.test", "Samuel", "Wasswa", "BA-DS", 1.0),
]
NEW = [
    ("ivan.mukasa@niu.test", "Ivan", "Mukasa", "BSC-CS", 1.0),
    ("patricia.nalwoga@niu.test", "Patricia", "Nalwoga", "BSC-SE", 0.5),
    ("agnes.namata@niu.test", "Agnes", "Namata", "DIP-NUR", 1.0),
    ("ritah.auma@niu.test", "Ritah", "Auma", "DIP-NUR", 0.0),  # not paid yet: invoice only
    ("moses.tumusiime@niu.test", "Moses", "Tumusiime", "BED", 0.6),
    ("hellen.kyomuhendo@niu.test", "Hellen", "Kyomuhendo", "MBA", 1.0),
]
APPLICANTS = [
    ("Daphne", "Nabukenya", "daphne.nabukenya@niu.test", "BSC-AI"),
    ("Kenneth", "Opio", "kenneth.opio@niu.test", "BBA"),
    ("Sharon", "Kemigisha", "sharon.kemigisha@niu.test", "DIP-MID"),
    ("Arnold", "Mwesigwa", "arnold.mwesigwa@niu.test", "MPH"),
]

# The verification code printed on the sample transcript (anyone can check it at /verify).
SAMPLE_TRANSCRIPT_CODE = "NIUX2026DEMO"

ACCOUNTS = [
    {"role": "Student (BSc Computer Science, year 2)", "email": "student@niu.test"},
    {"role": "Student who has not cleared fees", "email": "brian.ssemakula@niu.test"},
    {"role": "Lecturer (Computing)", "email": "lecturer@niu.test"},
    {"role": "Programme Coordinator (Computing): module map, assigns courses", "email": "coordinator.computing@niu.test"},
    {"role": "Vice Chancellor", "email": "vc@niu.test"},
    {"role": "Dean (Computing): approves results", "email": "dean.computing@niu.test"},
    {"role": "Dean (Business)", "email": "dean.business@niu.test"},
    {"role": "Academic Registrar: admissions, results, documents", "email": "registrar@niu.test"},
    {"role": "Bursar (Finance)", "email": "finance@niu.test"},
    {"role": "University Administrator", "email": "admin@niu.test"},
]

# What NIU's administrator would answer in the setup wizard.
ANSWERS = {
    "address": {},
    "signin": {"method": "password"},
    "structure": {"template": "faculty", "top_units": FACULTIES},
    "calendar": {"term_system": "trimester", "year_label": "2026/2027", "first_term_start": "2026-09-28"},
    "grading": {"split": "40/60", "scale": "five_point"},
    "fees": {"require_clearance": True, "clearance_percent": 50},
    "approvals": {"level": "standard"},
}

PAST_TERMS = [  # 2025/2026: September, January, May
    ("2025/2026", 1, datetime.date(2025, 9, 29), datetime.date(2025, 12, 19)),
    ("2025/2026", 2, datetime.date(2026, 1, 12), datetime.date(2026, 4, 3)),
    ("2025/2026", 3, datetime.date(2026, 5, 4), datetime.date(2026, 7, 24)),
]
NEXT_TERM = ("2026/2027", 2, datetime.date(2027, 1, 11), datetime.date(2027, 4, 2))


# --- Building it -----------------------------------------------------------------------------------------------


class _Demo:
    """Holds what the steps create so later steps can use it."""

    def __init__(self):
        self.rng = random.Random(2026)  # the same marks on every run
        self.users = {}
        self.lecturers = {}
        self.faculty = {}
        self.programmes = {}
        self.courses = {}
        self.students = {}


def _user(email, first, last, role=None, unit=None, position="member", title=""):
    from access.models import Role, RoleAssignment
    from accounts.models import User

    user = User.objects.create_user(email=email, password=PASSWORD, first_name=first, last_name=last)
    if role:
        RoleAssignment.objects.create(
            user=user, role=Role.objects.get(code=role), unit=unit, position=position,
            title=title or Role.objects.get(code=role).name,
        )
    return user


def _catalogue(d):
    from academics.models import OrgUnit, Programme
    from courses.models import Course, Curriculum

    for unit in OrgUnit.objects.all():
        if unit.name in FACULTY_CODES:
            unit.code = FACULTY_CODES[unit.name]
            unit.save(update_fields=["code"])
        d.faculty[unit.name] = unit
    for faculty, programmes in CATALOGUE.items():
        for code, name, terms in programmes:
            d.programmes[code] = Programme.objects.create(
                unit=d.faculty[faculty], code=code, name=name, duration_semesters=terms, max_credits_per_semester=20,
            )
    for code, title, credits, faculty, _ in COURSES:
        d.courses[code] = Course.objects.create(code=code, title=title, credits=credits, unit=d.faculty[faculty])
    for code, _, _, _, prerequisite in COURSES:
        if prerequisite:
            d.courses[code].prerequisites.add(d.courses[prerequisite])
    for programme, terms in CURRICULA.items():
        for (year, term), codes in terms.items():
            for code in codes:
                Curriculum.objects.create(
                    programme=d.programmes[programme], course=d.courses[code], year_of_study=year,
                    semester_number=term, is_core=not code.startswith("GEN"), stage=(year - 1) * 3 + term,
                )


def _people(d):
    from academics.models import Staff

    # Every member of staff has a staff record, so the Staff page lists them by faculty (the
    # Registrar and the Bursar work for the whole university). Lecturers keep numbers 001-005.
    for number, (email, first, last, role, faculty, position, title) in enumerate(STAFF, start=len(LECTURERS) + 1):
        d.users[email] = _user(email, first, last, role, d.faculty.get(faculty), position, title)
        Staff.objects.create(
            user=d.users[email], staff_number=f"NIU-S-{number:03d}", unit=d.faculty.get(faculty), title=title,
        )
    for faculty, (email, first, last, number) in LECTURERS.items():
        user = _user(email, first, last, "lecturer", d.faculty[faculty], title="Lecturer")
        d.users[email] = user
        d.lecturers[faculty] = Staff.objects.create(
            user=user, staff_number=number, unit=d.faculty[faculty], title="Lecturer",
        )


def _terms():
    from academics.models import Semester

    current = Semester.objects.get(is_current=True)
    past = [
        Semester.objects.create(year_label=y, number=n, start_date=s, end_date=e, registration_open=False)
        for y, n, s, e in PAST_TERMS
    ]
    y, n, s, e = NEXT_TERM
    upcoming = Semester.objects.create(year_label=y, number=n, start_date=s, end_date=e, registration_open=False)
    return past, current, upcoming


def _fees(d, terms):
    from fees.models import FeeCategory, FeeStructure

    category = FeeCategory.objects.get(code="standard")
    for code, programme in d.programmes.items():
        for term in terms:
            FeeStructure.objects.create(
                programme=programme, semester=term, category=category, amount=TUITION[level_of(code)],
                description="Tuition per term (from the published range on niu.ac.ug/fee-structure)",
            )


def _offerings(d, terms):
    """Offer every course in every term it is taught, with its faculty's lecturer."""
    from courses.models import Offering
    from courses.services import add_slot

    offerings = {}
    for term_index, term in enumerate(terms):
        for code, _, _, faculty, _ in COURSES:
            offerings[(term_index, code)] = Offering.objects.create(
                course=d.courses[code], semester=term, lecturer=d.lecturers[faculty], capacity=300,
            )
    # The Computing coordinator is a lecturer too: she teaches two courses this term.
    from academics.models import Staff

    coordinator = Staff.objects.get(user=d.users["coordinator.computing@niu.test"])
    for code in ("CSC2102", "CSC2103"):
        Offering.objects.filter(pk=offerings[(len(terms) - 1, code)].pk).update(lecturer=coordinator)
    # A small weekly timetable for the current term's second-year Computing courses.
    current = len(terms) - 1
    for slot, code in enumerate(["CSC2101", "CSC2102", "CSC2103", "STA2101"]):
        add_slot(offerings[(current, code)], slot, datetime.time(9, 0), datetime.time(11, 0), f"Lab {slot + 1}")
    return offerings


def _student(d, email, first, last, programme, entry, number):
    from academics.models import Student
    from fees.models import FeeCategory

    user = _user(email, first, last)
    d.users[email] = user
    student = Student.objects.create(
        user=user, student_number=number, programme=d.programmes[programme], entry_semester=entry,
        fee_category=FeeCategory.objects.get(code="standard"), phone="+256 700 000 000",
    )
    d.students[email] = student
    return student


def _pay(student, term, share, reference):
    from fees.models import Payment
    from fees.services import issue_invoice, record_payment

    invoice = issue_invoice(student, term, due_date=term.start_date + datetime.timedelta(days=28))
    amount = (invoice.amount * Decimal(str(share))).quantize(Decimal("1"))
    if amount > 0:
        method = Payment.Method.MOBILE_MONEY if share < 1 else Payment.Method.BANK
        record_payment(invoice, amount, method, reference)
    return invoice


def _register(student, offerings, term_index, codes):
    from courses.services import register_student

    return [register_student(student, offerings[(term_index, code)], enforce_fees=False) for code in codes]


def _marks(d, registration, good):
    """Draft marks for ``registration``: stronger students score higher."""
    from results.services import record_marks

    coursework = d.rng.randint(26, 38) if good else d.rng.randint(20, 32)
    exam = d.rng.randint(34, 56) if good else d.rng.randint(30, 46)
    lecturer = registration.offering.lecturer.user
    return record_marks(registration, coursework, exam, lecturer)


def _approve(d, result, steps=2):
    """Submit ``result`` and let the Dean (then the Registrar) approve it."""
    from approvals.models import ApprovalRequest
    from approvals.services import decide
    from results.services import submit_result

    submit_result(result, result.registration.offering.lecturer.user)
    request = ApprovalRequest.objects.filter(payload__result=result.pk).latest("pk")
    faculty = result.registration.offering.course.unit.name
    dean = d.users[DEANS[faculty]]
    if steps >= 1:
        decide(request, dean, True, "")
    if steps >= 2:
        decide(request, d.users["registrar@niu.test"], True, "")


def _history(d, past, offerings):
    """Continuing students: three terms of paid fees and approved results (2025/2026)."""
    from academics.services import build_student_number

    for email, first, last, programme, _ in CONTINUING:
        student = _student(
            d, email, first, last, programme, past[0], build_student_number(d.programmes[programme], past[0])
        )
        student.year_of_study = 2  # entered September 2025: now in their second year
        student.save(update_fields=["year_of_study"])
        good = email in {"student@niu.test", "joan.atim@niu.test", "esther.nambi@niu.test", "isaac.kato@niu.test"}
        for index, term in enumerate(past):
            term.registration_open = True
            term.save(update_fields=["registration_open"])
            _pay(student, term, 1, f"NIU-{term.year_label[:4]}-T{term.number}-{student.pk:04d}")
            for registration in _register(student, offerings, index, CURRICULA[programme][(1, index + 1)]):
                _approve(d, _marks(d, registration, good))
            term.registration_open = False
            term.save(update_fields=["registration_open"])


def _current_term(d, current, offerings):
    """Fill the current term: fees part-paid, courses registered, results at every stage of approval."""
    from academics.services import build_student_number
    from courses.services import assign_courses
    from results.models import Result

    term_index = len(PAST_TERMS)
    for email, first, last, programme, _ in NEW:
        _student(d, email, first, last, programme, current, build_student_number(d.programmes[programme], current))
    for email, *_rest, programme, share in CONTINUING + NEW:
        student = d.students[email]
        _pay(student, current, share, f"NIU-2026-T1-{student.pk:04d}")
        year = 2 if student.entry_semester != current else 1
        codes = CURRICULA[student.programme.code][(year, 1)]
        if share < 0.5:
            # The coordinator has assigned the term's courses, but the 50% clearance rule stops the
            # student accepting them until they pay more (the Brian part of the demonstration).
            assign_courses(
                [offerings[(term_index, code)] for code in codes], [student], by=d.users["coordinator.computing@niu.test"]
            )
            continue
        _register(student, offerings, term_index, codes)

    # Results of second-year Computing students at different stages, for the approvals demonstration.
    computing = [d.students[e] for e in ("student@niu.test", "joan.atim@niu.test", "isaac.kato@niu.test")]
    for student in computing:
        registrations = {r.offering.course.code: r for r in student.registrations.filter(offering__semester=current)}
        _approve(d, _marks(d, registrations["STA2101"], True), steps=2)  # approved and published
        _approve(d, _marks(d, registrations["CSC2101"], True), steps=0)  # waiting for the Dean
        _marks(d, registrations["CSC2102"], True)  # draft: the lecturer can still change it
    business = d.students["esther.nambi@niu.test"].registrations.get(offering__course__code="BUS2101")
    _approve(d, _marks(d, business, True), steps=1)  # Dean approved; waiting for the Registrar
    assert Result.objects.filter(status=Result.Status.SUBMITTED).exists()


def _learning(d, current, offerings):
    from learning.models import Assignment, Resource
    from learning.services import submit_work

    offering = offerings[(len(PAST_TERMS), "CSC2102")]
    lecturer = d.users["lecturer@niu.test"]
    Resource.objects.create(
        offering=offering, title="Week 1: The software life cycle", kind="slides",
        url="https://example.org/csc2102/week1.pdf", posted_by=lecturer,
    )
    Resource.objects.create(
        offering=offering, title="Agile methods in small teams", kind="reading",
        url="https://example.org/csc2102/agile", posted_by=lecturer,
    )
    assignment = Assignment.objects.create(
        offering=offering, title="Group project proposal", max_score=20, created_by=lecturer,
        instructions="In groups of four, propose a system for a real client on campus. Two pages.",
        due_at=datetime.datetime(2027, 1, 15, 17, 0, tzinfo=datetime.UTC),
    )
    submit_work(assignment, d.students["joan.atim@niu.test"], url="https://example.org/joan/proposal.pdf")


def _services(d, upcoming):
    """Admissions waiting, help-desk tickets, a document request and a verifiable transcript."""
    from academics.models import Application
    from credentials.models import IssuedDocument
    from credentials.services import issue_document, request_document
    from fees.models import FeeCategory
    from support.services import open_ticket, staff_reply

    category = FeeCategory.objects.get(code="standard")
    for first, last, email, programme in APPLICANTS:
        Application.objects.create(
            first_name=first, last_name=last, email=email, phone="+256 700 000 000",
            programme=d.programmes[programme], entry_semester=upcoming, fee_category=category,
        )

    sarah = d.students["student@niu.test"]
    ticket = open_ticket(
        sarah, "fees", "Mobile money payment not showing",
        "I paid UGX 200,000 by MTN Mobile Money on Monday but my statement still shows the old balance.",
    )
    staff_reply(ticket, d.users["registrar@niu.test"],
                "Thank you, Sarah. The Bursar's office has your reference and will update the statement today.")
    open_ticket(d.students["mercy.akello@niu.test"], "registration", "Cannot add Research Methods in Health",
                "The system says I have not cleared fees, but I paid half. Please check.")
    request_document(sarah, "transcript", "download")
    transcript = issue_document(d.students["joan.atim@niu.test"], IssuedDocument.Kind.TRANSCRIPT,
                                d.users["registrar@niu.test"])
    transcript.code = SAMPLE_TRANSCRIPT_CODE
    transcript.save(update_fields=["code"])


def fill():
    """Configure NIU through the setup wizard, then build two terms' worth of university life."""
    from automation.models import AutomationRule
    from onboarding.services import finish, save_step

    for step, answers in ANSWERS.items():
        save_step(step, answers)
    finish()

    # Automation rules (auto-enrolment on payment) would act on the history we create; pause them meanwhile.
    active = list(AutomationRule.objects.filter(is_enabled=True).values_list("pk", flat=True))
    AutomationRule.objects.filter(pk__in=active).update(is_enabled=False)

    d = _Demo()
    _catalogue(d)
    _people(d)
    past, current, upcoming = _terms()
    _fees(d, [*past, current, upcoming])
    offerings = _offerings(d, [*past, current])
    _history(d, past, offerings)
    # Last year's notifications are old news: mark them read so this term's stand out.
    from django.utils import timezone

    from core.models import Notification

    Notification.objects.filter(read_at__isnull=True).update(read_at=timezone.now())
    _current_term(d, current, offerings)
    _learning(d, current, offerings)
    _services(d, upcoming)

    AutomationRule.objects.filter(pk__in=active).update(is_enabled=True)

    # NIU runs trimesters with rolling intake: the coordinator assigns courses and students accept.
    from core.settings_registry import set_setting

    set_setting("registration.mode", "assigned")
    # NIU's own admission rules, as in its provisional admission letter and acceptance form.
    set_setting("admissions.two_stage", True)
    set_setting("admissions.conditions", [
        "Fill, sign and submit the acceptance and registration form",
        "Submit certified copies of your A-level and O-level certificates",
        "Pay the deposit or the full fees for the term",
    ])
    set_setting("admissions.payment_options", [
        "Pay all the fees for the term at once (recommended)",
        "Pay a 10% deposit within one week, then the rest in instalments",
    ])
    set_setting("admissions.signatory", "Academic Registrar")
    set_setting("fees.payment_plans", [
        "instalments | 10% deposit within one week, then 3 monthly payments | 10 | 3 | 30",
    ])
