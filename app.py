"""School Register: a Streamlit interface for the OOP student management system.

Run with:  streamlit run app.py
Data is stored in School_Data.json next to this file, in the same format as OOP.py.
"""

import json
from abc import ABC, abstractmethod
from dataclasses import dataclass
from html import escape
from pathlib import Path
from typing import Optional

import pandas as pd
import streamlit as st

DB_FILE = Path(__file__).with_name("School_Data.json")


# ----------------------------------------------------------------------------
# Data layer
# ----------------------------------------------------------------------------

@dataclass
class Result:
    ok: bool
    message: str


class SchoolDB:
    """Reads and writes the JSON file."""

    def __init__(self, path: Path):
        self.path = path

    def load(self) -> dict:
        data = {"Students": [], "Teachers": []}
        if self.path.exists():
            text = self.path.read_text(encoding="utf-8").strip()
            if text:
                data.update(json.loads(text))
        return data

    def save(self, data: dict) -> None:
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=4), encoding="utf-8")
        tmp.replace(self.path)


def as_number(value) -> Optional[float]:
    """Grades saved by the old CLI are strings like "85", so convert when possible."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number == number else None  # drops NaN


def average(grades: dict) -> Optional[float]:
    numbers = [n for n in map(as_number, grades.values()) if n is not None]
    return sum(numbers) / len(numbers) if numbers else None


def band(score: float):
    """Letter and CSS class for a score. Change the cut-offs to match your grading scale."""
    if score >= 90:
        return "A", "a"
    if score >= 80:
        return "B", "b"
    if score >= 70:
        return "C", "c"
    if score >= 60:
        return "D", "d"
    return "F", "f"


# ----------------------------------------------------------------------------
# Models (same structure as OOP.py, but methods take arguments instead of input())
# ----------------------------------------------------------------------------

class Person(ABC):
    collection = ""

    def __init__(self, db: SchoolDB):
        self.db = db

    @abstractmethod
    def get_roles(self) -> str:
        pass

    @abstractmethod
    def register(self, **fields) -> Result:
        pass

    @abstractmethod
    def show_details(self, identifier: str) -> Optional[dict]:
        pass

    @staticmethod
    def validate_email(email: str) -> bool:
        return "@" in email and "." in email

    def all(self) -> list:
        return self.db.load()[self.collection]

    def _problem(self, *required, email: str) -> Optional[str]:
        if not all(required):
            return "Fill in every field before saving."
        if not self.validate_email(email):
            return "That email needs an @ and a dot, like name@school.edu."
        return None


class Student(Person):
    collection = "Students"

    def get_roles(self) -> str:
        return "Student"

    def register(self, name, age, email, roll_no) -> Result:
        name, email, roll_no = name.strip(), email.strip(), roll_no.strip()
        problem = self._problem(name, email, roll_no, email=email)
        if problem:
            return Result(False, problem)

        data = self.db.load()
        if any(str(s["roll_no"]).lower() == roll_no.lower() for s in data["Students"]):
            return Result(False, f"Roll number {roll_no} is already registered.")

        data["Students"].append(
            {"name": name, "age": int(age), "email": email, "roll_no": roll_no, "grades": {}}
        )
        self.db.save(data)
        return Result(True, f"Registered {name} with roll number {roll_no}.")

    def add_grade(self, roll_no, subject, score) -> Result:
        subject = subject.strip()
        if not subject:
            return Result(False, "Enter a subject name.")
        if not 0 <= score <= 100:
            return Result(False, "Scores run from 0 to 100.")

        data = self.db.load()
        for student in data["Students"]:
            if student["roll_no"] == roll_no:
                grades = student.setdefault("grades", {})
                # "math" and "Math" are the same subject for one student
                key = next((k for k in grades if k.lower() == subject.lower()), subject)
                existed = key in grades
                grades[key] = int(score) if float(score).is_integer() else score
                self.db.save(data)
                verb = "Updated" if existed else "Saved"
                return Result(True, f"{verb} {key} for {student['name']}: {score:g}.")
        return Result(False, "That roll number is no longer in the register.")

    def show_details(self, roll_no) -> Optional[dict]:
        for student in self.all():
            if student["roll_no"] == roll_no:
                return {**student, "average": average(student.get("grades", {}))}
        return None


class Teacher(Person):
    collection = "Teachers"

    def get_roles(self) -> str:
        return "Teacher"

    def register(self, name, age, email, subject, emp_id) -> Result:
        name, email, subject, emp_id = name.strip(), email.strip(), subject.strip(), emp_id.strip()
        problem = self._problem(name, email, subject, emp_id, email=email)
        if problem:
            return Result(False, problem)

        data = self.db.load()
        if any(str(t["emp_id"]).lower() == emp_id.lower() for t in data["Teachers"]):
            return Result(False, f"Employee ID {emp_id} is already registered.")

        data["Teachers"].append(
            {"name": name, "age": int(age), "email": email, "subject": subject, "emp_id": emp_id}
        )
        self.db.save(data)
        return Result(True, f"Registered {name}, teaching {subject}.")

    def show_details(self, emp_id) -> Optional[dict]:
        for teacher in self.all():
            if teacher["emp_id"] == emp_id:
                return teacher
        return None


# ----------------------------------------------------------------------------
# Look and feel
# ----------------------------------------------------------------------------

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,700&family=IBM+Plex+Sans:wght@400;500;600&display=swap');

:root {
  --ink: #14213D; --paper: #F4F6FB; --pencil: #FCA311; --rule: #D3D9E8; --muted: #586179;
  --a: #1F7A57; --a-bg: #DDF1E8;
  --b: #2F5FA8; --b-bg: #DFE9F8;
  --c: #8A5A00; --c-bg: #FBEBC8;
  --d: #A3470A; --d-bg: #FBE0CC;
  --f: #A12A22; --f-bg: #F9DAD7;
}

.stApp, .stApp p, .stApp label, .stApp input, .stApp textarea, .stApp button,
[data-testid="stMarkdownContainer"] { font-family: 'IBM Plex Sans', sans-serif; }
.stApp { background: var(--paper); color: var(--ink); }
[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 2.4rem; max-width: 1100px; }

.stApp h2, .stApp h3, .page-head h1, .profile-name, .brand, .avg-big,
[data-testid="stMetricValue"] { font-family: 'Bricolage Grotesque', sans-serif; color: var(--ink); }
.stApp h3 { font-size: 1.25rem; font-weight: 700; }

/* Sidebar */
[data-testid="stSidebar"] { background: var(--ink); }
[data-testid="stSidebar"] * { color: #E6EAF4; }
.brand { font-size: 1.7rem; font-weight: 700; line-height: 1.1; color: #fff !important; }
.brand-sub { color: #AEB8D0 !important; font-size: .88rem; margin: .3rem 0 1.4rem; }
[data-testid="stSidebar"] [role="radiogroup"] { gap: .2rem; }
[data-testid="stSidebar"] [role="radiogroup"] label {
  width: 100%; padding: .55rem .8rem; border-radius: 6px; border-left: 3px solid transparent; cursor: pointer;
}
[data-testid="stSidebar"] [role="radiogroup"] label > div:first-child { display: none; }
[data-testid="stSidebar"] [role="radiogroup"] label:hover { background: rgba(255,255,255,.07); }
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
  background: rgba(255,255,255,.12); border-left-color: var(--pencil);
}
[data-testid="stSidebar"] [role="radiogroup"] label p { font-size: 1.02rem; font-weight: 500; }

/* Page header */
.page-head { border-bottom: 2px solid var(--ink); padding-bottom: .9rem; margin-bottom: 1.5rem; }
.page-head h1 { font-size: 2.5rem; font-weight: 700; line-height: 1.1; margin: 0; padding: 0; }
.page-head p { margin: .4rem 0 0; color: var(--muted); }

/* Totals row */
[data-testid="stMetric"] { border-top: 2px solid var(--ink); padding-top: .6rem; }
[data-testid="stMetricValue"] { font-weight: 700; font-size: 2.3rem; }
[data-testid="stMetricLabel"] p { color: var(--muted); font-weight: 500; }

/* Tabs, buttons, forms */
[data-baseweb="tab-highlight"] { background-color: var(--ink) !important; }
button[role="tab"] p { font-weight: 500; font-size: 1rem; }
button[role="tab"][aria-selected="true"] p { color: var(--ink); font-weight: 600; }
button[kind="primary"], button[kind="primaryFormSubmit"],
button[data-testid="stBaseButton-primary"], button[data-testid="stBaseButton-primaryFormSubmit"] {
  background: var(--ink); border: 1px solid var(--ink); color: #fff; border-radius: 6px; font-weight: 600; padding: .5rem 1.2rem;
}
button[kind="primary"]:hover, button[kind="primaryFormSubmit"]:hover,
button[data-testid="stBaseButton-primary"]:hover, button[data-testid="stBaseButton-primaryFormSubmit"]:hover {
  background: #263a66; border-color: #263a66; color: #fff;
}
[data-testid="stForm"] { background: #fff; border: 1px solid var(--rule); border-radius: 8px; padding: 1.4rem 1.4rem 1rem; }

/* Grade chips: the colour is the grade band */
.chips { display: flex; flex-wrap: wrap; gap: .6rem; margin-top: .6rem; }
.chip { display: flex; align-items: baseline; gap: .6rem; padding: .45rem .8rem; border-radius: 6px; border: 1px solid currentColor; }
.chip span { font-weight: 500; font-size: .95rem; }
.chip b { font-family: 'Bricolage Grotesque', sans-serif; font-size: 1.3rem; font-weight: 700; }
.chip i { font-style: normal; font-weight: 700; font-size: .8rem; }
.chip-a { color: var(--a); background: var(--a-bg); }
.chip-b { color: var(--b); background: var(--b-bg); }
.chip-c { color: var(--c); background: var(--c-bg); }
.chip-d { color: var(--d); background: var(--d-bg); }
.chip-f { color: var(--f); background: var(--f-bg); }
.chip-x { color: var(--muted); background: #E9ECF3; }

/* Profiles */
.profile-name { font-size: 1.9rem; font-weight: 700; margin: 0; line-height: 1.15; }
.facts { display: grid; grid-template-columns: max-content 1fr; gap: .45rem 1.4rem; margin: 1rem 0 0; }
.facts dt { color: var(--muted); }
.facts dd { margin: 0; word-break: break-word; }
.avg-label { color: var(--muted); font-weight: 500; }
.avg-big { font-size: 3.2rem; font-weight: 700; line-height: 1.05; }
.avg-note { color: var(--muted); font-size: .92rem; margin-bottom: 1rem; }
.muted { color: var(--muted); }
.empty { border: 1px dashed #9AA5C0; border-radius: 8px; padding: 1.2rem 1.4rem; color: var(--muted); }
.empty strong { color: var(--ink); }
</style>
"""


