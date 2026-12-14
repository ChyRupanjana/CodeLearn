"""
data_manager.py
Handles all reading and writing for lessons, quizzes, multi-user progress
and coding contests. Everything is stored in the MySQL database code_learn
(through db.py). No JSON files are used any more.
"""

import re
import difflib
import collections
from datetime import date, datetime, timedelta

from db import get_connection


# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------

def _query(sql, params=()):
    """Runs a SELECT and returns a list of dicts."""
    conn = get_connection()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(sql, params)
        return cur.fetchall()
    finally:
        conn.close()


def _execute(sql, params=()):
    """Runs one INSERT/UPDATE/DELETE and returns the last inserted id."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def _run_many(statements):
    """Runs several statements in one transaction.
    statements is a list of (sql, params) pairs."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        for sql, params in statements:
            cur.execute(sql, params)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Old JSON API kept only so existing calls in main.py do not crash.
# Data now lives in MySQL, so these do nothing useful.
# ---------------------------------------------------------------------------

def load_data():
    """Old code loaded data.json here. Now returns an empty dict."""
    return {}


def save_data(data):
    """Old code wrote data.json here. Every function now saves by itself."""
    return None


def save_contests(contests):
    """Old code wrote contests.json here. add_contest now saves to MySQL."""
    return None


# ---------------------------------------------------------------------------
# Lessons and quizzes
# ---------------------------------------------------------------------------

def _lesson_from_row(r):
    return {
        "id": r["lesson_id"],
        "module": r["module_id"],
        "title_en": r["title_en"],
        "title_bn": r["title_bn"],
        "content_en": r["content_en"],
        "content_bn": r["content_bn"],
        "code_example": r["code_example"],
        "language": r["language"],
    }


def get_lessons(data=None):
    rows = _query("SELECT * FROM lesson ORDER BY lesson_id")
    return [_lesson_from_row(r) for r in rows]


def get_lessons_by_module(data, module):
    rows = _query("SELECT * FROM lesson WHERE module_id = %s ORDER BY lesson_id", (module,))
    return [_lesson_from_row(r) for r in rows]


def get_lesson_by_id(data, lesson_id):
    rows = _query("SELECT * FROM lesson WHERE lesson_id = %s", (lesson_id,))
    return _lesson_from_row(rows[0]) if rows else None


def add_lesson(data, module, title_en, title_bn, content_en, content_bn, code_example, language):
    """Creates a new lesson (admin tool). New id = current max id + 1."""
    row = _query("SELECT COALESCE(MAX(lesson_id), 0) AS m FROM lesson")[0]
    new_id = row["m"] + 1
    _execute(
        "INSERT INTO lesson (lesson_id, module_id, title_en, title_bn, content_en, "
        "content_bn, code_example, language) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
        (new_id, module, title_en, title_bn, content_en, content_bn, code_example, language),
    )
    return {
        "id": new_id, "module": module, "title_en": title_en, "title_bn": title_bn,
        "content_en": content_en, "content_bn": content_bn,
        "code_example": code_example, "language": language,
    }


def get_quizzes_by_module(data, module):
    """Returns ALL quiz questions of a module, with their options in order."""
    quizzes = _query(
        "SELECT quiz_id, module_id, question_en, question_bn, answer "
        "FROM quiz WHERE module_id = %s ORDER BY quiz_id", (module,))
    options = _query(
        "SELECT o.quiz_id, o.option_text FROM quiz_option o "
        "JOIN quiz q ON q.quiz_id = o.quiz_id "
        "WHERE q.module_id = %s ORDER BY o.quiz_id, o.option_no", (module,))
    by_quiz = {}
    for o in options:
        by_quiz.setdefault(o["quiz_id"], []).append(o["option_text"])
    return [{
        "id": q["quiz_id"],
        "module": q["module_id"],
        "question_en": q["question_en"],
        "question_bn": q["question_bn"],
        "options": by_quiz.get(q["quiz_id"], []),
        "answer": q["answer"],
    } for q in quizzes]


def add_quiz(data, module, question_en, question_bn, options, answer):
    """Creates a new quiz question (admin tool). New id = current max id + 1.
    options is a list of option texts in display order; answer must be one of them.
    The question row and its options are saved in a single transaction."""
    if answer not in options:
        raise ValueError("answer must be one of the options")
    row = _query("SELECT COALESCE(MAX(quiz_id), 0) AS m FROM quiz")[0]
    new_id = row["m"] + 1
    statements = [(
        "INSERT INTO quiz (quiz_id, module_id, question_en, question_bn, answer) "
        "VALUES (%s, %s, %s, %s, %s)",
        (new_id, module, question_en, question_bn, answer),
    )]
    for number, text in enumerate(options, start=1):
        statements.append((
            "INSERT INTO quiz_option (quiz_id, option_no, option_text) VALUES (%s, %s, %s)",
            (new_id, number, text),
        ))
    _run_many(statements)
    return {
        "id": new_id, "module": module, "question_en": question_en,
        "question_bn": question_bn, "options": list(options), "answer": answer,
    }


