"""
progress_chart.py
Builds a matplotlib chart (embedded in Tkinter) showing lesson progress and XP
for the currently logged-in user.
"""

import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter, MaxNLocator


def build_progress_chart(parent_frame, data, user):
    """
    Creates a matplotlib figure with two subplots:
    1. Bar chart: completed vs remaining lessons
    2. Bar chart: quiz correct vs incorrect
    Embeds it into the given Tkinter frame and returns the canvas widget.
    """
    lessons = data["lessons"]

    total_lessons = len(lessons)
    completed = len(user["completed_lessons"])
    remaining = total_lessons - completed

    correct = sum(1 for v in user["quiz_scores"].values() if v == "correct")
    incorrect = sum(1 for v in user["quiz_scores"].values() if v == "incorrect")

    fig, axes = plt.subplots(1, 2, figsize=(7, 3.2))
    fig.patch.set_facecolor("#f5f5f5")

    axes[0].bar(["Completed", "Remaining"], [completed, remaining],
                color=["#27ae60", "#bdc3c7"])
    axes[0].set_title("Lesson Progress")
    axes[0].set_ylim(0, max(total_lessons, 1))

    axes[1].bar(["Correct", "Incorrect"], [correct, incorrect],
                color=["#2980b9", "#e74c3c"])
    axes[1].set_title("Quiz Results")
    axes[1].set_ylim(0, max(correct + incorrect, 1))

    fig.tight_layout()

    canvas = FigureCanvasTkAgg(fig, master=parent_frame)
    canvas.draw()
    return canvas.get_tk_widget()


# ---------------------------------------------------------------------------
# Admin view: all students at a glance
# ---------------------------------------------------------------------------
MODULE_NAMES = {"python": "Python", "c": "C", "cpp": "C++"}
MODULE_COLORS = {"python": "#3776ab", "c": "#27ae60", "cpp": "#8e44ad"}


def _pct(done, total):
    return (done / total * 100) if total else 0


def _embed(fig, parent_frame):
    canvas = FigureCanvasTkAgg(fig, master=parent_frame)
    canvas.draw()
    return canvas.get_tk_widget()


def _new_figure():
    """constrained layout re-fits the labels every time the window is resized,
    so long usernames and tick labels never get cut off."""
    fig = Figure(figsize=(10, 6), dpi=100, layout="constrained")
    fig.patch.set_facecolor("#f5f6fa")
    return fig, fig.add_subplot(111)


def build_student_progress_chart(parent_frame, students, max_students=25):
    """Horizontal grouped bars, one group per student: the % of lessons,
    quizzes and contest problems finished. Best students on top.

    Uses Figure directly (not pyplot) so the chart can be rebuilt every few
    seconds without leaking memory. Labels are English because matplotlib's
    default font cannot draw Bangla."""
    fig, ax = _new_figure()
    max_students = max(1, int(max_students))

    rows = []
    for s in students:
        lessons = _pct(s["lessons_done"], s["lessons_total"])
        quizzes = _pct(s["quizzes_correct"], s["quizzes_total"])
        contests = _pct(s["contests_solved"], s["contests_total"])
        rows.append((s["username"], lessons, quizzes, contests,
                     (lessons + quizzes + contests) / 3, s["xp"]))
    rows.sort(key=lambda r: (-r[4], -r[5], r[0].lower()))
    shown = rows[:max_students]

    ys = list(range(len(shown)))
    h = 0.26
    ax.barh([y - h for y in ys], [r[1] for r in shown], height=h, color="#27ae60", label="Lessons")
    ax.barh(ys, [r[2] for r in shown], height=h, color="#2980b9", label="Quizzes")
    ax.barh([y + h for y in ys], [r[3] for r in shown], height=h, color="#e67e22", label="Contests")
    ax.set_yticks(ys)
    ax.set_yticklabels([r[0] for r in shown], fontsize=10 if len(shown) <= 15 else 8)
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, pos: f"{x:.0f}%"))
    ax.grid(axis="x", alpha=0.3)
    ax.set_axisbelow(True)
    title = "Student progress (sorted by overall completion)"
    if len(rows) > max_students:
        title = f"Student progress (top {max_students} of {len(rows)})"
    ax.set_title(title, fontsize=13)
    ax.legend(loc="lower right", fontsize=9, framealpha=0.9)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    return _embed(fig, parent_frame)


def build_lesson_completion_chart(parent_frame, students, lesson_counts):
    """One bar per lesson: how many students finished it, grouped and coloured
    by module. Short bars show where students get stuck."""
    fig, ax = _new_figure()

    if not lesson_counts:
        ax.text(0.5, 0.5, "No lesson data", ha="center", va="center", transform=ax.transAxes)
        ax.set_axis_off()
        return _embed(fig, parent_frame)

    # one empty slot between modules so the groups are easy to tell apart
    xs, group_spans = [], {}
    x, previous = -1, None
    for d in lesson_counts:
        x += 1
        if previous is not None and d["module"] != previous:
            x += 1
        xs.append(x)
        previous = d["module"]
        lo, hi = group_spans.get(d["module"], (x, x))
        group_spans[d["module"]] = (min(lo, x), max(hi, x))

    values = [d["done"] for d in lesson_counts]
    bars = ax.bar(xs, values, color=[MODULE_COLORS.get(d["module"], "#7f8c8d") for d in lesson_counts],
                  width=0.75)
    ax.bar_label(bars, labels=[str(v) if v else "" for v in values], fontsize=8, padding=2)

    ax.set_ylim(0, max(len(students), 1) + 0.6)
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.set_ylabel("Students who finished it")
    ax.set_xticks(xs)
    # label the first lesson and every 5th one so the numbers never pile up
    ax.set_xticklabels([str(d["number"]) if d["number"] == 1 or d["number"] % 5 == 0 else ""
                        for d in lesson_counts], fontsize=9)
    ax.tick_params(axis="x", length=3)
    ax.grid(axis="y", alpha=0.3)
    ax.set_axisbelow(True)
    ax.set_title(f"Students who finished each lesson (out of {len(students)})", fontsize=13, pad=28)

    # module names above each group
    for module, (lo, hi) in group_spans.items():
        ax.text((lo + hi) / 2, 1.01, MODULE_NAMES.get(module, module), transform=ax.get_xaxis_transform(),
                ha="center", va="bottom", fontsize=11, fontweight="bold",
                color=MODULE_COLORS.get(module, "#555555"))

    xlabel = "Lesson number inside its module"
    untouched = sum(1 for d in lesson_counts if d["done"] == 0)
    low = min(lesson_counts, key=lambda d: d["done"])
    high = max(lesson_counts, key=lambda d: d["done"])
    if untouched > 1:
        xlabel += f"\n{untouched} lessons have no finishers yet"
    elif low["done"] < high["done"]:
        name = MODULE_NAMES.get(low["module"], low["module"])
        xlabel += f"\nFewest finishers: {name} #{low['number']} {low['title'][:32]} ({low['done']})"
    ax.set_xlabel(xlabel, fontsize=10)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    return _embed(fig, parent_frame)