def header(title: str, sub: str) -> None:
    st.markdown(
        f'<div class="page-head"><h1>{escape(title)}</h1><p>{escape(sub)}</p></div>',
        unsafe_allow_html=True,
    )


def empty(title: str, hint: str) -> None:
    st.markdown(
        f'<div class="empty"><strong>{escape(title)}</strong><br>{escape(hint)}</div>',
        unsafe_allow_html=True,
    )


def flash(kind: str, message: str) -> None:
    st.session_state["flash"] = (kind, message)


def show_flash() -> None:
    item = st.session_state.pop("flash", None)
    if item:
        (st.success if item[0] == "success" else st.error)(item[1])


def show_table(df: pd.DataFrame, **kwargs) -> None:
    """Full-width table. Newer Streamlit uses width="stretch"; older uses use_container_width."""
    try:
        st.dataframe(df, width="stretch", hide_index=True, **kwargs)
    except Exception:
        st.dataframe(df, use_container_width=True, hide_index=True, **kwargs)


def chips_html(grades: dict) -> str:
    if not grades:
        return '<p class="muted">No grades recorded yet.</p>'
    parts = []
    for subject, value in grades.items():
        number = as_number(value)
        if number is None:
            parts.append(
                f'<div class="chip chip-x"><span>{escape(str(subject))}</span><b>{escape(str(value))}</b></div>'
            )
        else:
            letter, css = band(number)
            parts.append(
                f'<div class="chip chip-{css}"><span>{escape(str(subject))}</span>'
                f"<b>{number:g}</b><i>{letter}</i></div>"
            )
    return '<div class="chips">' + "".join(parts) + "</div>"