# ---------------------------------------------------------------------------
# Users and progress
# ---------------------------------------------------------------------------

def get_user(data, username):
    """Returns the progress dict for a username, built from the database.
    Same shape as the old data["users"][username]."""
    rows = _query("SELECT * FROM users WHERE username = %s", (username,))
    if not rows:
        raise KeyError(username)
    u = rows[0]

    completed_lessons = [r["lesson_id"] for r in _query(
        "SELECT lesson_id FROM user_lesson WHERE username = %s ORDER BY lesson_id", (username,))]

    quiz_scores = {str(r["quiz_id"]): r["result"] for r in _query(
        "SELECT quiz_id, result FROM user_quiz WHERE username = %s", (username,))}

    solved = [r["problem_id"] for r in _query(
        "SELECT problem_id FROM user_problem WHERE username = %s", (username,))]

    starts = {r["contest_id"]: r["started_at"].isoformat() for r in _query(
        "SELECT contest_id, started_at FROM user_contest WHERE username = %s", (username,))}

    submissions = {}
    for r in _query(
        "SELECT p.contest_id, s.problem_id, s.submitted_at, s.passed, s.code, s.language "
        "FROM submission s JOIN problem p ON p.problem_id = s.problem_id "
        "WHERE s.username = %s ORDER BY s.submitted_at, s.submission_id", (username,)):
        submissions.setdefault(r["contest_id"], {}).setdefault(r["problem_id"], []).append({
            "timestamp": r["submitted_at"].isoformat(),
            "passed": bool(r["passed"]),
            "code": r["code"],
            "language": r["language"],
        })

    last = u["last_activity_date"]
    return {
        "email": u["email"] or "",
        "salt": u["salt"],
        "password_hash": u["password_hash"],
        "completed_lessons": completed_lessons,
        "quiz_scores": quiz_scores,
        "completed_contest_problems": solved,
        "contest_start_dates": starts,
        "contest_submissions": submissions,
        "xp": u["xp"],
        "streak": u["streak"],
        "last_activity_date": last.isoformat() if last else None,
    }
def user_exists(username):
    """True if this username is in the users table."""
    return bool(_query("SELECT 1 FROM users WHERE username = %s", (username,)))

def _award(username, xp_gain):
    """Adds XP and updates the streak (once per calendar day)."""
    row = _query("SELECT xp, streak, last_activity_date FROM users WHERE username = %s",
                 (username,))[0]
    today = date.today()
    last = row["last_activity_date"]
    streak = row["streak"]

    if last != today:
        if last is None:
            streak = 1
        else:
            gap = (today - last).days
            if gap == 1:
                streak += 1
            elif gap > 1:
                streak = 1
            else:
                streak = max(streak, 1)

    _execute(
        "UPDATE users SET xp = %s, streak = %s, last_activity_date = %s WHERE username = %s",
        (row["xp"] + xp_gain, streak, today, username),
    )


def mark_lesson_complete(data, username, lesson_id, xp_reward=20):
    """Marks a lesson complete for this user, awards XP, updates the streak."""
    done = _query("SELECT 1 FROM user_lesson WHERE username = %s AND lesson_id = %s",
                  (username, lesson_id))
    if not done:
        _execute("INSERT INTO user_lesson (username, lesson_id) VALUES (%s, %s)",
                 (username, lesson_id))
        _award(username, xp_reward)
    return get_user(data, username)


def record_quiz_score(data, username, quiz_id, correct, xp_reward=10):
    """Saves the quiz result for this user and awards XP if correct."""
    result = "correct" if correct else "incorrect"
    _execute(
        "INSERT INTO user_quiz (username, quiz_id, result) VALUES (%s, %s, %s) "
        "ON DUPLICATE KEY UPDATE result = VALUES(result)",
        (username, quiz_id, result),
    )
    if correct:
        _award(username, xp_reward)
    return get_user(data, username)


# ---------------------------------------------------------------------------
# Quiz sittings. One row in quiz_session per time a student opens a quiz.
# The admin views (v_module_progress, v_student_overview) read this table to
# show whether a student finished the whole quiz in one sitting.
# These three functions never stop the quiz if the database call fails.
# ---------------------------------------------------------------------------

