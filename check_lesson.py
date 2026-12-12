"""
check_lessons.py

Checks the code example of every lesson and prints the ones that are broken.
It only reads the database, it changes nothing.

  C and C++ : compiled and run, like the Run button does.
  Python    : only checked for syntax / indentation errors (not run, so
              lessons that use input() do not give false alarms).

Run it from the project folder (next to main.py), with MySQL running:

    python check_lessons.py
"""

import data_manager as dm
import code_runner


def check(lesson):
    """Returns an error message, or None when the example is fine."""
    code = lesson["code_example"] or ""
    if not code.strip():
        return None

    if lesson["language"] == "python":
        try:
            compile(code, lesson["title_en"], "exec")
        except SyntaxError as e:
            return f"{type(e).__name__}: {e.msg} (line {e.lineno})"
        return None

    if lesson["language"] in ("c", "cpp"):
        result = code_runner.run_code(lesson["language"], code)
        if not result["success"]:
            error = result["error"].strip()
            return error.splitlines()[0] if error else "(no message)"
    return None


def main():
    lessons = dm.get_lessons()
    bad = []
    for lesson in lessons:
        error = check(lesson)
        if error:
            bad.append((lesson, error))

    print(f"Checked {len(lessons)} lessons, {len(bad)} failed.\n")
    for lesson, error in bad:
        print(f"lesson_id {lesson['id']}  [{lesson['module']}]  {lesson['title_en']}")
        print(f"    {error[:150]}\n")


if __name__ == "__main__":
    main()