def matches(record: dict, query: str, keys) -> bool:
    return not query or any(query in str(record.get(k, "")).lower() for k in keys)


# ----------------------------------------------------------------------------
# Form callbacks (run before the page reruns, so they can clear the fields)
# ----------------------------------------------------------------------------

def submit_student() -> None:
    s = st.session_state
    result = Student(db).register(s["stu_name"], s["stu_age"], s["stu_email"], s["stu_roll"])
    flash("success" if result.ok else "error", result.message)
    if result.ok:
        s["stu_name"], s["stu_email"], s["stu_roll"], s["stu_age"] = "", "", "", 18


def submit_teacher() -> None:
    s = st.session_state
    result = Teacher(db).register(s["tch_name"], s["tch_age"], s["tch_email"], s["tch_subject"], s["tch_id"])
    flash("success" if result.ok else "error", result.message)
    if result.ok:
        s["tch_name"], s["tch_email"], s["tch_subject"], s["tch_id"], s["tch_age"] = "", "", "", "", 30


def submit_grade() -> None:
    s = st.session_state
    if not s.get("grade_roll"):
        flash("error", "Choose a student first.")
        return
    if s.get("grade_score") is None:
        flash("error", "Enter a score between 0 and 100.")
        return
    result = Student(db).add_grade(s["grade_roll"], s.get("grade_subject", ""), s["grade_score"])
    flash("success" if result.ok else "error", result.message)
    if result.ok:
        s["grade_subject"], s["grade_score"] = "", None