def start_quiz_session(username, module, total_questions):
    """Called when a student opens a quiz. Returns the new session_id (or None)."""
    if not total_questions:
        return None
    try:
        return _execute(
            "INSERT INTO quiz_session (username, module_id, started_at, total_questions) "
            "VALUES (%s, %s, %s, %s)",
            (username, module, datetime.now(), total_questions),
        )
    except Exception:
        import traceback
        traceback.print_exc()
        return None


def update_quiz_session(session_id, answered, correct):
    """Called after every submitted answer with the running totals of this sitting."""
    if session_id is None:
        return
    try:
        _execute(
            "UPDATE quiz_session SET answered_questions = %s, correct_answers = %s "
            "WHERE session_id = %s",
            (answered, correct, session_id),
        )
    except Exception:
        import traceback
        traceback.print_exc()


def finish_quiz_session(session_id):
    """Called when the student presses Finish on the last question. The sitting
    counts as completed only if every question was answered."""
    if session_id is None:
        return
    try:
        _execute(
            "UPDATE quiz_session SET finished_at = %s, "
            "is_completed = IF(answered_questions >= total_questions, 1, 0) "
            "WHERE session_id = %s",
            (datetime.now(), session_id),
        )
    except Exception:
        import traceback
        traceback.print_exc()


def get_level(xp):
    """Simple level formula: every 100 XP is one level."""
    return xp // 100 + 1


def get_progress_percent(data, username):
    total = _query("SELECT COUNT(*) AS c FROM lesson")[0]["c"]
    done = _query("SELECT COUNT(*) AS c FROM user_lesson WHERE username = %s",
                  (username,))[0]["c"]
    if total == 0:
        return 0
    return round((done / total) * 100, 1)


# ---------------------------------------------------------------------------
# Community standings (shown on the My Progress page so a learner can see
# how they compare with everyone else). Only username, XP, level, streak and
# lesson counts are used. Emails are never exposed here.
# ---------------------------------------------------------------------------