# ----------------------------------------------------------------------------
# Pages
# ----------------------------------------------------------------------------

def page_overview() -> None:
    header("Overview", "Who is registered and how the class is doing.")
    show_flash()
    students = Student(db).all()
    teachers = Teacher(db).all()

    subjects = {}  # lower-case name -> (display name, [scores])
    student_averages = []
    for s in students:
        grades = s.get("grades", {})
        avg = average(grades)
        if avg is not None:
            student_averages.append(avg)
        for subject, value in grades.items():
            number = as_number(value)
            if number is not None:
                subjects.setdefault(subject.strip().lower(), (subject.strip(), []))[1].append(number)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Students", len(students))
    c2.metric("Teachers", len(teachers))
    c3.metric("Subjects graded", len(subjects))
    c4.metric(
        "Class average",
        f"{sum(student_averages) / len(student_averages):.1f}" if student_averages else "–",
    )

    st.write("")
    if not students:
        empty("The register is empty.", "Open Students, then Register student, to add the first one.")
        return
    if not subjects:
        empty("No grades yet.", "Open Grades to record the first score. Charts appear here once you do.")
        return

    left, right = st.columns([1.2, 1], gap="large")
    with left:
        st.subheader("Average by subject")
        chart = pd.DataFrame(
            {"Average": [sum(v) / len(v) for _, v in subjects.values()]},
            index=[name for name, _ in subjects.values()],
        )
        st.bar_chart(chart, color="#14213D", height=320)
    with right:
        st.subheader("Top students")
        ranked = sorted(
            (s for s in students if average(s.get("grades", {})) is not None),
            key=lambda s: average(s["grades"]),
            reverse=True,
        )[:5]
        show_table(
            pd.DataFrame(
                [{"Name": s["name"], "Roll no": s["roll_no"], "Average": average(s["grades"])} for s in ranked]
            ),
            column_config={
                "Average": st.column_config.ProgressColumn("Average", min_value=0, max_value=100, format="%.1f")
            },
        )


def student_frame(rows) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "Roll no": s["roll_no"],
                "Name": s["name"],
                "Age": s.get("age"),
                "Email": s.get("email"),
                "Subjects": len(s.get("grades", {})),
                "Average": average(s.get("grades", {})),
            }
            for s in rows
        ]
    )


def render_student_profile(d: dict) -> None:
    grades = d.get("grades", {})
    avg = d["average"]
    count = sum(1 for v in grades.values() if as_number(v) is not None)
    left, right = st.columns([1, 1.5], gap="large")
    left.markdown(
        f'<p class="profile-name">{escape(str(d.get("name", "")))}</p>'
        '<dl class="facts">'
        f'<dt>Roll number</dt><dd>{escape(str(d.get("roll_no", "")))}</dd>'
        f'<dt>Age</dt><dd>{escape(str(d.get("age", "")))}</dd>'
        f'<dt>Email</dt><dd>{escape(str(d.get("email", "")))}</dd>'
        "</dl>",
        unsafe_allow_html=True,
    )
    if avg is None:
        big, note = "–", "Average appears after the first numeric grade."
    else:
        letter, _ = band(avg)
        plural = "subject" if count == 1 else "subjects"
        big, note = f"{avg:.1f}", f"Average across {count} {plural}, grade {letter}"
    right.markdown(
        f'<div class="avg-label">Average grade</div><div class="avg-big">{big}</div>'
        f'<div class="avg-note">{escape(note)}</div>' + chips_html(grades),
        unsafe_allow_html=True,
    )


def page_students() -> None:
    header("Students", "Look someone up, add a new student, or open a profile.")
    show_flash()
    rows = Student(db).all()
    directory, register, profile = st.tabs(["Directory", "Register student", "Profile"])

    with directory:
        if not rows:
            empty("No students yet.", "Use Register student to add the first one.")
        else:
            query = st.text_input(
                "Search students", placeholder="Search by name, roll number or email",
                label_visibility="collapsed", key="stu_search",
            ).strip().lower()
            shown = [s for s in rows if matches(s, query, ("name", "roll_no", "email"))]
            st.caption(f"Showing {len(shown)} of {len(rows)}")
            if shown:
                show_table(
                    student_frame(shown),
                    column_config={
                        "Average": st.column_config.ProgressColumn(
                            "Average", min_value=0, max_value=100, format="%.1f"
                        )
                    },
                )
            else:
                st.info("No student matches that search.")

    with register:
        with st.form("student_form"):
            a, b = st.columns(2)
            a.text_input("Full name", key="stu_name")
            b.number_input("Age", min_value=5, max_value=100, value=18, step=1, key="stu_age")
            a.text_input("Email", key="stu_email", placeholder="name@school.edu")
            b.text_input("Roll number", key="stu_roll")
            st.form_submit_button("Register student", type="primary", on_click=submit_student)

    with profile:
        if not rows:
            empty("No students yet.", "Register a student to see their profile here.")
        else:
            labels = {s["roll_no"]: f'{s["name"]} ({s["roll_no"]})' for s in rows}
            roll = st.selectbox(
                "Student", list(labels), index=None, format_func=labels.get,
                placeholder="Choose a student", key="stu_profile",
            )
            if roll:
                details = Student(db).show_details(roll)
                if details:
                    render_student_profile(details)