def _build_standings(rows, username, total_lessons, top_n=5):
    """Pure ranking logic with no database access, so it is easy to test.
    rows: list of dicts with username, xp, streak, lessons_done.
    Returns None if the user is not in rows."""
    if not rows:
        return None
    ordered = sorted(rows, key=lambda r: (-r["xp"], -r["lessons_done"], r["username"].lower()))
    for r in ordered:
        # Same XP means same rank (1, 2, 2, 4 style).
        r["rank"] = 1 + sum(1 for o in ordered if o["xp"] > r["xp"])
        r["level"] = get_level(r["xp"])

    me = next((r for r in ordered if r["username"] == username), None)
    if me is None:
        return None

    total = len(ordered)
    idx = ordered.index(me)

    # The nearest learner who is ahead of this user, used for the nudge message.
    next_above = None
    for r in reversed(ordered[:idx]):
        if r["xp"] > me["xp"]:
            next_above = r
            break

    avg_lessons = sum(r["lessons_done"] for r in ordered) / total
    return {
        "total_users": total,
        "rank": me["rank"],
        "top_percent": max(1, -(-me["rank"] * 100 // total)),   # ceil without math
        "me": me,
        "top": ordered[:top_n],
        "next_above": next_above,
        "xp_to_pass": (next_above["xp"] - me["xp"] + 1) if next_above else 0,
        "avg_xp": round(sum(r["xp"] for r in ordered) / total),
        "avg_streak": round(sum(r["streak"] for r in ordered) / total, 1),
        "avg_lessons_pct": round(avg_lessons / total_lessons * 100, 1) if total_lessons else 0,
        "my_lessons_pct": round(me["lessons_done"] / total_lessons * 100, 1) if total_lessons else 0,
    }


def get_community_standings(username, top_n=5):
    """Rank, top learners and class averages for the My Progress page."""
    total_lessons = _query("SELECT COUNT(*) AS c FROM lesson")[0]["c"]
    lessons_by_user = {r["username"]: r["c"] for r in _query(
        "SELECT username, COUNT(*) AS c FROM user_lesson GROUP BY username")}
    rows = [{
        "username": u["username"],
        "xp": u["xp"],
        "streak": u["streak"],
        "lessons_done": lessons_by_user.get(u["username"], 0),
    } for u in _query("SELECT username, xp, streak FROM users")]
    return _build_standings(rows, username, total_lessons, top_n)


# ---------------------------------------------------------------------------
# Contest support. Contests, problems and test cases live in the contest,
# problem and test_case tables. Solved problems are tracked per user in
# user_problem.
# ---------------------------------------------------------------------------

def load_contests():
    """Returns the list of contest dicts (with problems and test cases)."""
    contests = _query("SELECT * FROM contest ORDER BY contest_id")
    problems = _query("SELECT * FROM problem ORDER BY problem_id")
    cases = _query("SELECT * FROM test_case ORDER BY problem_id, case_no")

    cases_by_problem = {}
    for c in cases:
        cases_by_problem.setdefault(c["problem_id"], []).append({
            "input": c["input"],
            "expected_output": c["expected_output"],
        })

    problems_by_contest = {}
    for p in problems:
        problems_by_contest.setdefault(p["contest_id"], []).append({
            "id": p["problem_id"],
            "difficulty": p["difficulty"],
            "title_en": p["title_en"],
            "title_bn": p["title_bn"],
            "description_en": p["description_en"],
            "description_bn": p["description_bn"],
            "xp_reward": p["xp_reward"],
            "test_cases": cases_by_problem.get(p["problem_id"], []),
        })

    order = {"easy": 0, "medium": 1, "hard": 2}
    result = []
    for c in contests:
        plist = problems_by_contest.get(c["contest_id"], [])
        plist.sort(key=lambda p: order.get(p["difficulty"], 9))
        result.append({
            "id": c["contest_id"],
            "module": c["module_id"],
            "unlock_after_lessons": c["unlock_after_lessons"],
            "title_en": c["title_en"],
            "title_bn": c["title_bn"],
            "problems": plist,
        })
    return result


MODULE_ID_PREFIX = {"python": "py", "c": "c", "cpp": "cpp"}
MODULE_NAME_EN = {"python": "Python", "c": "C", "cpp": "C++"}
MODULE_NAME_BN = {"python": "পাইথন", "c": "সি", "cpp": "সি++"}

# Topic choices offered in the "Add Contest" admin form, used both for
# labeling a problem and for auto-suggesting a topic-based contest title.
CONTEST_TOPICS = [
    ("Basic Math", "সাধারণ অংক"),
    ("Number Theory", "সংখ্যাতত্ত্ব"),
    ("Recursion", "রিকার্শন"),
    ("Strings", "স্ট্রিং"),
    ("Arrays", "অ্যারে"),
    ("Bit Manipulation", "বিট ম্যানিপুলেশন"),
    ("Other", "অন্যান্য"),
]


def suggest_contest_title(module, topics_en):
    """Given a module and a list of topic_en strings (one per problem),
    returns (title_en, title_bn) using the 1-2 most common topics."""
    topic_bn_map = dict(CONTEST_TOPICS)
    if not topics_en:
        return f"{MODULE_NAME_EN[module]} Contest", f"{MODULE_NAME_BN[module]} কনটেস্ট"

    counts = collections.Counter(topics_en)
    ranked = sorted(set(topics_en), key=lambda t: (-counts[t], topics_en.index(t)))
    top = ranked[:2] if len(ranked) > 1 else ranked[:1]
    top_bn = [topic_bn_map.get(t, t) for t in top]

    title_en = f"{MODULE_NAME_EN[module]}: {' & '.join(top)}"
    title_bn = f"{MODULE_NAME_BN[module]}: {' ও '.join(top_bn)}"
    return title_en, title_bn


def generate_contest_id(contests, module):
    existing = [c for c in contests if c["module"] == module]
    n = len(existing) + 1
    contest_id = f"{module}_contest_{n}"
    existing_ids = {c["id"] for c in contests}
    while contest_id in existing_ids:
        n += 1
        contest_id = f"{module}_contest_{n}"
    return contest_id, n


def generate_problem_id(module, contest_n, difficulty):
    prefix = MODULE_ID_PREFIX[module]
    return f"{prefix}_c{contest_n}_{difficulty}"


def add_contest(contests, module, unlock_after_lessons, title_en, title_bn, problems):
    """Creates a new contest (admin tool) with the given problems and saves
    it to MySQL. Ids are assigned here."""
    contest_id, n = generate_contest_id(contests, module)
    for p in problems:
        p["id"] = generate_problem_id(module, n, p["difficulty"])

    statements = [(
        "INSERT INTO contest (contest_id, module_id, unlock_after_lessons, title_en, title_bn) "
        "VALUES (%s, %s, %s, %s, %s)",
        (contest_id, module, unlock_after_lessons, title_en, title_bn),
    )]
    for p in problems:
        statements.append((
            "INSERT INTO problem (problem_id, contest_id, difficulty, title_en, title_bn, "
            "description_en, description_bn, xp_reward) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
            (p["id"], contest_id, p["difficulty"], p["title_en"], p["title_bn"],
             p["description_en"], p["description_bn"], p["xp_reward"]),
        ))
        for i, tc in enumerate(p.get("test_cases", []), start=1):
            statements.append((
                "INSERT INTO test_case (problem_id, case_no, `input`, expected_output) "
                "VALUES (%s, %s, %s, %s)",
                (p["id"], i, tc.get("input", ""), tc.get("expected_output", "")),
            ))
    _run_many(statements)

    contest = {
        "id": contest_id,
        "module": module,
        "unlock_after_lessons": unlock_after_lessons,
        "title_en": title_en,
        "title_bn": title_bn,
        "problems": problems,
    }
    contests.append(contest)
    return contest


def get_contests_by_module(contests, module):
    return [c for c in contests if c["module"] == module]


def get_contest_by_id(contests, contest_id):
    for c in contests:
        if c["id"] == contest_id:
            return c
    return None


def get_problem_by_id(contest, problem_id):
    for p in contest["problems"]:
        if p["id"] == problem_id:
            return p
    return None


def get_completed_lesson_count_in_module(data, username, module):
    """How many lessons this user has completed within one module.
    This count is what unlocks contests."""
    row = _query(
        "SELECT COUNT(*) AS c FROM user_lesson ul "
        "JOIN lesson l ON l.lesson_id = ul.lesson_id "
        "WHERE ul.username = %s AND l.module_id = %s", (username, module))[0]
    return row["c"]


def is_contest_unlocked(data, username, contest):
    done = get_completed_lesson_count_in_module(data, username, contest["module"])
    return done >= contest["unlock_after_lessons"]


def is_problem_solved(data, username, problem_id):
    return bool(_query(
        "SELECT 1 FROM user_problem WHERE username = %s AND problem_id = %s",
        (username, problem_id)))


def get_solved_count_in_contest(data, username, contest):
    return sum(1 for p in contest["problems"] if is_problem_solved(data, username, p["id"]))


def mark_problem_solved(data, username, problem_id, xp_reward):
    """Marks a contest problem solved. Only the first time gives XP."""
    if not is_problem_solved(data, username, problem_id):
        _execute("INSERT INTO user_problem (username, problem_id) VALUES (%s, %s)",
                 (username, problem_id))
        _award(username, xp_reward)
    return get_user(data, username)


# ---------------------------------------------------------------------------
# Contest submission deadline. Each user gets 7 days from the moment they
# first open a contest. Problems stay readable after the deadline, only new
# submissions are blocked.
# ---------------------------------------------------------------------------

CONTEST_DEADLINE_DAYS = 7


def start_contest_if_needed(data, username, contest_id):
    """Records the first time this user opens this contest.
    Calling it again does nothing, the start time never resets."""
    _execute(
        "INSERT IGNORE INTO user_contest (username, contest_id, started_at) VALUES (%s, %s, %s)",
        (username, contest_id, datetime.now()),
    )
    row = _query("SELECT started_at FROM user_contest WHERE username = %s AND contest_id = %s",
                 (username, contest_id))[0]
    return row["started_at"].isoformat()


def get_contest_time_status(data, username, contest_id):
    """
    Returns {"started": bool, "days_remaining": int or None, "expired": bool}
    """
    rows = _query("SELECT started_at FROM user_contest WHERE username = %s AND contest_id = %s",
                  (username, contest_id))
    if not rows:
        return {"started": False, "days_remaining": None, "expired": False}

    start_dt = rows[0]["started_at"]
    remaining = timedelta(days=CONTEST_DEADLINE_DAYS) - (datetime.now() - start_dt)

    if remaining.total_seconds() <= 0:
        return {"started": True, "days_remaining": 0, "expired": True}

    whole_days = remaining.days + (1 if remaining.seconds > 0 else 0)
    return {"started": True, "days_remaining": max(whole_days, 1), "expired": False}


# ---------------------------------------------------------------------------
# Contest leaderboard (ICPC style: rank by problems solved, tie-break by
# lowest penalty). Every submission attempt is stored in the submission table.
# ---------------------------------------------------------------------------

PENALTY_MINUTES_PER_WRONG_ATTEMPT = 20


def record_submission(data, username, contest_id, problem_id, passed, code="", language=""):
    """Logs one submission attempt (pass or fail) with a timestamp.
    The code and language are kept for the plagiarism checker."""
    _execute(
        "INSERT INTO submission (username, problem_id, submitted_at, passed, code, language) "
        "VALUES (%s, %s, %s, %s, %s, %s)",
        (username, problem_id, datetime.now(), 1 if passed else 0, code, language),
    )


def _stats_from_attempts(attempts, start_dt):
    """attempts is a list of {"timestamp": datetime, "passed": bool}, oldest first."""
    if not attempts:
        return {"attempted": False, "solved": False, "wrong_attempts": 0,
                "solve_time_minutes": None, "total_attempts": 0}

    wrong_before_solve = 0
    solve_time_minutes = None
    solved = False
    for a in attempts:
        if a["passed"]:
            solved = True
            if start_dt:
                solve_time_minutes = max(0, int((a["timestamp"] - start_dt).total_seconds() // 60))
            break
        wrong_before_solve += 1

    return {
        "attempted": True,
        "solved": solved,
        "wrong_attempts": wrong_before_solve if solved else len(attempts),
        "solve_time_minutes": solve_time_minutes,
        "total_attempts": len(attempts),
    }


def get_problem_stats(data, username, contest_id, problem_id):
    """Per-problem submission stats for one user in one contest."""
    rows = _query(
        "SELECT submitted_at, passed FROM submission "
        "WHERE username = %s AND problem_id = %s ORDER BY submitted_at, submission_id",
        (username, problem_id))
    attempts = [{"timestamp": r["submitted_at"], "passed": bool(r["passed"])} for r in rows]

    start = _query("SELECT started_at FROM user_contest WHERE username = %s AND contest_id = %s",
                   (username, contest_id))
    start_dt = start[0]["started_at"] if start else None
    return _stats_from_attempts(attempts, start_dt)


def get_contest_leaderboard(data, contest):
    """Leaderboard rows for everyone who has started this contest, sorted
    by score (high first), then penalty (low first). Each row:
        {"username", "score", "penalty", "problems": {problem_id: stats}}"""
    starts = {r["username"]: r["started_at"] for r in _query(
        "SELECT username, started_at FROM user_contest WHERE contest_id = %s", (contest["id"],))}
    if not starts:
        return []

    grouped = {}
    for r in _query(
        "SELECT s.username, s.problem_id, s.submitted_at, s.passed "
        "FROM submission s JOIN problem p ON p.problem_id = s.problem_id "
        "WHERE p.contest_id = %s ORDER BY s.submitted_at, s.submission_id", (contest["id"],)):
        grouped.setdefault(r["username"], {}).setdefault(r["problem_id"], []).append(
            {"timestamp": r["submitted_at"], "passed": bool(r["passed"])})

    rows = []
    for username, start_dt in starts.items():
        problems_stats = {}
        score = 0
        penalty = 0
        for problem in contest["problems"]:
            attempts = grouped.get(username, {}).get(problem["id"], [])
            stats = _stats_from_attempts(attempts, start_dt)
            problems_stats[problem["id"]] = stats
            if stats["solved"]:
                score += 1
                penalty += (stats["solve_time_minutes"] or 0) + \
                    PENALTY_MINUTES_PER_WRONG_ATTEMPT * stats["wrong_attempts"]
        rows.append({"username": username, "score": score, "penalty": penalty,
                     "problems": problems_stats})

    rows.sort(key=lambda r: (-r["score"], r["penalty"]))
    return rows


# ---------------------------------------------------------------------------
# Student management (admin only)
# ---------------------------------------------------------------------------

def get_all_students_summary(data, contests):
    """One summary dict per registered user."""
    total_lessons = _query("SELECT COUNT(*) AS c FROM lesson")[0]["c"]
    total_quizzes = _query("SELECT COUNT(*) AS c FROM quiz")[0]["c"]
    # Read this total from MySQL so newly added contest problems appear
    # without depending on a cached contest list.
    total_contest_problems = _query("SELECT COUNT(*) AS c FROM problem")[0]["c"]

    lessons_by_user = {r["username"]: r["c"] for r in _query(
        "SELECT username, COUNT(*) AS c FROM user_lesson GROUP BY username")}
    quizzes_by_user = {r["username"]: r["c"] for r in _query(
        "SELECT username, COUNT(*) AS c FROM user_quiz WHERE result = 'correct' GROUP BY username")}
    problems_by_user = {r["username"]: r["c"] for r in _query(
        "SELECT username, COUNT(*) AS c FROM user_problem GROUP BY username")}

    summaries = []
    for u in _query("SELECT username, email, xp, streak FROM users"):
        name = u["username"]
        lessons_done = lessons_by_user.get(name, 0)
        summaries.append({
            "username": name,
            "email": u["email"] or "",
            "xp": u["xp"],
            "level": get_level(u["xp"]),
            "streak": u["streak"],
            "lessons_done": lessons_done,
            "lessons_total": total_lessons,
            "quizzes_correct": quizzes_by_user.get(name, 0),
            "quizzes_total": total_quizzes,
            "contests_solved": problems_by_user.get(name, 0),
            "contests_total": total_contest_problems,
            "certificate_eligible": lessons_done >= total_lessons and total_lessons > 0,
        })

    summaries.sort(key=lambda s: s["username"].lower())
    return summaries


def get_student_progress_details(username):
    """Detailed lesson, quiz and contest progress for one student (admin view)."""
    users = _query(
        "SELECT username, email, xp, streak, last_activity_date "
        "FROM users WHERE username = %s", (username,))
    if not users:
        raise KeyError(username)

    user = users[0]
    lessons = _query(
        "SELECT l.lesson_id, l.module_id, l.title_en, l.title_bn, "
        "CASE WHEN ul.username IS NULL THEN 0 ELSE 1 END AS completed "
        "FROM lesson l LEFT JOIN user_lesson ul "
        "ON ul.lesson_id = l.lesson_id AND ul.username = %s "
        "ORDER BY FIELD(l.module_id, 'python', 'c', 'cpp'), l.lesson_id",
        (username,))

    quizzes = _query(
        "SELECT q.module_id, COUNT(DISTINCT q.quiz_id) AS total, "
        "COUNT(DISTINCT CASE WHEN uq.result = 'correct' THEN q.quiz_id END) AS correct, "
        "COUNT(DISTINCT CASE WHEN uq.result = 'incorrect' THEN q.quiz_id END) AS incorrect "
        "FROM quiz q LEFT JOIN user_quiz uq "
        "ON uq.quiz_id = q.quiz_id AND uq.username = %s "
        "GROUP BY q.module_id ORDER BY FIELD(q.module_id, 'python', 'c', 'cpp')",
        (username,))

    contests = _query(
        "SELECT c.contest_id, c.title_en, c.title_bn, c.module_id, "
        "COUNT(DISTINCT p.problem_id) AS total, "
        "COUNT(DISTINCT up.problem_id) AS solved "
        "FROM contest c LEFT JOIN problem p ON p.contest_id = c.contest_id "
        "LEFT JOIN user_problem up "
        "ON up.problem_id = p.problem_id AND up.username = %s "
        "GROUP BY c.contest_id, c.title_en, c.title_bn, c.module_id "
        "ORDER BY FIELD(c.module_id, 'python', 'c', 'cpp'), c.contest_id",
        (username,))

    total_lessons = len(lessons)
    completed_lessons = sum(int(row["completed"]) for row in lessons)
    total_quizzes = sum(int(row["total"]) for row in quizzes)
    correct_quizzes = sum(int(row["correct"]) for row in quizzes)
    total_problems = sum(int(row["total"]) for row in contests)
    solved_problems = sum(int(row["solved"]) for row in contests)

    return {
        "user": user,
        "lessons": lessons,
        "quizzes": quizzes,
        "contests": contests,
        "summary": {
            "lessons_done": completed_lessons,
            "lessons_total": total_lessons,
            "quizzes_correct": correct_quizzes,
            "quizzes_total": total_quizzes,
            "contests_solved": solved_problems,
            "contests_total": total_problems,
            "lesson_percent": round(completed_lessons / total_lessons * 100, 1) if total_lessons else 0,
        },
    }


_MODULE_ORDER = {"python": 0, "c": 1, "cpp": 2}


def _number_lesson_counts(rows):
    """Pure helper (no database): puts lessons in module order and numbers them
    inside their module (1, 2, 3 ...), the same way the lesson list does."""
    rows = sorted(rows, key=lambda r: (_MODULE_ORDER.get(r["module_id"], 99), r["lesson_id"]))
    counters = {}
    result = []
    for r in rows:
        counters[r["module_id"]] = counters.get(r["module_id"], 0) + 1
        result.append({
            "lesson_id": r["lesson_id"],
            "module": r["module_id"],
            "number": counters[r["module_id"]],
            "title": r["title_en"],
            "done": int(r["done"]),
        })
    return result


def get_lesson_completion_counts():
    """For the admin charts: every lesson with how many students finished it."""
    rows = _query(
        "SELECT l.lesson_id, l.module_id, l.title_en, COUNT(DISTINCT ul.username) AS done "
        "FROM lesson l LEFT JOIN user_lesson ul ON ul.lesson_id = l.lesson_id "
        "GROUP BY l.lesson_id, l.module_id, l.title_en")
    return _number_lesson_counts(rows)


_PROGRESS_TABLES = ["submission", "user_problem", "user_contest", "user_quiz",
                    "quiz_session", "user_lesson"]


def delete_student(data, username):
    """Permanently removes a student's account and all their progress."""
    if not _query("SELECT 1 FROM users WHERE username = %s", (username,)):
        return False
    statements = [(f"DELETE FROM {t} WHERE username = %s", (username,)) for t in _PROGRESS_TABLES]
    statements.append(("DELETE FROM app_session WHERE logged_in_user = %s", (username,)))
    statements.append(("DELETE FROM users WHERE username = %s", (username,)))
    _run_many(statements)
    return True


def set_student_xp(data, username, new_xp):
    """Admin override: sets a student's XP to a specific value."""
    _execute("UPDATE users SET xp = %s WHERE username = %s", (max(0, int(new_xp)), username))
    return get_user(data, username)


def reset_student_progress(data, username):
    """Wipes ALL learning progress of a student but keeps the account."""
    statements = [(f"DELETE FROM {t} WHERE username = %s", (username,)) for t in _PROGRESS_TABLES]
    statements.append((
        "UPDATE users SET xp = 0, streak = 0, last_activity_date = NULL WHERE username = %s",
        (username,)))
    _run_many(statements)
    return get_user(data, username)


# ---------------------------------------------------------------------------
# Plagiarism / code similarity checker (admin tool).
#
# Limitation: these are short, simple contest problems, so independent
# students often write genuinely similar code. A high score is a signal for
# the admin to review the two submissions, it is not proof of copying.
# ---------------------------------------------------------------------------

PLAGIARISM_MIN_CODE_LENGTH = 25
DEFAULT_PLAGIARISM_THRESHOLD = 75


def _normalize_code_for_similarity(code, language):
    """Strips comments, blank lines and extra whitespace before comparing."""
    if not code:
        return ""

    if language == "python":
        code = re.sub(r"#.*", "", code)
    else:
        code = re.sub(r"//.*", "", code)
        code = re.sub(r"/\*.*?\*/", "", code, flags=re.DOTALL)

    lines = [line.strip() for line in code.splitlines()]
    lines = [line for line in lines if line]
    return "\n".join(lines)


def get_first_passing_code(data, username, contest_id, problem_id):
    """Returns (code, language) of the first passing submission,
    or (None, None) if this user never solved the problem."""
    rows = _query(
        "SELECT code, language FROM submission "
        "WHERE username = %s AND problem_id = %s AND passed = 1 "
        "ORDER BY submitted_at, submission_id LIMIT 1", (username, problem_id))
    if rows:
        return rows[0]["code"], rows[0]["language"]
    return None, None


def compute_code_similarity(code_a, code_b, language="python"):
    """Returns a similarity percentage (0-100) between two code snippets."""
    norm_a = _normalize_code_for_similarity(code_a, language)
    norm_b = _normalize_code_for_similarity(code_b, language)
    if not norm_a or not norm_b:
        return 0.0
    ratio = difflib.SequenceMatcher(None, norm_a, norm_b).ratio()
    return round(ratio * 100, 1)


def get_plagiarism_pairs_for_problem(data, contest_id, problem, threshold=DEFAULT_PLAGIARISM_THRESHOLD):
    """Compares every pair of students who solved the problem and returns
    pairs at or above the threshold, highest similarity first.
    Each item: {user_a, user_b, similarity, language}."""
    submissions = {}
    for r in _query(
        "SELECT username, code, language FROM submission "
        "WHERE problem_id = %s AND passed = 1 ORDER BY submitted_at, submission_id",
        (problem["id"],)):
        if r["username"] in submissions:
            continue
        code = r["code"]
        if code and len(code.strip()) >= PLAGIARISM_MIN_CODE_LENGTH:
            submissions[r["username"]] = (code, r["language"] or "python")

    users = list(submissions.keys())
    pairs = []
    for i in range(len(users)):
        for j in range(i + 1, len(users)):
            u1, u2 = users[i], users[j]
            code1, lang1 = submissions[u1]
            code2, _ = submissions[u2]
            similarity = compute_code_similarity(code1, code2, lang1)
            if similarity >= threshold:
                pairs.append({
                    "user_a": u1, "user_b": u2,
                    "similarity": similarity, "language": lang1,
                })
    pairs.sort(key=lambda p: -p["similarity"])
    return pairs


def get_plagiarism_report(data, contests, threshold=DEFAULT_PLAGIARISM_THRESHOLD):
    """Scans every problem in every contest and returns only the groups
    that have at least one flagged pair."""
    report = []
    for contest in contests:
        for problem in contest["problems"]:
            pairs = get_plagiarism_pairs_for_problem(data, contest["id"], problem, threshold)
            if pairs:
                report.append({
                    "contest_id": contest["id"],
                    "contest_title_en": contest["title_en"],
                    "contest_title_bn": contest["title_bn"],
                    "problem_id": problem["id"],
                    "problem_title_en": problem["title_en"],
                    "problem_title_bn": problem["title_bn"],
                    "pairs": pairs,
                })
    return report