def page_teachers() -> None:
    header("Teachers", "Staff directory and registration.")
    show_flash()
    rows = Teacher(db).all()
    directory, register, profile = st.tabs(["Directory", "Register teacher", "Profile"])

    with directory:
        if not rows:
            empty("No teachers yet.", "Use Register teacher to add the first one.")
        else:
            query = st.text_input(
                "Search teachers", placeholder="Search by name, subject, employee ID or email",
                label_visibility="collapsed", key="tch_search",
            ).strip().lower()
            shown = [t for t in rows if matches(t, query, ("name", "subject", "emp_id", "email"))]
            st.caption(f"Showing {len(shown)} of {len(rows)}")
            if shown:
                show_table(
                    pd.DataFrame(
                        [
                            {
                                "Employee ID": t["emp_id"], "Name": t["name"], "Subject": t.get("subject"),
                                "Age": t.get("age"), "Email": t.get("email"),
                            }
                            for t in shown
                        ]
                    )
                )
            else:
                st.info("No teacher matches that search.")

    with register:
        with st.form("teacher_form"):
            a, b = st.columns(2)
            a.text_input("Full name", key="tch_name")
            b.number_input("Age", min_value=18, max_value=100, value=30, step=1, key="tch_age")
            a.text_input("Email", key="tch_email", placeholder="name@school.edu")
            b.text_input("Subject taught", key="tch_subject")
            a.text_input("Employee ID", key="tch_id")
            st.form_submit_button("Register teacher", type="primary", on_click=submit_teacher)

    with profile:
        if not rows:
            empty("No teachers yet.", "Register a teacher to see their profile here.")
        else:
            labels = {t["emp_id"]: f'{t["name"]} ({t["emp_id"]})' for t in rows}
            emp_id = st.selectbox(
                "Teacher", list(labels), index=None, format_func=labels.get,
                placeholder="Choose a teacher", key="tch_profile",
            )
            if emp_id:
                d = Teacher(db).show_details(emp_id)
                if d:
                    st.markdown(
                        f'<p class="profile-name">{escape(str(d.get("name", "")))}</p>'
                        '<dl class="facts">'
                        f'<dt>Employee ID</dt><dd>{escape(str(d.get("emp_id", "")))}</dd>'
                        f'<dt>Subject</dt><dd>{escape(str(d.get("subject", "")))}</dd>'
                        f'<dt>Age</dt><dd>{escape(str(d.get("age", "")))}</dd>'
                        f'<dt>Email</dt><dd>{escape(str(d.get("email", "")))}</dd>'
                        "</dl>",
                        unsafe_allow_html=True,
                    )


def page_grades() -> None:
    header("Grades", "Record a score. Saving a subject that already exists updates it.")
    show_flash()
    rows = Student(db).all()
    if not rows:
        empty("No students to grade yet.", "Register a student first, then come back here.")
        return

    labels = {s["roll_no"]: f'{s["name"]} ({s["roll_no"]})' for s in rows}
    form_col, view_col = st.columns([1, 1.3], gap="large")

    with form_col:
        st.selectbox(
            "Student", list(labels), index=None, format_func=labels.get,
            placeholder="Choose a student", key="grade_roll",
        )
        st.text_input("Subject", key="grade_subject", placeholder="e.g. Data structures")
        st.number_input(
            "Score out of 100", min_value=0.0, max_value=100.0, value=None, step=0.5,
            placeholder="0 to 100", key="grade_score",
        )
        st.button("Save grade", type="primary", on_click=submit_grade)

    with view_col:
        roll = st.session_state.get("grade_roll")
        if roll in labels:
            details = Student(db).show_details(roll)
            st.subheader(details["name"])
            avg = details["average"]
            if avg is not None:
                st.markdown(
                    f'<div class="avg-label">Average grade</div><div class="avg-big">{avg:.1f}</div>',
                    unsafe_allow_html=True,
                )
            st.markdown(chips_html(details.get("grades", {})), unsafe_allow_html=True)
        else:
            empty("Pick a student", "Their recorded grades show up here as you work.")


# ----------------------------------------------------------------------------
# App
# ----------------------------------------------------------------------------

st.set_page_config(page_title="School Register", page_icon="🎓", layout="wide")
st.markdown(CSS, unsafe_allow_html=True)

db = SchoolDB(DB_FILE)
try:
    db.load()
except (json.JSONDecodeError, OSError) as error:
    st.error(
        f"Could not read {DB_FILE.name}: {error}. Fix or rename the file and reload. "
        "Nothing was changed."
    )
    st.stop()

PAGES = {
    "Overview": page_overview,
    "Students": page_students,
    "Teachers": page_teachers,
    "Grades": page_grades,
}

with st.sidebar:
    st.markdown(
        '<div class="brand">School Register</div>'
        '<div class="brand-sub">Students, teachers and grades</div>',
        unsafe_allow_html=True,
    )
    page = st.radio("Navigate", list(PAGES), label_visibility="collapsed", key="nav")
    st.write("")
    st.caption(f"Saved in {DB_FILE.name}")

PAGES[page]()