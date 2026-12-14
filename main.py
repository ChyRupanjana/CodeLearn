"""
main.py
Entry point for One Click Learn — a bilingual (Bangla/English) coding
learning app.

Tech stack: Python + Tkinter (GUI) + MySQL (storage, multi-user) + local
            subprocess execution for Python/C/C++/Java + matplotlib (progress
            chart) + reportlab (certificate PDF)

Run with:  python main.py
Requires:  pip install matplotlib reportlab mysql-connector-python
           (also needs gcc/g++ on PATH for C/C++, and a JDK for Java)
           XAMPP MySQL must be running with the code_learn database.

UI language: the whole interface (buttons, titles, messages) shows in ONLY
one language at a time — English or Bangla — controlled by the "Eng | বাংলা"
pill in the top-right corner of every screen. Lesson/quiz content (loaded
from the database) also switches with it.
"""

import os
import queue
import re
import socket
import sys
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk, messagebox
import threading
import time as _time

import data_manager as dm
import code_runner
import auth
import progress_chart
from certificate_generator import generate_certificate

BG_COLOR = "#f5f6fa"
ACCENT_COLOR = "#2c3e50"
BTN_COLOR = "#2980b9"

LANGUAGES = ["c", "cpp", "python"]

DEFAULT_SNIPPETS = {
    "python": 'print("Hello, World!")',
    "c": '#include <stdio.h>\n\nint main() {\n    printf("Hello, World!\\n");\n    return 0;\n}',
    "cpp": '#include <iostream>\nusing namespace std;\n\nint main() {\n    cout << "Hello, World!" << endl;\n    return 0;\n}',
    "java": 'public class Main {\n    public static void main(String[] args) {\n        System.out.println("Hello, World!");\n    }\n}',
}

# ---------------------------------------------------------------------------
# Central translation table. Every piece of static UI text lives here so the
# app can show ONLY English or ONLY Bangla at a time, never both together.
# ---------------------------------------------------------------------------
TEXTS = {
    # LoginScreen
    "app_name":            {"en": "One Click Learn", "bn": "One Click Learn"},
    "signin_tab":            {"en": "Sign In", "bn": "সাইন ইন"},
    "signup_tab":            {"en": "Sign Up", "bn": "সাইন আপ"},
    "signin_username_label": {"en": "Username or Email:", "bn": "ইউজারনেম বা ইমেইল:"},
    "signup_username_label": {"en": "Username:", "bn": "ইউজারনেম:"},
    "email_hint_label":     {"en": "Email (optional):", "bn": "ইমেইল (ঐচ্ছিক):"},
    "password_label":       {"en": "Password:", "bn": "পাসওয়ার্ড:"},
    "confirm_password_label": {"en": "Confirm Password:", "bn": "পাসওয়ার্ড নিশ্চিত করো:"},
    "remember_me":          {"en": "Remember Me for 30 days", "bn": "৩০ দিন মনে রাখো"},
    "login_btn":            {"en": "Sign In", "bn": "সাইন ইন করো"},
    "signup_btn":           {"en": "Create Account", "bn": "অ্যাকাউন্ট তৈরি করো"},
    "no_account_prompt":    {"en": "Don't have an account?  Sign Up", "bn": "অ্যাকাউন্ট নেই?  সাইন আপ করো"},
    "have_account_prompt":  {"en": "Already have an account?  Sign In", "bn": "আগে থেকেই অ্যাকাউন্ট আছে?  সাইন ইন করো"},
    "passwords_mismatch_msg": {"en": "Passwords do not match.", "bn": "পাসওয়ার্ড দুটো মিলছে না।"},
    "account_created_msg":  {"en": "Account created! Please sign in.", "bn": "অ্যাকাউন্ট তৈরি হয়েছে! এখন সাইন ইন করো।"},

    # HomeScreen
    "app_subtitle":  {"en": "Learn Coding in Bangla & English", "bn": "বাংলা ও ইংরেজিতে কোডিং শেখো"},
    "lessons_btn":   {"en": "📚 Lessons", "bn": "📚 পাঠসমূহ"},
    "playground_btn": {"en": "💻 Code Playground", "bn": "💻 কোড লেখো"},
    "progress_btn":  {"en": "📊 My Progress", "bn": "📊 অগ্রগতি"},
    "certificate_btn": {"en": "🎓 Get Certificate", "bn": "🎓 সার্টিফিকেট"},
    "logout_btn":    {"en": "Logout", "bn": "লগআউট"},
    "xp_label":      {"en": "XP", "bn": "এক্সপি"},
    "streak_label":  {"en": "Streak", "bn": "ধারাবাহিকতা"},
    "days_label":    {"en": "days", "bn": "দিন"},
    "level_label":   {"en": "Level", "bn": "লেভেল"},

    # Shared
    "back_btn": {"en": "← Back", "bn": "← ফিরে যাও"},
    "output_label": {"en": "Output:", "bn": "আউটপুট:"},
    "playground_input_label": {"en": "Input (what your program reads):", "bn": "ইনপুট (প্রোগ্রাম যা পড়বে):"},
    "output_cut_msg": {"en": "\n... (output was too long, the rest is cut)", "bn": "\n... (আউটপুট অনেক বড়, বাকিটা কাটা হয়েছে)"},
    "run_code_btn": {"en": "▶ Run Code", "bn": "▶ কোড চালাও"},

    # ModuleSelectScreen
    "choose_module_title": {"en": "Choose a Module", "bn": "মডিউল বেছে নাও"},
    "python_module":  {"en": "🐍 Python Module", "bn": "🐍 পাইথন মডিউল"},
    "c_module":       {"en": "🔵 C Module", "bn": "🔵 সি মডিউল"},
    "cpp_module":     {"en": "🔷 C++ Module", "bn": "🔷 সি++ মডিউল"},

    # LessonListScreen
    "lessons_title_suffix": {"en": "Lessons", "bn": "পাঠসমূহ"},
    "take_quiz_btn": {"en": "📝 Take Module Quiz", "bn": "📝 কুইজ দাও"},
    "search_placeholder": {"en": "Type a lesson name or number...", "bn": "পাঠের নাম বা নম্বর লিখুন..."},
    "search_label": {"en": "🔍 Search lessons", "bn": "🔍 পাঠ খুঁজুন"},
    "start_here_title": {"en": "⭐ Start here: the first 5 lessons", "bn": "⭐ এখান থেকে শুরু করুন: প্রথম ৫টি পাঠ"},
    "search_results_title": {"en": "Search results", "bn": "খোঁজার ফলাফল"},
    "search_hint_text": {"en": "Finished a lesson? Type the next lesson's number in the search box (for example 6) to find it.",
                         "bn": "একটি পাঠ শেষ করেছেন? পরের পাঠ খুঁজতে search box-এ তার নম্বর লিখুন (যেমন ৬)।"},
    "progress_text": {"en": "✅ {done} / {total} completed  ·  {left} left",
                      "bn": "✅ {total}টির মধ্যে {done}টি শেষ  ·  বাকি {left}টি"},
    "progress_all_done": {"en": "🎉 All {total} lessons completed", "bn": "🎉 সব {total}টি পাঠ শেষ"},
    "no_results_msg": {"en": "No lessons match your search.", "bn": "কোনো পাঠ পাওয়া যায়নি।"},
    "continue_btn": {"en": "▶ Continue: Lesson {n}, {title}", "bn": "▶ চালিয়ে যাও: পাঠ {n}, {title}"},
    "continue_start": {"en": "▶ Start: Lesson {n}, {title}", "bn": "▶ শুরু করো: পাঠ {n}, {title}"},
    "continue_all_done": {"en": "🎉 You finished every lesson in this module. Take the quiz or review any lesson below.",
                           "bn": "🎉 এই মডিউলের সব পাঠ শেষ! কুইজ দাও অথবা নিচ থেকে যেকোনো পাঠ আবার পড়ো।"},
    "filter_all": {"en": "All ({n})", "bn": "সব ({n})"},
    "filter_todo": {"en": "Not done ({n})", "bn": "বাকি ({n})"},
    "filter_done": {"en": "Done ({n})", "bn": "শেষ ({n})"},
    "next_badge": {"en": "NEXT", "bn": "পরের পাঠ"},
    "search_contests_placeholder": {"en": "🔍 Search contests by name or topic...", "bn": "🔍 নাম বা টপিক দিয়ে কনটেস্ট খুঁজুন..."},

    # LessonDetailScreen
    "code_editor_label": {"en": "Code Editor (type or edit code below):",
                           "bn": "কোড এডিটর (নিচে কোড লেখো বা এডিট করো):"},
    "complete_lesson_btn": {"en": "✔ Mark Lesson Complete", "bn": "✔ পাঠ সম্পন্ন করো"},
    "lesson_already_completed_btn": {"en": "✅ Completed", "bn": "✅ সম্পন্ন হয়েছে"},
    "great_job_title": {"en": "Great job!", "bn": "চমৎকার!"},
    "lesson_complete_msg": {"en": "Lesson marked complete. +20 XP", "bn": "পাঠ সম্পন্ন হয়েছে। +২০ এক্সপি"},

    # QuizScreen
    "quiz_title": {"en": "Quiz", "bn": "কুইজ"},
    "quit_quiz_btn": {"en": "✕ Quit Quiz", "bn": "✕ কুইজ ছাড়ো"},
    "question_progress": {"en": "Question {i} of {total}", "bn": "প্রশ্ন {i} এর {total}"},
    "no_quiz_msg": {"en": "No quiz available for this lesson yet.",
                     "bn": "এই পাঠের জন্য এখনো কোনো কুইজ নেই।"},
    "submit_answer_btn": {"en": "Submit Answer", "bn": "উত্তর জমা দাও"},
    "previous_btn": {"en": "← Previous", "bn": "← আগের"},
    "next_btn": {"en": "Next →", "bn": "পরের →"},
    "finish_btn": {"en": "Finish", "bn": "শেষ করো"},
    "quit_quiz_confirm_title": {"en": "Quit Quiz", "bn": "কুইজ ছাড়বে?"},
    "quit_quiz_confirm_msg": {"en": "Are you sure you want to quit? Your answered questions will still be saved.",
                               "bn": "তুমি কি নিশ্চিত কুইজ ছাড়তে চাও? তোমার উত্তর দেওয়া প্রশ্নগুলো সংরক্ষিত থাকবে।"},
    "no_answer_title": {"en": "No answer selected", "bn": "কোনো উত্তর বেছে নাওনি"},
    "no_answer_msg": {"en": "Please choose an option first.", "bn": "প্রথমে একটা অপশন বেছে নাও।"},
    "correct_feedback": {"en": "✅ Correct! +10 XP", "bn": "✅ সঠিক! +১০ এক্সপি"},
    "incorrect_feedback_prefix": {"en": "❌ Incorrect. Correct answer: ", "bn": "❌ ভুল উত্তর। সঠিক উত্তর: "},
    "quiz_finished_title": {"en": "Quiz Finished", "bn": "কুইজ শেষ"},
    "quiz_finished_msg": {"en": "You've reached the last question of this quiz!",
                           "bn": "তুমি এই কুইজের শেষ প্রশ্নে পৌঁছে গেছো!"},

    # ProgressScreen
    "progress_title": {"en": "My Progress", "bn": "অগ্রগতি"},
    "lessons_completed_label": {"en": "Lessons completed", "bn": "পাঠ সম্পন্ন হয়েছে"},

    # ProgressScreen: community panel
    "community_title": {"en": "Community", "bn": "কমিউনিটি"},
    "community_rank": {"en": "You are #{rank} of {total} learners",
                        "bn": "{total} জন শিক্ষার্থীর মধ্যে তুমি {rank} নম্বরে"},
    "community_top_pct": {"en": "Top {pct}%", "bn": "সেরা {pct}%"},
    "community_first": {"en": "You are in first place right now. Keep going to stay ahead!",
                         "bn": "এই মুহূর্তে তুমি এক নম্বরে! এগিয়ে থাকতে চালিয়ে যাও।"},
    "community_gap": {"en": "Only {gap} XP to pass {name}.",
                       "bn": "{name}-কে ছাড়িয়ে যেতে আর মাত্র {gap} এক্সপি দরকার।"},
    "community_alone": {"en": "You are the first learner here. Invite friends and start the race!",
                         "bn": "তুমিই প্রথম শিক্ষার্থী। বন্ধুদের ডেকে আনো, একসাথে প্রতিযোগিতা শুরু করো!"},
    "community_top_learners": {"en": "Top learners", "bn": "সেরা শিক্ষার্থীরা"},
    "community_vs_avg": {"en": "You vs average learner", "bn": "তুমি বনাম গড় শিক্ষার্থী"},
    "community_you": {"en": "you", "bn": "তুমি"},
    "community_avg": {"en": "avg", "bn": "গড়"},

    # CertificateScreen
    "certificate_title": {"en": "Certificate", "bn": "সার্টিফিকেট"},
    "cert_congrats_msg": {"en": "🎉 Congratulations! You've completed all lessons. Click below to generate your certificate.",
                           "bn": "🎉 অভিনন্দন! তুমি সব পাঠ সম্পন্ন করেছো। সার্টিফিকেট তৈরি করতে নিচে ক্লিক করো।"},
    "cert_incomplete_msg": {"en": "You have completed {done} of {total} lessons. Complete all lessons to unlock your certificate.",
                             "bn": "তুমি {total} টির মধ্যে {done} টি পাঠ সম্পন্ন করেছো। সার্টিফিকেট আনলক করতে সব পাঠ সম্পন্ন করো।"},
    "generate_cert_btn": {"en": "🎓 Generate Certificate", "bn": "🎓 সার্টিফিকেট তৈরি করো"},
    "saved_to_label": {"en": "Saved to: {path}", "bn": "সংরক্ষিত হয়েছে: {path}"},
    "cert_generated_title": {"en": "Certificate Generated", "bn": "সার্টিফিকেট তৈরি হয়েছে"},
    "cert_generated_msg": {"en": "Your certificate was saved at:\n{path}", "bn": "তোমার সার্টিফিকেট এখানে সংরক্ষিত হয়েছে:\n{path}"},

    # PlaygroundScreen
    "playground_title": {"en": "Code Playground", "bn": "কোড লেখো"},
    "language_field_label": {"en": "Language:", "bn": "ভাষা:"},
    "reset_btn": {"en": "↺ Reset to Sample", "bn": "↺ নমুনায় ফিরে যাও"},
    "running_code_msg": {"en": "Running {language} code...\n", "bn": "{language} কোড চলছে...\n"},
    "running_generic_msg": {"en": "Running code...\n", "bn": "কোড চলছে...\n"},
    "no_output_msg": {"en": "(no output)", "bn": "(কোনো আউটপুট নেই)"},
    "error_prefix": {"en": "Error:\n", "bn": "ত্রুটি:\n"},

    # ContestListScreen / ContestScreen / ProblemScreen
    "contests_btn": {"en": "🏆 Contests", "bn": "🏆 কনটেস্ট"},
    "contest_list_title": {"en": "Contests", "bn": "কনটেস্ট সমূহ"},
    "locked_label": {"en": "🔒 Locked — complete {n} more lesson(s) to unlock",
                      "bn": "🔒 লক করা আছে — আনলক করতে আরও {n}টা lesson শেষ করো"},
    "unlocked_label": {"en": "🔓 Unlocked", "bn": "🔓 আনলক হয়েছে"},
    "problems_solved_label": {"en": "Solved: {solved}/{total}", "bn": "সমাধান হয়েছে: {solved}/{total}"},
    "difficulty_easy": {"en": "Easy", "bn": "সহজ"},
    "difficulty_medium": {"en": "Medium", "bn": "মাঝারি"},
    "difficulty_hard": {"en": "Hard", "bn": "কঠিন"},
    "solved_mark": {"en": "✅ Solved", "bn": "✅ সমাধান হয়েছে"},
    "not_solved_mark": {"en": "⬜ Not solved", "bn": "⬜ সমাধান হয়নি"},
    "submit_btn": {"en": "Submit Solution", "bn": "সমাধান জমা দাও"},
    "test_case_label": {"en": "Test Case {n}", "bn": "টেস্ট কেস {n}"},
    "passed_label": {"en": "PASSED", "bn": "পাস"},
    "failed_label": {"en": "FAILED", "bn": "ফেইল"},
    "all_tests_passed_msg": {"en": "🎉 All test cases passed! Problem solved.",
                              "bn": "🎉 সব টেস্ট কেস পাস হয়েছে! সমস্যাটি সমাধান হয়েছে।"},
    "some_tests_failed_msg": {"en": "Some test cases failed. Try again!",
                               "bn": "কিছু টেস্ট কেস ফেইল করেছে। আবার চেষ্টা করো!"},
    "already_solved_msg": {"en": "Already solved earlier — resubmitting won't award extra XP.",
                            "bn": "আগেই সমাধান হয়েছিল — আবার জমা দিলে অতিরিক্ত এক্সপি পাবে না।"},
    "problem_solved_title": {"en": "Problem Solved!", "bn": "সমস্যা সমাধান হয়েছে!"},
    "problem_solved_msg": {"en": "Great work! +{xp} XP", "bn": "চমৎকার! +{xp} এক্সপি"},
    "input_label": {"en": "Input", "bn": "ইনপুট"},
    "expected_label": {"en": "Expected", "bn": "প্রত্যাশিত"},
    "your_output_label": {"en": "Your Output", "bn": "তোমার আউটপুট"},
    "locked_contest_msg": {"en": "This contest is still locked.", "bn": "এই কনটেস্টটি এখনো লক করা আছে।"},
    "contest_days_remaining": {"en": "⏳ {days} day(s) remaining to submit",
                                "bn": "⏳ সাবমিট করার জন্য আর {days} দিন বাকি"},
    "contest_expired_msg": {"en": "⛔ Submission deadline has passed (7 days). You can still read the problems, but can no longer submit.",
                             "bn": "⛔ সাবমিট করার সময়সীমা (৭ দিন) শেষ হয়ে গেছে। তুমি এখনো প্রবলেম পড়তে পারবে, কিন্তু সাবমিট করতে পারবে না।"},
    "contest_deadline_expired_short": {"en": "⛔ Deadline expired — read-only", "bn": "⛔ সময়সীমা শেষ — শুধু পড়া যাবে"},

    # LeaderboardScreen
    "leaderboard_btn": {"en": "🏆 Leaderboard", "bn": "🏆 লিডারবোর্ড"},
    "leaderboard_title": {"en": "Leaderboard", "bn": "লিডারবোর্ড"},
    "rank_col": {"en": "Rank", "bn": "র‍্যাংক"},
    "team_col": {"en": "Username", "bn": "ইউজারনেম"},
    "score_col": {"en": "Score", "bn": "স্কোর"},
    "penalty_col": {"en": "Penalty", "bn": "পেনাল্টি"},
    "no_submissions_msg": {"en": "No one has submitted to this contest yet.",
                            "bn": "এই কনটেস্টে এখনো কেউ সাবমিট করেনি।"},

    # Admin / Student Management
    "admin_login_link": {"en": "⚙ Admin Login", "bn": "⚙ অ্যাডমিন লগইন"},
    "admin_login_title": {"en": "Admin Login", "bn": "অ্যাডমিন লগইন"},
    "admin_password_label": {"en": "Admin Password:", "bn": "অ্যাডমিন পাসওয়ার্ড:"},
    "admin_login_btn": {"en": "Enter", "bn": "প্রবেশ করো"},
    "admin_wrong_password_msg": {"en": "Incorrect admin password.", "bn": "ভুল অ্যাডমিন পাসওয়ার্ড।"},
    "student_mgmt_title": {"en": "Student Management", "bn": "স্টুডেন্ট ম্যানেজমেন্ট"},
    "admin_logout_btn": {"en": "Exit Admin", "bn": "অ্যাডমিন থেকে বের হও"},
    "col_username": {"en": "Username", "bn": "ইউজারনেম"},
    "col_email": {"en": "Email", "bn": "ইমেইল"},
    "col_xp": {"en": "XP", "bn": "এক্সপি"},
    "col_level": {"en": "Level", "bn": "লেভেল"},
    "col_streak": {"en": "Streak", "bn": "ধারাবাহিকতা"},
    "col_lessons": {"en": "Lessons", "bn": "লেসন"},
    "col_quizzes": {"en": "Quizzes", "bn": "কুইজ"},
    "col_contests": {"en": "Contests", "bn": "কনটেস্ট"},
    "col_certificate": {"en": "Certificate", "bn": "সার্টিফিকেট"},
    "col_actions": {"en": "Actions", "bn": "একশন"},
    "col_view": {"en": "View", "bn": "দেখুন"},
    "cert_yes": {"en": "✅ Yes", "bn": "✅ হ্যাঁ"},
    "cert_no": {"en": "— No", "bn": "— না"},
    "edit_btn": {"en": "Edit", "bn": "এডিট"},
    "delete_btn": {"en": "Delete", "bn": "ডিলিট"},
    "confirm_delete_title": {"en": "Delete Student", "bn": "স্টুডেন্ট ডিলিট"},
    "confirm_delete_msg": {"en": "Permanently delete '{username}'? This cannot be undone.",
                            "bn": "'{username}' কে স্থায়ীভাবে ডিলিট করবে? এটা আর ফেরানো যাবে না।"},
    "edit_student_title": {"en": "Edit Student: {username}", "bn": "স্টুডেন্ট এডিট করো: {username}"},
    "xp_field_label": {"en": "XP:", "bn": "এক্সপি:"},
    "save_btn": {"en": "Save", "bn": "সেভ করো"},
    "cancel_btn": {"en": "Cancel", "bn": "বাতিল"},
    "reset_progress_btn": {"en": "Reset All Progress", "bn": "সব প্রোগ্রেস রিসেট করো"},
    "confirm_reset_title": {"en": "Reset Progress", "bn": "প্রোগ্রেস রিসেট"},
    "confirm_reset_msg": {"en": "This clears all lessons, quizzes, and contest progress for '{username}' (XP resets to 0). Continue?",
                           "bn": "এতে '{username}' এর সব লেসন, কুইজ, আর কনটেস্ট প্রোগ্রেস মুছে যাবে (এক্সপি ০ হয়ে যাবে)। এগিয়ে যাবে?"},
    "view_table_btn": {"en": "📋 Table", "bn": "📋 টেবিল"},
    "view_students_btn": {"en": "📊 Student progress", "bn": "📊 স্টুডেন্টদের অগ্রগতি"},
    "view_lessons_btn": {"en": "📚 Lesson completion", "bn": "📚 পাঠ সম্পন্নের হার"},
    "refresh_btn": {"en": "🔄 Refresh", "bn": "🔄 রিফ্রেশ"},
    "updated_at": {"en": "Updated {time}  ·  auto-refreshes every 10 s",
                    "bn": "হালনাগাদ: {time}  ·  প্রতি ১০ সেকেন্ডে নিজে থেকে রিফ্রেশ হয়"},
    "refresh_error": {"en": "Refresh failed. Check the MySQL connection.",
                      "bn": "রিফ্রেশ করা যায়নি। MySQL connection পরীক্ষা করুন।"},
    "no_students_msg": {"en": "No students have registered yet.", "bn": "এখনো কোনো স্টুডেন্ট রেজিস্টার করেনি।"},
    "invalid_xp_msg": {"en": "Please enter a valid non-negative number for XP.",
                        "bn": "এক্সপির জন্য একটা সঠিক অ-ঋণাত্মক সংখ্যা দাও।"},

    # PlagiarismCheckScreen
    "plagiarism_check_btn": {"en": "🕵 Plagiarism Checker", "bn": "🕵 প্লেজিয়ারিজম চেকার"},
    "plagiarism_title": {"en": "Code Similarity Checker", "bn": "কোড সিমিলারিটি চেকার"},
    "plagiarism_disclaimer": {
        "en": "These are short beginner problems, so similar code can happen by "
              "chance. Treat matches below as a signal to review manually — "
              "not proof of copying.",
        "bn": "এগুলো ছোট বিগিনার প্রবলেম, তাই কাকতালীয়ভাবেও কোড মিলে যেতে পারে। "
              "নিচের মিলগুলোকে নিজে চেক করার ইঙ্গিত হিসেবে নাও — কপি করার প্রমাণ হিসেবে না।"},
    "threshold_label": {"en": "Minimum similarity:", "bn": "সর্বনিম্ন সিমিলারিটি:"},
    "scan_btn": {"en": "🔍 Scan All Contests", "bn": "🔍 সব কনটেস্ট স্ক্যান করো"},
    "scanning_msg": {"en": "Scanning submissions...", "bn": "সাবমিশন স্ক্যান করা হচ্ছে..."},
    "no_matches_msg": {"en": "No matches found at or above this threshold.",
                        "bn": "এই থ্রেশহোল্ডে বা তার উপরে কোনো মিল পাওয়া যায়নি।"},
    "col_problem": {"en": "Problem", "bn": "প্রবলেম"},
    "col_student_a": {"en": "Student A", "bn": "স্টুডেন্ট A"},
    "col_student_b": {"en": "Student B", "bn": "স্টুডেন্ট B"},
    "col_similarity": {"en": "Similarity", "bn": "সিমিলারিটি"},
    "view_code_btn": {"en": "View Code", "bn": "কোড দেখো"},
    "code_compare_title": {"en": "Compare: {a} vs {b}", "bn": "তুলনা: {a} বনাম {b}"},

    # AddContentScreen
    "add_content_btn": {"en": "➕ Add Content", "bn": "➕ কনটেন্ট যোগ করো"},
    "add_content_title": {"en": "Add New Content", "bn": "নতুন কনটেন্ট যোগ করো"},
    "tab_add_lesson": {"en": "📘 Add Lesson", "bn": "📘 পাঠ যোগ করো"},
    "tab_add_contest": {"en": "🏆 Add Contest", "bn": "🏆 কনটেস্ট যোগ করো"},
    "tab_add_quiz": {"en": "📝 Add Quiz", "bn": "📝 কুইজ যোগ করো"},

    "field_module": {"en": "Module", "bn": "মডিউল"},
    "field_title_en": {"en": "Title (English)", "bn": "শিরোনাম (ইংরেজি)"},
    "field_title_bn": {"en": "Title (Bangla)", "bn": "শিরোনাম (বাংলা)"},
    "field_content_en": {"en": "Content (English)", "bn": "বিষয়বস্তু (ইংরেজি)"},
    "field_content_bn": {"en": "Content (Bangla)", "bn": "বিষয়বস্তু (বাংলা)"},
    "field_code_example": {"en": "Code Example", "bn": "কোড উদাহরণ"},
    "field_language": {"en": "Language", "bn": "ভাষা"},
    "save_lesson_btn": {"en": "💾 Save Lesson", "bn": "💾 পাঠ সংরক্ষণ করো"},
    "lesson_saved_msg": {"en": "Lesson added successfully!", "bn": "পাঠ সফলভাবে যোগ হয়েছে!"},
    "fill_all_fields_msg": {"en": "Please fill in all fields.", "bn": "সব ঘর পূরণ করো।"},

    "field_question_en": {"en": "Question (English)", "bn": "প্রশ্ন (ইংরেজি)"},
    "field_question_bn": {"en": "Question (Bangla)", "bn": "প্রশ্ন (বাংলা)"},
    "field_options_label": {"en": "Options (tick the correct one)",
                             "bn": "অপশন (সঠিকটা টিক দাও)"},
    "field_option_n": {"en": "Option {n}", "bn": "অপশন {n}"},
    "save_quiz_btn": {"en": "💾 Save Quiz", "bn": "💾 কুইজ সংরক্ষণ করো"},
    "quiz_saved_msg": {"en": "Quiz question added successfully!",
                        "bn": "কুইজের প্রশ্ন সফলভাবে যোগ হয়েছে!"},
    "need_two_options_msg": {"en": "Fill in at least two options.",
                              "bn": "অন্তত দুটো অপশন পূরণ করো।"},
    "need_correct_option_msg": {"en": "The option you ticked as correct is empty. Pick a filled option.",
                                 "bn": "যে অপশনটা সঠিক হিসেবে টিক দিয়েছ সেটা ফাঁকা। একটা পূরণ করা অপশন বেছে নাও।"},
    "duplicate_options_msg": {"en": "Two options have the same text. Make each option different.",
                               "bn": "দুটো অপশনের লেখা একই। প্রতিটা অপশন আলাদা রাখো।"},

    "field_unlock_after": {"en": "Unlock after N lessons", "bn": "কতগুলো পাঠের পরে আনলক হবে"},
    "problems_added_label": {"en": "Problems added: {n}", "bn": "যোগ করা প্রবলেম: {n}"},
    "add_problem_btn": {"en": "➕ Add Problem", "bn": "➕ প্রবলেম যোগ করো"},
    "remove_problem_btn": {"en": "✕ Remove", "bn": "✕ বাদ দাও"},
    "save_contest_btn": {"en": "💾 Save Contest", "bn": "💾 কনটেস্ট সংরক্ষণ করো"},
    "contest_saved_msg": {"en": "Contest added successfully!", "bn": "কনটেস্ট সফলভাবে যোগ হয়েছে!"},
    "need_one_problem_msg": {"en": "Add at least one problem before saving.",
                              "bn": "সংরক্ষণ করার আগে অন্তত একটা প্রবলেম যোগ করো।"},

    "add_problem_title": {"en": "Add Problem", "bn": "প্রবলেম যোগ করো"},
    "field_difficulty": {"en": "Difficulty", "bn": "কঠিনতা"},
    "field_topic": {"en": "Topic", "bn": "টপিক"},
    "field_description_en": {"en": "Description (English)", "bn": "বর্ণনা (ইংরেজি)"},
    "field_description_bn": {"en": "Description (Bangla)", "bn": "বর্ণনা (বাংলা)"},
    "field_xp_reward": {"en": "XP Reward", "bn": "এক্সপি পুরস্কার"},
    "test_cases_label": {"en": "Test Cases (input → expected output)",
                          "bn": "টেস্ট কেস (ইনপুট → প্রত্যাশিত আউটপুট)"},
    "add_test_case_btn": {"en": "➕ Add Test Case", "bn": "➕ টেস্ট কেস যোগ করো"},
    "field_input": {"en": "Input", "bn": "ইনপুট"},
    "field_expected_output": {"en": "Expected Output", "bn": "প্রত্যাশিত আউটপুট"},
    "save_problem_btn": {"en": "Save Problem", "bn": "প্রবলেম সংরক্ষণ করো"},
    "need_one_test_case_msg": {"en": "Add at least one test case.", "bn": "অন্তত একটা টেস্ট কেস যোগ করো।"},
    "cancel_btn": {"en": "Cancel", "bn": "বাতিল"},
}


def tr(app, key, **kwargs):
    """Look up a translated string for the app's current language and
    format it with any given keyword arguments."""
    text = TEXTS[key][app.language]
    return text.format(**kwargs) if kwargs else text


_BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


def num(app, value):
    """A number as text. In Bangla mode the digits are written as ০১২৩৪৫৬৭৮৯."""
    text = str(value)
    return text.translate(_BN_DIGITS) if app.language == "bn" else text


LINK_PREFIX = "codelearn://"


def parse_app_link(url):
    """Turns a link such as codelearn://lesson/5 into ("lesson", "5").
    Returns None if it is not a CodeLearn link. Supported links:
        codelearn://home
        codelearn://module/<python|c|cpp>      lesson list of a module
        codelearn://lesson/<lesson_id>
        codelearn://quiz/<python|c|cpp>        quiz of a module
        codelearn://contest/<contest_id>
        codelearn://problem/<problem_id>
        codelearn://leaderboard/<contest_id>
    """
    if not url or not url.lower().startswith(LINK_PREFIX):
        return None
    rest = url[len(LINK_PREFIX):].strip().strip("/")
    kind, _, value = rest.partition("/")
    kind = kind.lower()
    if kind not in ("home", "module", "lesson", "quiz", "contest", "problem", "leaderboard"):
        return None
    return kind, value.strip("/")


# ---------------------------------------------------------------------------
# One app window only. When a codelearn:// link is clicked while the app is
# already open, the new process sends the link to the open app over a local
# socket (127.0.0.1 only) and quits. The open app then jumps to that screen.
# ---------------------------------------------------------------------------

LINK_PORT = 47321
LINK_REPLY = b"CODELEARN-OK"


def send_link_to_running_app(link):
    """Returns True if an already running CodeLearn took the link."""
    if not link:
        return False
    try:
        with socket.create_connection(("127.0.0.1", LINK_PORT), timeout=1.0) as s:
            s.sendall(link.encode("utf-8") + b"\n")
            s.settimeout(1.5)
            return s.recv(64).startswith(LINK_REPLY)
    except OSError:
        return False


class LanguageToggle(tk.Frame):
    """Reusable 'Eng | বাংলা' pill switcher for the top-right corner of a screen.
    Clicking a side switches app.language and calls on_change() so the current
    screen can re-render ALL of its text in the new language."""

    def __init__(self, parent, app, on_change=None):
        super().__init__(parent, bg="white", highlightbackground="#ddd",
                          highlightcolor="#ddd", highlightthickness=1, bd=0)
        self.app = app
        self.on_change = on_change

        self.eng_btn = tk.Label(self, text=" Eng ", font=("Helvetica", 10, "bold"), cursor="hand2")
        self.eng_btn.pack(side="left", padx=(2, 0), pady=3)
        tk.Label(self, text="|", bg="white", fg="#ccc").pack(side="left")
        self.bn_btn = tk.Label(self, text=" বাংলা ", font=("Helvetica", 10, "bold"), cursor="hand2")
        self.bn_btn.pack(side="left", padx=(0, 2), pady=3)

        self.eng_btn.bind("<Button-1>", lambda e: self.set_language("en"))
        self.bn_btn.bind("<Button-1>", lambda e: self.set_language("bn"))

        self.refresh_style()

    def refresh_style(self):
        active_bg, active_fg = BTN_COLOR, "white"
        inactive_bg, inactive_fg = "white", "#555"
        if self.app.language == "en":
            self.eng_btn.config(bg=active_bg, fg=active_fg)
            self.bn_btn.config(bg=inactive_bg, fg=inactive_fg)
        else:
            self.eng_btn.config(bg=inactive_bg, fg=inactive_fg)
            self.bn_btn.config(bg=active_bg, fg=active_fg)

    def set_language(self, lang):
        if self.app.language == lang:
            return
        self.app.language = lang
        self.refresh_style()
        if self.on_change:
            self.on_change()


class CodeLearnApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self._closing = False
        self._poll_after_id = None
        self._link_server = None
        self.title("One Click Learn — Bilingual Coding Learning App")
        self.geometry("1000x680")
        self.configure(bg=BG_COLOR)

        self.data = dm.load_data()
        self.contests = dm.load_contests()
        self.language = "en"          # UI language: "en" or "bn" — controls EVERYTHING
        self.current_user = None      # set after login
        self.current_module = None    # "python" / "c" / "cpp", set on module select
        self.current_contest = None   # set on contest select
        self.current_problem = None   # set on problem select

        container = tk.Frame(self, bg=BG_COLOR)
        container.pack(fill="both", expand=True)
        self.frames = {}

        for F in (LoginScreen, HomeScreen, ModuleSelectScreen, LessonListScreen, LessonDetailScreen,
                  QuizScreen, ProgressScreen, CertificateScreen, PlaygroundScreen,
                  ContestListScreen, ContestScreen, ProblemScreen, LeaderboardScreen,
                  AdminLoginScreen, StudentManagementScreen, PlagiarismCheckScreen,
                  AddContentScreen):
            frame = F(container, self)
            self.frames[F.__name__] = frame
            frame.grid(row=0, column=0, sticky="nsew")

        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)

        # A codelearn:// link given on the command line (clicked in the
        # database or anywhere else). It is opened once the user is logged in.
        self.pending_link = None
        if len(sys.argv) > 1:
            self.pending_link = parse_app_link(sys.argv[1])

        # Auto-login: if a "Remember Me" session was saved last time, skip
        # the login screen and go straight into the app for that user.
        remembered_user = auth.load_session()
        if remembered_user and dm.user_exists(remembered_user):
            self.current_user = remembered_user
            self.show_frame("HomeScreen")
            self.after(300, self.open_pending_link)
        else:
            self.show_frame("LoginScreen")

        # Close the listener and cancel the recurring Tk callback cleanly.
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def start_link_server(self):
        """Listen for codelearn:// links sent by later app launches."""
        self._link_queue = queue.Queue()
        try:
            server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server.bind(("127.0.0.1", LINK_PORT))
            server.listen(5)
            self._link_server = server
        except OSError:
            return

        def accept_loop():
            while not self._closing:
                try:
                    conn, _ = server.accept()
                except OSError:
                    return
                with conn:
                    try:
                        conn.settimeout(1.0)
                        data = conn.recv(2048).decode("utf-8", "ignore").strip()
                        conn.sendall(LINK_REPLY)
                        if not self._closing and data:
                            self._link_queue.put(data)
                    except OSError:
                        pass

        threading.Thread(target=accept_loop, daemon=True).start()
        if not self._closing:
            self._poll_after_id = self.after(200, self._poll_link_queue)

    def _poll_link_queue(self):
        """Runs in the Tk thread and handles links sent by other launches."""
        if self._closing:
            return

        try:
            while True:
                url = self._link_queue.get_nowait()
                self._bring_to_front()
                parsed = parse_app_link(url)
                if parsed:
                    self.pending_link = parsed
                    self.open_pending_link()
        except queue.Empty:
            pass
        except tk.TclError:
            return

        if not self._closing:
            try:
                self._poll_after_id = self.after(200, self._poll_link_queue)
            except tk.TclError:
                self._poll_after_id = None

    def on_close(self):
        """Stop background link handling before destroying the Tk window."""
        if self._closing:
            return

        self._closing = True

        if self._poll_after_id is not None:
            try:
                self.after_cancel(self._poll_after_id)
            except tk.TclError:
                pass
            self._poll_after_id = None

        if self._link_server is not None:
            try:
                self._link_server.close()
            except OSError:
                pass
            self._link_server = None

        self.destroy()

    def _bring_to_front(self):
        self.deiconify()
        self.lift()
        self.attributes("-topmost", True)
        self.after(300, lambda: self.attributes("-topmost", False) if not self._closing else None)
        self.focus_force()

    def open_pending_link(self):
        """Jumps to the screen named by the codelearn:// link, if there is one."""
        if not self.pending_link or not self.current_user:
            return
        kind, value = self.pending_link
        self.pending_link = None
        try:
            self._open_link(kind, value)
        except Exception as e:
            messagebox.showwarning("Link", f"Could not open this link.\n{e}")

    def _open_link(self, kind, value):
        self.refresh_data()
        self.contests = dm.load_contests()

        if kind == "home":
            self.show_frame("HomeScreen")
            return

        if kind in ("module", "quiz"):
            if value not in ("python", "c", "cpp"):
                messagebox.showwarning("Link", f"Unknown module: {value}")
                return
            self.current_module = value
            self.frames["LessonListScreen"].on_show()
            if kind == "module":
                self.show_frame("LessonListScreen")
            else:
                self.frames["QuizScreen"].load_quiz(value)
                self.show_frame("QuizScreen")
            return

        if kind == "lesson":
            lesson = dm.get_lesson_by_id(self.data, int(value)) if value.isdigit() else None
            if not lesson:
                messagebox.showwarning("Link", f"Lesson {value} was not found.")
                return
            self.current_module = lesson["module"]
            self.frames["LessonListScreen"].on_show()
            self.frames["LessonDetailScreen"].load_lesson(lesson["id"])
            self.show_frame("LessonDetailScreen")
            return

        # contest / problem / leaderboard
        contest, problem = None, None
        if kind in ("contest", "leaderboard"):
            contest = dm.get_contest_by_id(self.contests, value)
        else:
            for c in self.contests:
                p = dm.get_problem_by_id(c, value)
                if p:
                    contest, problem = c, p
                    break
        if not contest:
            messagebox.showwarning("Link", f"{kind.capitalize()} {value} was not found.")
            return

        self.current_module = contest["module"]
        contest_list = self.frames["ContestListScreen"]
        contest_list.on_show()
        if not dm.is_contest_unlocked(self.data, self.current_user, contest):
            need = contest["unlock_after_lessons"]
            messagebox.showinfo("Contest locked",
                                f"Complete {need} lessons of this module to unlock this contest.")
            self.show_frame("ContestListScreen")
            return
        contest_list.open_contest(contest)
        if problem:
            self.frames["ContestScreen"].open_problem(problem)
        if kind == "leaderboard":
            self.frames["LeaderboardScreen"].on_show()
            self.show_frame("LeaderboardScreen")

    def show_frame(self, name):
        frame = self.frames[name]
        if hasattr(frame, "on_show"):
            frame.on_show()
        frame.tkraise()

    def refresh_data(self):
        self.data = dm.load_data()

    def get_current_user_data(self):
        return dm.get_user(self.data, self.current_user)

    def logout(self):
        self.current_user = None
        auth.clear_session()
        self.show_frame("LoginScreen")


class LoginScreen(tk.Frame):
    """Real-app-style auth screen: a 'Sign In' / 'Sign Up' tab pair up top,
    and only the matching form below. New users switch to Sign Up, create
    their account with a username + password, then switch back to Sign In
    to actually log in with those credentials."""

    def __init__(self, parent, app):
        super().__init__(parent, bg=BG_COLOR)
        self.app = app
        self.mode = "signin"   # "signin" or "signup"

        LanguageToggle(self, app, on_change=self.apply_language).place(relx=1.0, y=15, anchor="ne", x=-20)

        card = tk.Frame(self, bg="white", padx=40, pady=30)
        card.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(card, text=tr(app, "app_name"), font=("Helvetica", 26, "bold"),
                 bg="white", fg=ACCENT_COLOR).pack(pady=(0, 15))

        # --- Tab pair: Sign In | Sign Up ---
        tabs = tk.Frame(card, bg="white")
        tabs.pack(pady=(0, 18))
        self.signin_tab_btn = tk.Label(tabs, font=("Helvetica", 12, "bold"), width=12,
                                        pady=8, cursor="hand2")
        self.signin_tab_btn.pack(side="left")
        self.signup_tab_btn = tk.Label(tabs, font=("Helvetica", 12, "bold"), width=12,
                                        pady=8, cursor="hand2")
        self.signup_tab_btn.pack(side="left")
        self.signin_tab_btn.bind("<Button-1>", lambda e: self.switch_mode("signin"))
        self.signup_tab_btn.bind("<Button-1>", lambda e: self.switch_mode("signup"))

        # --- Sign In form ---
        self.signin_frame = tk.Frame(card, bg="white")

        self.signin_username_field_label = tk.Label(self.signin_frame, bg="white", font=("Helvetica", 11))
        self.signin_username_field_label.pack(anchor="w")
        self.signin_username_entry = tk.Entry(self.signin_frame, font=("Helvetica", 12), width=28)
        self.signin_username_entry.pack(pady=(0, 10))

        self.signin_password_field_label = tk.Label(self.signin_frame, bg="white", font=("Helvetica", 11))
        self.signin_password_field_label.pack(anchor="w")
        self.signin_password_entry = tk.Entry(self.signin_frame, font=("Helvetica", 12), width=28, show="*")
        self.signin_password_entry.pack(pady=(0, 10))

        self.remember_var = tk.BooleanVar(value=True)
        self.remember_check = tk.Checkbutton(self.signin_frame, variable=self.remember_var,
                                              bg="white", font=("Helvetica", 10))
        self.remember_check.pack(anchor="w", pady=(0, 12))

        self.login_btn = tk.Button(self.signin_frame, bg=BTN_COLOR, fg="white",
                                    font=("Helvetica", 12, "bold"), width=24, command=self.login)
        self.login_btn.pack(pady=4)

        self.goto_signup_link = tk.Label(self.signin_frame, font=("Helvetica", 10, "underline"),
                                          bg="white", fg=BTN_COLOR, cursor="hand2")
        self.goto_signup_link.pack(pady=(10, 0))
        self.goto_signup_link.bind("<Button-1>", lambda e: self.switch_mode("signup"))

        # --- Sign Up form ---
        self.signup_frame = tk.Frame(card, bg="white")

        self.signup_username_field_label = tk.Label(self.signup_frame, bg="white", font=("Helvetica", 11))
        self.signup_username_field_label.pack(anchor="w")
        self.signup_username_entry = tk.Entry(self.signup_frame, font=("Helvetica", 12), width=28)
        self.signup_username_entry.pack(pady=(0, 10))

        self.signup_email_field_label = tk.Label(self.signup_frame, bg="white", font=("Helvetica", 11))
        self.signup_email_field_label.pack(anchor="w")
        self.signup_email_entry = tk.Entry(self.signup_frame, font=("Helvetica", 12), width=28)
        self.signup_email_entry.pack(pady=(0, 10))

        self.signup_password_field_label = tk.Label(self.signup_frame, bg="white", font=("Helvetica", 11))
        self.signup_password_field_label.pack(anchor="w")
        self.signup_password_entry = tk.Entry(self.signup_frame, font=("Helvetica", 12), width=28, show="*")
        self.signup_password_entry.pack(pady=(0, 10))

        self.signup_confirm_field_label = tk.Label(self.signup_frame, bg="white", font=("Helvetica", 11))
        self.signup_confirm_field_label.pack(anchor="w")
        self.signup_confirm_entry = tk.Entry(self.signup_frame, font=("Helvetica", 12), width=28, show="*")
        self.signup_confirm_entry.pack(pady=(0, 10))

        self.signup_btn_widget = tk.Button(self.signup_frame, bg="#27ae60", fg="white",
                                            font=("Helvetica", 12, "bold"), width=24, command=self.signup)
        self.signup_btn_widget.pack(pady=4)

        self.goto_signin_link = tk.Label(self.signup_frame, font=("Helvetica", 10, "underline"),
                                          bg="white", fg=BTN_COLOR, cursor="hand2")
        self.goto_signin_link.pack(pady=(10, 0))
        self.goto_signin_link.bind("<Button-1>", lambda e: self.switch_mode("signin"))

        self.message_label = tk.Label(card, text="", bg="white", font=("Helvetica", 10), fg="#e74c3c",
                                       wraplength=320, justify="left")
        self.message_label.pack(pady=(10, 0))

        self.admin_link = tk.Button(self, font=("Helvetica", 9, "bold"), bg="#e8e8ec", fg="#666",
                                     bd=0, padx=14, pady=6, cursor="hand2",
                                     command=lambda: app.show_frame("AdminLoginScreen"))
        self.admin_link.place(relx=0.5, rely=1.0, anchor="s", y=-15)

        self.switch_mode("signin")
        self.apply_language()

    def switch_mode(self, mode):
        self.mode = mode
        self.message_label.config(text="")
        if mode == "signin":
            self.signup_frame.pack_forget()
            self.signin_frame.pack()
        else:
            self.signin_frame.pack_forget()
            self.signup_frame.pack()
        self._refresh_tab_styles()

    def _refresh_tab_styles(self):
        active_bg, active_fg = BTN_COLOR, "white"
        inactive_bg, inactive_fg = "#f0f0f0", "#555"
        if self.mode == "signin":
            self.signin_tab_btn.config(bg=active_bg, fg=active_fg)
            self.signup_tab_btn.config(bg=inactive_bg, fg=inactive_fg)
        else:
            self.signin_tab_btn.config(bg=inactive_bg, fg=inactive_fg)
            self.signup_tab_btn.config(bg=active_bg, fg=active_fg)

    def apply_language(self):
        app = self.app
        self.signin_tab_btn.config(text=tr(app, "signin_tab"))
        self.signup_tab_btn.config(text=tr(app, "signup_tab"))

        self.signin_username_field_label.config(text=tr(app, "signin_username_label"))
        self.signin_password_field_label.config(text=tr(app, "password_label"))
        self.remember_check.config(text=tr(app, "remember_me"))
        self.login_btn.config(text=tr(app, "login_btn"))
        self.goto_signup_link.config(text=tr(app, "no_account_prompt"))

        self.signup_username_field_label.config(text=tr(app, "signup_username_label"))
        self.signup_email_field_label.config(text=tr(app, "email_hint_label"))
        self.signup_password_field_label.config(text=tr(app, "password_label"))
        self.signup_confirm_field_label.config(text=tr(app, "confirm_password_label"))
        self.signup_btn_widget.config(text=tr(app, "signup_btn"))
        self.goto_signin_link.config(text=tr(app, "have_account_prompt"))
        self.admin_link.config(text=tr(app, "admin_login_link"))

    def on_show(self):
        self.signin_username_entry.delete(0, tk.END)
        self.signin_password_entry.delete(0, tk.END)
        self.signup_username_entry.delete(0, tk.END)
        self.signup_email_entry.delete(0, tk.END)
        self.signup_password_entry.delete(0, tk.END)
        self.signup_confirm_entry.delete(0, tk.END)
        self.message_label.config(text="")
        self.switch_mode("signin")

    def login(self):
        identifier = self.signin_username_entry.get().strip()
        password = self.signin_password_entry.get()
        self.app.refresh_data()

        success, msg, username = auth.verify_login(identifier, password)
        if success:
            self.app.current_user = username
            if self.remember_var.get():
                auth.save_session(username)
            else:
                auth.clear_session()
            self.app.show_frame("HomeScreen")
            self.app.open_pending_link()
        else:
            self.message_label.config(text=msg, fg="#e74c3c")

    def signup(self):
        username = self.signup_username_entry.get().strip()
        email = self.signup_email_entry.get().strip()
        password = self.signup_password_entry.get()
        confirm = self.signup_confirm_entry.get()

        if password != confirm:
            self.message_label.config(text=tr(self.app, "passwords_mismatch_msg"), fg="#e74c3c")
            return

        self.app.refresh_data()
        success, msg = auth.create_user(username, password, email=email)
        if success:
            self.message_label.config(text=tr(self.app, "account_created_msg"), fg="#27ae60")
            self.signup_username_entry.delete(0, tk.END)
            self.signup_email_entry.delete(0, tk.END)
            self.signup_password_entry.delete(0, tk.END)
            self.signup_confirm_entry.delete(0, tk.END)
            self.after(1200, lambda: self.switch_mode("signin"))
        else:
            self.message_label.config(text=msg, fg="#e74c3c")


class HomeScreen(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG_COLOR)
        self.app = app

        top = tk.Frame(self, bg=BG_COLOR)
        top.pack(fill="x", padx=20, pady=10)
        self.logout_btn = tk.Button(top, command=app.logout)
        self.logout_btn.pack(side="right")
        LanguageToggle(top, app, on_change=self.apply_language).pack(side="right", padx=(0, 10))

        tk.Label(self, text=tr(app, "app_name"), font=("Helvetica", 30, "bold"),
                 bg=BG_COLOR, fg=ACCENT_COLOR).pack(pady=(20, 5))
        self.subtitle_label = tk.Label(self, font=("Helvetica", 13), bg=BG_COLOR, fg="#555")
        self.subtitle_label.pack(pady=(0, 30))

        btn_style = {"font": ("Helvetica", 13), "width": 28, "bg": BTN_COLOR,
                     "fg": "white", "bd": 0, "pady": 10, "cursor": "hand2"}

        self.lessons_btn = tk.Button(self, command=lambda: app.show_frame("ModuleSelectScreen"), **btn_style)
        self.lessons_btn.pack(pady=6)
        self.playground_btn = tk.Button(self, command=lambda: app.show_frame("PlaygroundScreen"),
                                         **{**btn_style, "bg": "#8e44ad"})
        self.playground_btn.pack(pady=6)
        self.progress_btn = tk.Button(self, command=lambda: app.show_frame("ProgressScreen"), **btn_style)
        self.progress_btn.pack(pady=6)
        self.certificate_btn = tk.Button(self, command=lambda: app.show_frame("CertificateScreen"), **btn_style)
        self.certificate_btn.pack(pady=6)

        self.status_label = tk.Label(self, text="", font=("Helvetica", 11),
                                      bg=BG_COLOR, fg=ACCENT_COLOR)
        self.status_label.pack(pady=25)

        self.apply_language()

    def apply_language(self):
        app = self.app
        self.logout_btn.config(text=tr(app, "logout_btn"))
        self.subtitle_label.config(text=tr(app, "app_subtitle"))
        self.lessons_btn.config(text=tr(app, "lessons_btn"))
        self.playground_btn.config(text=tr(app, "playground_btn"))
        self.progress_btn.config(text=tr(app, "progress_btn"))
        self.certificate_btn.config(text=tr(app, "certificate_btn"))
        self.render_status()

    def render_status(self):
        app = self.app
        if not app.current_user:
            return
        user = app.get_current_user_data()
        level = dm.get_level(user["xp"])
        self.status_label.config(
            text=f"👤 {app.current_user}   |   ⭐ {tr(app, 'xp_label')}: {user['xp']}   |   "
                 f"🔥 {tr(app, 'streak_label')}: {user['streak']} {tr(app, 'days_label')}   |   "
                 f"🏆 {tr(app, 'level_label')}: {level}"
        )

    def on_show(self):
        self.app.refresh_data()
        self.render_status()


class ModuleSelectScreen(tk.Frame):
    """Lets the user pick which language module to study: C, C++, or Python."""

    MODULE_KEYS = [
        ("c", "c_module", "#5c6bc0"),
        ("cpp", "cpp_module", "#00599c"),
        ("python", "python_module", "#3776ab"),
    ]

    def __init__(self, parent, app):
        super().__init__(parent, bg=BG_COLOR)
        self.app = app

        top = tk.Frame(self, bg=BG_COLOR)
        top.pack(fill="x", pady=15, padx=20)
        self.back_btn = tk.Button(top, command=lambda: app.show_frame("HomeScreen"))
        self.back_btn.pack(side="left")
        self.title_label = tk.Label(top, font=("Helvetica", 20, "bold"), bg=BG_COLOR, fg=ACCENT_COLOR)
        self.title_label.pack(side="left", padx=20)
        LanguageToggle(top, app, on_change=self.apply_language).pack(side="right")

        body = tk.Frame(self, bg=BG_COLOR)
        body.pack(expand=True)

        self.module_buttons = []
        for module_key, text_key, color in self.MODULE_KEYS:
            btn = tk.Button(body, font=("Helvetica", 14, "bold"), width=30, bg=color,
                             fg="white", bd=0, pady=15, cursor="hand2",
                             command=lambda m=module_key: self.open_module(m))
            btn.pack(pady=12)
            self.module_buttons.append((btn, text_key))

        self.apply_language()

    def apply_language(self):
        app = self.app
        self.back_btn.config(text=tr(app, "back_btn"))
        self.title_label.config(text=tr(app, "choose_module_title"))
        for btn, text_key in self.module_buttons:
            btn.config(text=tr(app, text_key))

    def open_module(self, module_key):
        self.app.current_module = module_key
        lesson_list = self.app.frames["LessonListScreen"]
        lesson_list.on_show()
        self.app.show_frame("LessonListScreen")


class LessonListScreen(tk.Frame):
    """All lessons of one module in a single scrollable list.
    - a big Continue button jumps straight to the next unfinished lesson
    - the search box filters the list live (by name or by lesson number)
    - All / Not done / Done chips narrow the list
    - finished lessons are faded green, the next lesson has an orange border"""

    MODULE_DISPLAY_NAMES = {"python": "Python", "c": "C", "cpp": "C++"}

    ROW_BG = "white"
    DONE_BG = "#eef7f1"
    DONE_FG = "#6b7c74"
    NEXT_BG = "#fff3e0"
    NEXT_BORDER = "#e67e22"

    def __init__(self, parent, app):
        super().__init__(parent, bg=BG_COLOR)
        self.app = app
        self.all_lessons = []
        self.visible_ids = []
        self._next_row = None
        self.filter_mode = "all"          # all / todo / done

        top = tk.Frame(self, bg=BG_COLOR)
        top.pack(fill="x", pady=15, padx=20)
        self.back_btn = tk.Button(top, command=lambda: app.show_frame("ModuleSelectScreen"))
        self.back_btn.pack(side="left")
        self.title_label = tk.Label(top, font=("Helvetica", 20, "bold"),
                                     bg=BG_COLOR, fg=ACCENT_COLOR)
        self.title_label.pack(side="left", padx=20)

        self.quiz_btn = tk.Button(top, bg="#ecdff5", fg="#7d3c9e",
                                   font=("Helvetica", 11, "bold"), command=self.start_quiz)
        self.quiz_btn.pack(side="right")
        self.contests_btn = tk.Button(top, bg="#fde3c7", fg="#c76b12",
                                       font=("Helvetica", 11, "bold"), command=self.open_contests)
        self.contests_btn.pack(side="right", padx=8)
        LanguageToggle(top, app, on_change=self.on_show).pack(side="right", padx=10)

        # ---- search box (filters the list while typing) ----
        self.search_label = tk.Label(self, font=("Helvetica", 12, "bold"), bg=BG_COLOR,
                                      fg=ACCENT_COLOR, anchor="w")
        self.search_label.pack(fill="x", padx=20, pady=(0, 3))

        search_frame = tk.Frame(self, bg=BG_COLOR)
        search_frame.pack(fill="x", padx=20, pady=(0, 5))
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *args: self.filter_lessons())
        self.search_entry = tk.Entry(search_frame, textvariable=self.search_var,
                                      font=("Helvetica", 12), relief="solid", bd=1)
        self.search_entry.pack(fill="x", ipady=6)
        self.search_entry.bind("<Return>", self._open_first_match)
        self.clear_search_btn = tk.Button(search_frame, text="✕", font=("Helvetica", 10),
                                           bg=BG_COLOR, bd=0, cursor="hand2",
                                           command=self._clear_search)
        self.clear_search_btn.place(in_=self.search_entry, relx=1.0, rely=0.5,
                                     anchor="e", x=-6)

        # ---- Continue button (rebuilt every time the screen is shown) ----
        self.continue_frame = tk.Frame(self, bg=BG_COLOR)
        self.continue_frame.pack(fill="x", padx=20, pady=(10, 0))

        # ---- filter chips on the left, progress count on the right ----
        chips = tk.Frame(self, bg=BG_COLOR)
        chips.pack(fill="x", padx=20, pady=(12, 6))
        self.chip_buttons = {}
        for mode in ("all", "todo", "done"):
            btn = tk.Button(chips, font=("Helvetica", 10, "bold"), relief="flat", bd=0,
                            cursor="hand2", padx=12, pady=4,
                            command=lambda m=mode: self.set_filter(m))
            btn.pack(side="left", padx=(0, 6))
            self.chip_buttons[mode] = btn
        self.progress_label = tk.Label(chips, font=("Helvetica", 12, "bold"),
                                        bg=BG_COLOR, fg="#27ae60", anchor="e")
        self.progress_label.pack(side="right")

        # ---- scrollable list of lessons ----
        self.list_outer = tk.Frame(self, bg=BG_COLOR)
        self.list_outer.pack(fill="both", expand=True, padx=20, pady=(0, 10))
        self.list_canvas = tk.Canvas(self.list_outer, bg=BG_COLOR, highlightthickness=0,
                                      yscrollincrement=30)
        vbar = ttk.Scrollbar(self.list_outer, orient="vertical", command=self.list_canvas.yview)
        self.list_canvas.configure(yscrollcommand=vbar.set)
        vbar.pack(side="right", fill="y")
        self.list_canvas.pack(side="left", fill="both", expand=True)
        self.list_inner = tk.Frame(self.list_canvas, bg=BG_COLOR)
        self._inner_id = self.list_canvas.create_window((0, 0), window=self.list_inner, anchor="nw")
        self.list_inner.bind("<Configure>", lambda e: self.list_canvas.configure(
            scrollregion=self.list_canvas.bbox("all")))
        self.list_canvas.bind("<Configure>", lambda e: self.list_canvas.itemconfig(
            self._inner_id, width=e.width))
        # One global wheel binding; the handler only scrolls when this screen
        # is showing and the mouse is over the list (so other screens are safe).
        self.bind_all("<MouseWheel>", self._on_wheel, add="+")

        self.apply_language()

    # ------------------------------------------------------------------
    # language, placeholder, search box
    # ------------------------------------------------------------------
    def apply_language(self):
        app = self.app
        self.back_btn.config(text=tr(app, "back_btn"))
        self.quiz_btn.config(text=tr(app, "take_quiz_btn"))
        self.contests_btn.config(text=tr(app, "contests_btn"))
        self.search_label.config(text=tr(app, "search_label"))
        self._set_placeholder()

    def _set_placeholder(self):
        placeholder = tr(self.app, "search_placeholder")
        current = self.search_var.get()
        # Only overwrite if the box is empty or still showing the old placeholder
        if not current or current == getattr(self, "_placeholder_text", None):
            self._suppress_filter = True
            self.search_var.set(placeholder)
            self._suppress_filter = False
        self._placeholder_text = placeholder
        showing_placeholder = self.search_var.get() == placeholder
        self.search_entry.config(fg="#999999" if showing_placeholder else "black")
        self.search_entry.bind("<FocusIn>", self._clear_placeholder)
        self.search_entry.bind("<FocusOut>", self._restore_placeholder)

    def _clear_placeholder(self, event=None):
        if self.search_var.get() == self._placeholder_text:
            self.search_var.set("")
            self.search_entry.config(fg="black")

    def _restore_placeholder(self, event=None):
        if not self.search_var.get():
            self._set_placeholder()

    def _clear_search(self):
        self.search_var.set("")
        self.search_entry.config(fg="black")

    def _open_first_match(self, event=None):
        """Enter in the search box opens the top result."""
        query, lessons = self._visible_lessons()
        if query and lessons:
            self.open_lesson(lessons[0]["id"])

    # ------------------------------------------------------------------
    # showing the screen
    # ------------------------------------------------------------------
    def on_show(self):
        self.app.refresh_data()
        module = self.app.current_module

        # A different module starts with a clean search box and the All chip
        if module != getattr(self, "_last_module", None):
            self._last_module = module
            self.filter_mode = "all"
            self._suppress_filter = True
            self.search_var.set("")
            self._suppress_filter = False

        self.apply_language()
        module_name = self.MODULE_DISPLAY_NAMES.get(module, "")
        self.title_label.config(text=f"{module_name} {tr(self.app, 'lessons_title_suffix')}")

        completed = self.app.get_current_user_data()["completed_lessons"]
        self.all_lessons = []
        # number = the lesson's place inside this module (1, 2, 3 ...)
        for number, lesson in enumerate(dm.get_lessons_by_module(self.app.data, module), start=1):
            self.all_lessons.append({
                "number": number,
                "id": lesson["id"],
                "title_en": lesson["title_en"],
                "title_bn": lesson["title_bn"],
                "completed": lesson["id"] in completed,
            })
        self._render_header()
        self._render_list(scroll_to_next=True)

    def _next_lesson(self):
        """First lesson of this module the user has not finished yet."""
        for lesson in self.all_lessons:
            if not lesson["completed"]:
                return lesson
        return None

    def _title(self, lesson):
        return lesson["title_bn"] if self.app.language == "bn" else lesson["title_en"]

    def _render_header(self):
        """Continue button, filter chips and the 'x / y completed' counter."""
        app = self.app
        lessons = self.all_lessons
        total = len(lessons)
        done = sum(1 for l in lessons if l["completed"])

        if total and done >= total:
            self.progress_label.config(text=tr(app, "progress_all_done", total=num(app, total)))
        else:
            self.progress_label.config(
                text=tr(app, "progress_text", done=num(app, done),
                        total=num(app, total), left=num(app, total - done)))

        counts = {"all": total, "todo": total - done, "done": done}
        for mode, btn in self.chip_buttons.items():
            selected = (mode == self.filter_mode)
            btn.config(text=tr(app, f"filter_{mode}", n=num(app, counts[mode])),
                       bg=BTN_COLOR if selected else "#e8eaed",
                       fg="white" if selected else "#333333",
                       activebackground="#1f6391" if selected else "#d5d8dc",
                       activeforeground="white" if selected else "#333333")

        for widget in self.continue_frame.winfo_children():
            widget.destroy()
        nxt = self._next_lesson()
        if nxt:
            key = "continue_start" if done == 0 else "continue_btn"
            tk.Button(self.continue_frame,
                      text=tr(app, key, n=num(app, nxt["number"]), title=self._title(nxt)),
                      anchor="w", justify="left", font=("Helvetica", 14, "bold"),
                      bg="#e67e22", fg="white", activebackground="#d35400",
                      activeforeground="white", relief="flat", bd=0, cursor="hand2",
                      padx=16, pady=12,
                      command=lambda lid=nxt["id"]: self.open_lesson(lid)
                      ).pack(fill="x")
        elif total:
            tk.Label(self.continue_frame, text=tr(app, "continue_all_done"),
                     font=("Helvetica", 12, "bold"), bg="#e5f8ec", fg="#1e7a3d",
                     anchor="w", justify="left", padx=16, pady=12,
                     wraplength=1000).pack(fill="x")

    def set_filter(self, mode):
        self.filter_mode = mode
        self._render_header()
        self._render_list()

    # ------------------------------------------------------------------
    # the list
    # ------------------------------------------------------------------
    def _visible_lessons(self):
        """Returns (query, lessons) after applying the search box and the chip."""
        raw = self.search_var.get().strip()
        placeholder = (getattr(self, "_placeholder_text", None) or "").strip()
        # The grey hint text in the box is not a search
        query = "" if raw == placeholder else raw.lower()

        result = []
        for lesson in self.all_lessons:
            if self.filter_mode == "todo" and lesson["completed"]:
                continue
            if self.filter_mode == "done" and not lesson["completed"]:
                continue
            if query:
                if query.isdigit():
                    # A number finds exactly that lesson, so typing 2 does not also give 12
                    if lesson["number"] != int(query):
                        continue
                elif query not in lesson["title_en"].lower() \
                        and query not in lesson["title_bn"].lower():
                    continue
            result.append(lesson)
        return query, result

    def filter_lessons(self):
        """Called on every keystroke in the search box."""
        if getattr(self, "_suppress_filter", False):
            return
        self._render_list()

    def _render_list(self, scroll_to_next=False):
        for widget in self.list_inner.winfo_children():
            widget.destroy()
        query, lessons = self._visible_lessons()
        self.visible_ids = [l["id"] for l in lessons]
        nxt = self._next_lesson()
        self._next_row = None

        if not lessons:
            tk.Label(self.list_inner, text=tr(self.app, "no_results_msg"),
                     font=("Helvetica", 12), bg=BG_COLOR, fg="#666666",
                     anchor="w").pack(fill="x", padx=8, pady=14)
        for lesson in lessons:
            self._add_row(lesson, nxt is not None and lesson["id"] == nxt["id"])

        self.list_canvas.yview_moveto(0)
        if scroll_to_next and self._next_row is not None and not query and self.filter_mode == "all":
            # Only scroll when the next lesson would be hidden below the fold,
            # and keep one lesson above it for context.
            self.update_idletasks()
            row_y, row_h = self._next_row.winfo_y(), self._next_row.winfo_height()
            if row_y + row_h > self.list_canvas.winfo_height():
                total_h = max(self.list_inner.winfo_reqheight(), 1)
                self.list_canvas.yview_moveto(max(0, row_y - row_h) / total_h)

    def _add_row(self, lesson, is_next):
        app = self.app
        if lesson["completed"]:
            bg, fg = self.DONE_BG, self.DONE_FG
        elif is_next:
            bg, fg = self.NEXT_BG, "#222222"
        else:
            bg, fg = self.ROW_BG, "#222222"

        row = tk.Frame(self.list_inner, bg=bg, cursor="hand2", highlightthickness=2,
                       highlightbackground=self.NEXT_BORDER if is_next else bg,
                       highlightcolor=self.NEXT_BORDER if is_next else bg)
        row.pack(fill="x", pady=1)
        if is_next:
            self._next_row = row

        parts = [row]
        number_lbl = tk.Label(row, text=f"{num(app, lesson['number'])}.", width=4, anchor="e",
                              font=("Helvetica", 12), bg=bg, fg=fg, cursor="hand2")
        number_lbl.pack(side="left", padx=(8, 0), pady=8)
        mark_lbl = tk.Label(row, text="✅" if lesson["completed"] else "⬜",
                            font=("Helvetica", 12), bg=bg, fg=fg, cursor="hand2")
        mark_lbl.pack(side="left", padx=8)
        title_lbl = tk.Label(row, text=self._title(lesson), anchor="w",
                             font=("Helvetica", 12, "bold" if is_next else "normal"),
                             bg=bg, fg=fg, cursor="hand2")
        title_lbl.pack(side="left", fill="x", expand=True)
        parts += [number_lbl, mark_lbl, title_lbl]
        if is_next:
            badge = tk.Label(row, text=tr(app, "next_badge"), font=("Helvetica", 9, "bold"),
                             bg=self.NEXT_BORDER, fg="white", padx=8, pady=2, cursor="hand2")
            badge.pack(side="right", padx=10)
            parts.append(badge)

        for widget in parts:
            widget.bind("<Button-1>", lambda e, lid=lesson["id"]: self.open_lesson(lid))

    def _on_wheel(self, event):
        if not self.winfo_viewable():
            return
        try:
            widget = self.winfo_containing(event.x_root, event.y_root)
        except Exception:
            return
        while widget is not None and widget is not self.list_outer:
            widget = widget.master
        if widget is None:
            return
        first, last = self.list_canvas.yview()
        if first <= 0.0 and last >= 1.0:
            return
        self.list_canvas.yview_scroll(int(-event.delta / 120), "units")

    # ------------------------------------------------------------------
    # navigation
    # ------------------------------------------------------------------
    def open_lesson(self, lesson_id):
        detail_frame = self.app.frames["LessonDetailScreen"]
        detail_frame.load_lesson(lesson_id)
        self.app.show_frame("LessonDetailScreen")

    def start_quiz(self):
        quiz_frame = self.app.frames["QuizScreen"]
        quiz_frame.load_quiz(self.app.current_module)
        self.app.show_frame("QuizScreen")

    def open_contests(self):
        contest_list_frame = self.app.frames["ContestListScreen"]
        self.app.show_frame("ContestListScreen")


class LessonDetailScreen(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG_COLOR)
        self.app = app
        self.current_lesson = None

        top = tk.Frame(self, bg=BG_COLOR)
        top.pack(fill="x", pady=10, padx=20)
        self.back_btn = tk.Button(top, command=lambda: app.show_frame("LessonListScreen"))
        self.back_btn.pack(side="left")
        LanguageToggle(top, app, on_change=self.apply_language).pack(side="right")

        self.title_label = tk.Label(self, font=("Helvetica", 18, "bold"), bg=BG_COLOR, fg=ACCENT_COLOR)
        self.title_label.pack(pady=(5, 5), padx=20, anchor="w")

        self.content_label = tk.Label(self, font=("Helvetica", 12), bg=BG_COLOR, fg="#333",
                                       wraplength=930, justify="left")
        self.content_label.pack(pady=(0, 10), padx=20, anchor="w")

        self.code_editor_label = tk.Label(self, font=("Helvetica", 11, "bold"),
                                           bg=BG_COLOR, fg=ACCENT_COLOR)
        self.code_editor_label.pack(anchor="w", padx=20)

        self.code_box = tk.Text(self, height=8, font=("Consolas", 12), bg="#2d2d2d", fg="#f8f8f2",
                                 insertbackground="white")
        self.code_box.pack(fill="x", padx=20, pady=(5, 10))

        btn_frame = tk.Frame(self, bg=BG_COLOR)
        btn_frame.pack(fill="x", padx=20)
        self.run_btn = tk.Button(btn_frame, bg="#27ae60", fg="white",
                                  font=("Helvetica", 11, "bold"), command=self.run_code)
        self.run_btn.pack(side="left")

        self.complete_btn = tk.Button(btn_frame, command=self.complete_lesson,
                                       bg=BTN_COLOR, fg="white", font=("Helvetica", 11))
        self.complete_btn.pack(side="left", padx=10)

        self.output_title_label = tk.Label(self, font=("Helvetica", 11, "bold"), bg=BG_COLOR,
                                            fg=ACCENT_COLOR)
        self.output_title_label.pack(anchor="w", padx=20, pady=(10, 0))

        self.output_box = tk.Text(self, height=6, font=("Consolas", 11), bg="#1e1e1e", fg="#00ff88")
        self.output_box.pack(fill="both", expand=True, padx=20, pady=(5, 15))
        self.output_box.config(state="disabled")

        self.apply_language()

    def apply_language(self):
        app = self.app
        self.back_btn.config(text=tr(app, "back_btn"))
        self.code_editor_label.config(text=tr(app, "code_editor_label"))
        self.run_btn.config(text=tr(app, "run_code_btn"))
        self.complete_btn.config(text=tr(app, "complete_lesson_btn"))
        self.output_title_label.config(text=tr(app, "output_label"))
        if self.current_lesson:
            self.load_lesson(self.current_lesson["id"])

    def load_lesson(self, lesson_id):
        self.app.refresh_data()
        lesson = dm.get_lesson_by_id(self.app.data, lesson_id)
        self.current_lesson = lesson

        title = lesson["title_bn"] if self.app.language == "bn" else lesson["title_en"]
        content = lesson["content_bn"] if self.app.language == "bn" else lesson["content_en"]

        self.title_label.config(text=title)
        self.content_label.config(text=content)

        self.code_box.delete("1.0", tk.END)
        self.code_box.insert(tk.END, lesson["code_example"])

        self.output_box.config(state="normal")
        self.output_box.delete("1.0", tk.END)
        self.output_box.config(state="disabled")

        self._refresh_complete_button()

    def _refresh_complete_button(self):
        completed = self.current_lesson["id"] in self.app.get_current_user_data()["completed_lessons"]
        if completed:
            self.complete_btn.config(text=tr(self.app, "lesson_already_completed_btn"),
                                      bg="#27ae60", state="disabled",
                                      disabledforeground="white")
        else:
            self.complete_btn.config(text=tr(self.app, "complete_lesson_btn"),
                                      bg=BTN_COLOR, state="normal")

    def run_code(self):
        code = self.code_box.get("1.0", tk.END)
        language = self.current_lesson["language"]

        self._set_output(tr(self.app, "running_generic_msg"))
        self.run_btn.config(state="disabled")
        threading.Thread(target=self._run_code_thread, args=(language, code), daemon=True).start()

    def _run_code_thread(self, language, code):
        result = code_runner.run_code(language, code)
        self.after(0, self._show_run_result, result)

    def _show_run_result(self, result):
        if result["success"]:
            self._set_output(result["output"] or tr(self.app, "no_output_msg"))
        else:
            self._set_output(tr(self.app, "error_prefix") + result["error"])
        self.run_btn.config(state="normal")

    def _set_output(self, text):
        self.output_box.config(state="normal")
        self.output_box.delete("1.0", tk.END)
        self.output_box.insert(tk.END, text)
        self.output_box.config(state="disabled")

    def complete_lesson(self):
        dm.mark_lesson_complete(self.app.data, self.app.current_user, self.current_lesson["id"])
        self.app.refresh_data()
        self._refresh_complete_button()
        self._show_success_popup(tr(self.app, "great_job_title"), tr(self.app, "lesson_complete_msg"))

    def _show_success_popup(self, title, message):
        """A light, on-brand celebration popup (replaces the plain OS
        messagebox) shown after a lesson is marked complete."""
        popup = tk.Toplevel(self)
        popup.title(title)
        popup.configure(bg=BG_COLOR)
        popup.resizable(False, False)
        popup.transient(self.winfo_toplevel())
        popup.grab_set()

        # Colored header bar, matching the app's main window header style
        header = tk.Frame(popup, bg=BTN_COLOR, height=54)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text=f"🎉  {title}", font=("Helvetica", 14, "bold"),
                 bg=BTN_COLOR, fg="white").pack(pady=12)

        body = tk.Frame(popup, bg="white", padx=30, pady=25)
        body.pack(fill="both", expand=True)
        tk.Label(body, text="✅", font=("Helvetica", 36), bg="white", fg="#27ae60").pack(pady=(0, 10))
        tk.Label(body, text=message, font=("Helvetica", 12), bg="white",
                 fg=ACCENT_COLOR, wraplength=300, justify="center").pack()

        ok_btn = tk.Button(body, text="OK", font=("Helvetica", 11, "bold"), bg=BTN_COLOR,
                            fg="white", activebackground="#1f618d", activeforeground="white",
                            relief="flat", padx=24, pady=6, command=popup.destroy)
        ok_btn.pack(pady=(20, 0))

        popup.update_idletasks()
        w, h = 360, 260
        x = self.winfo_toplevel().winfo_x() + (self.winfo_toplevel().winfo_width() - w) // 2
        y = self.winfo_toplevel().winfo_y() + (self.winfo_toplevel().winfo_height() - h) // 2
        popup.geometry(f"{w}x{h}+{max(x, 0)}+{max(y, 0)}")
        ok_btn.focus_set()
        popup.bind("<Return>", lambda e: popup.destroy())


class QuizScreen(tk.Frame):
    """Multi-question quiz for a module, with Next/Previous navigation,
    instant correct-answer feedback after submitting, and a Quit option."""

    def __init__(self, parent, app):
        super().__init__(parent, bg=BG_COLOR)
        self.app = app
        self.quiz_list = []       # all questions for the current module
        self.current_index = 0
        self.session_answers = {}  # {quiz_id: {"selected": str, "submitted": bool, "correct": bool}}
        self.selected_option = tk.StringVar()

        top = tk.Frame(self, bg=BG_COLOR)
        top.pack(fill="x", pady=15, padx=20)
        self.quit_btn = tk.Button(top, command=self.quit_quiz,
                                   bg="#e74c3c", fg="white", font=("Helvetica", 10, "bold"))
        self.quit_btn.pack(side="left")
        self.title_label = tk.Label(top, font=("Helvetica", 20, "bold"),
                                     bg=BG_COLOR, fg=ACCENT_COLOR)
        self.title_label.pack(side="left", padx=20)

        self.progress_label = tk.Label(top, font=("Helvetica", 11), bg=BG_COLOR, fg="#777")
        self.progress_label.pack(side="right")
        LanguageToggle(top, app, on_change=self.apply_language).pack(side="right", padx=10)

        self.question_label = tk.Label(self, font=("Helvetica", 14), bg=BG_COLOR, fg="#333",
                                        wraplength=900, justify="left")
        self.question_label.pack(pady=20, padx=20, anchor="w")

        self.options_frame = tk.Frame(self, bg=BG_COLOR)
        self.options_frame.pack(padx=20, anchor="w")

        self.submit_btn = tk.Button(self, bg=BTN_COLOR, fg="white",
                                     font=("Helvetica", 12, "bold"), command=self.submit_answer)
        self.submit_btn.pack(pady=15)

        self.result_label = tk.Label(self, font=("Helvetica", 13, "bold"), bg=BG_COLOR,
                                      wraplength=900, justify="left")
        self.result_label.pack()

        nav_frame = tk.Frame(self, bg=BG_COLOR)
        nav_frame.pack(pady=25)
        self.prev_btn = tk.Button(nav_frame, font=("Helvetica", 11),
                                   width=14, command=self.go_previous)
        self.prev_btn.pack(side="left", padx=8)
        self.next_btn = tk.Button(nav_frame, font=("Helvetica", 11),
                                   width=14, bg="#8e44ad", fg="white", command=self.go_next)
        self.next_btn.pack(side="left", padx=8)

        self.apply_language()

    def apply_language(self):
        app = self.app
        self.quit_btn.config(text=tr(app, "quit_quiz_btn"))
        self.title_label.config(text=tr(app, "quiz_title"))
        self.submit_btn.config(text=tr(app, "submit_answer_btn"))
        self.prev_btn.config(text=tr(app, "previous_btn"))
        self.render_question()

    def load_quiz(self, module):
        self.app.refresh_data()
        self.quiz_list = dm.get_quizzes_by_module(self.app.data, module)
        self.current_index = 0
        self.session_answers = {}
        # Start a new quiz "sitting" in the database (table quiz_session)
        self.quiz_session_id = dm.start_quiz_session(self.app.current_user, module, len(self.quiz_list))
        self.render_question()

    def quit_quiz(self):
        if messagebox.askyesno(tr(self.app, "quit_quiz_confirm_title"), tr(self.app, "quit_quiz_confirm_msg")):
            self.app.show_frame("LessonListScreen")

    def render_question(self):
        app = self.app
        for widget in self.options_frame.winfo_children():
            widget.destroy()
        self.result_label.config(text="")

        if not self.quiz_list:
            self.question_label.config(text=tr(app, "no_quiz_msg"))
            self.progress_label.config(text="")
            self.submit_btn.config(state="disabled")
            self.prev_btn.config(state="disabled")
            self.next_btn.config(state="disabled", text=tr(app, "next_btn"))
            return

        # Re-enable the submit button in case a previous module had no quiz
        # and left it disabled (bug fix: it was never turned back on).
        self.submit_btn.config(state="normal")

        quiz = self.quiz_list[self.current_index]
        total = len(self.quiz_list)
        self.progress_label.config(text=tr(app, "question_progress", i=self.current_index + 1, total=total))

        question = quiz["question_bn"] if app.language == "bn" else quiz["question_en"]
        self.question_label.config(text=question)

        prior = self.session_answers.get(quiz["id"])
        self.selected_option.set(prior["selected"] if prior else "")

        for option in quiz["options"]:
            tk.Radiobutton(self.options_frame, text=option, variable=self.selected_option,
                            value=option, font=("Helvetica", 12), bg=BG_COLOR).pack(anchor="w", pady=3)

        if prior and prior["submitted"]:
            self._show_feedback(quiz, prior["correct"])

        self.prev_btn.config(state="normal" if self.current_index > 0 else "disabled")
        self.next_btn.config(state="normal" if self.current_index < total - 1 else "disabled",
                              text=tr(app, "finish_btn") if self.current_index == total - 1 else tr(app, "next_btn"))

    def submit_answer(self):
        if not self.quiz_list:
            return
        quiz = self.quiz_list[self.current_index]
        chosen = self.selected_option.get()
        if not chosen:
            messagebox.showwarning(tr(self.app, "no_answer_title"), tr(self.app, "no_answer_msg"))
            return

        already_submitted = quiz["id"] in self.session_answers and self.session_answers[quiz["id"]]["submitted"]
        correct = chosen == quiz["answer"]

        # Only record XP the first time this question is submitted
        if not already_submitted:
            try:
                dm.record_quiz_score(self.app.data, self.app.current_user, quiz["id"], correct)
                self.app.refresh_data()
            except Exception as e:
                # Surface any backend error instead of failing silently,
                # so a broken save never looks like "nothing happened".
                import traceback
                traceback.print_exc()
                messagebox.showerror("Error", f"Could not save your answer:\n{e}")
                return

        self.session_answers[quiz["id"]] = {"selected": chosen, "submitted": True, "correct": correct}
        dm.update_quiz_session(
            getattr(self, "quiz_session_id", None),
            sum(1 for x in self.session_answers.values() if x["submitted"]),
            sum(1 for x in self.session_answers.values() if x["submitted"] and x["correct"]),
        )
        self._show_feedback(quiz, correct)

    def _show_feedback(self, quiz, correct):
        app = self.app
        if correct:
            self.result_label.config(text=tr(app, "correct_feedback"), fg="#27ae60")
        else:
            self.result_label.config(
                text=tr(app, "incorrect_feedback_prefix") + quiz["answer"], fg="#e74c3c"
            )

    def go_previous(self):
        if self.current_index > 0:
            self.current_index -= 1
            self.render_question()

    def go_next(self):
        total = len(self.quiz_list)
        if self.current_index < total - 1:
            self.current_index += 1
            self.render_question()
        else:
            dm.finish_quiz_session(getattr(self, "quiz_session_id", None))
            messagebox.showinfo(tr(self.app, "quiz_finished_title"), tr(self.app, "quiz_finished_msg"))


class ProgressScreen(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG_COLOR)
        self.app = app

        top = tk.Frame(self, bg=BG_COLOR)
        top.pack(fill="x", pady=15, padx=20)
        self.back_btn = tk.Button(top, command=lambda: app.show_frame("HomeScreen"))
        self.back_btn.pack(side="left")
        self.title_label = tk.Label(top, font=("Helvetica", 20, "bold"),
                                     bg=BG_COLOR, fg=ACCENT_COLOR)
        self.title_label.pack(side="left", padx=20)
        LanguageToggle(top, app, on_change=self.on_show).pack(side="right")

        self.stats_label = tk.Label(self, font=("Helvetica", 13), bg=BG_COLOR, fg="#333")
        self.stats_label.pack(pady=10)

        # Packed before the chart so it keeps its space at the bottom and the
        # chart takes whatever room is left.
        self.community = tk.Frame(self, bg=BG_COLOR)
        self.community.pack(side="bottom", fill="x", padx=20, pady=(0, 15))

        self.chart_container = tk.Frame(self, bg=BG_COLOR)
        self.chart_container.pack(fill="both", expand=True, padx=20, pady=10)

        self.apply_language()

    def apply_language(self):
        app = self.app
        self.back_btn.config(text=tr(app, "back_btn"))
        self.title_label.config(text=tr(app, "progress_title"))

    def _render_community(self):
        """Rank card, top learners and a you-vs-average comparison.
        A failure here must never break the rest of the progress page."""
        app = self.app
        for w in self.community.winfo_children():
            w.destroy()
        try:
            info = dm.get_community_standings(app.current_user)
        except Exception:
            import traceback
            traceback.print_exc()
            return
        if not info:
            return

        me = info["me"]
        card = tk.Frame(self.community, bg="white",
                        highlightbackground="#dcdde1", highlightthickness=1)
        card.pack(fill="x")
        for col in range(3):
            card.columnconfigure(col, weight=1, uniform="community")

        # ---- left: rank headline and the nudge message ----
        left = tk.Frame(card, bg="white")
        left.grid(row=0, column=0, sticky="nsew", padx=15, pady=10)
        tk.Label(left, text=tr(app, "community_title"), font=("Helvetica", 11, "bold"),
                 bg="white", fg="#7f8c8d").pack(anchor="w")
        tk.Label(left, text=tr(app, "community_rank",
                               rank=num(app, info["rank"]), total=num(app, info["total_users"])),
                 font=("Helvetica", 14, "bold"), bg="white", fg=BTN_COLOR,
                 wraplength=300, justify="left").pack(anchor="w", pady=(4, 0))
        if info["total_users"] > 1:
            tk.Label(left, text=tr(app, "community_top_pct", pct=num(app, info["top_percent"])),
                     font=("Helvetica", 11), bg="white", fg="#27ae60").pack(anchor="w")

        if info["total_users"] == 1:
            nudge = tr(app, "community_alone")
        elif info["next_above"] is None:
            nudge = tr(app, "community_first")
        else:
            nudge = tr(app, "community_gap", gap=num(app, info["xp_to_pass"]),
                       name=info["next_above"]["username"])
        tk.Label(left, text=nudge, font=("Helvetica", 11), bg="white", fg="#555",
                 wraplength=300, justify="left").pack(anchor="w", pady=(8, 0))

        # ---- middle: top learners (you are always shown, even outside the top 5) ----
        mid = tk.Frame(card, bg="white")
        mid.grid(row=0, column=1, sticky="nsew", padx=15, pady=10)
        tk.Label(mid, text=tr(app, "community_top_learners"), font=("Helvetica", 11, "bold"),
                 bg="white", fg="#7f8c8d").pack(anchor="w")

        medals = {1: "🥇", 2: "🥈", 3: "🥉"}
        shown = list(info["top"])
        if not any(r["username"] == me["username"] for r in shown):
            shown.append(None)      # "..." separator
            shown.append(me)
        for r in shown:
            if r is None:
                tk.Label(mid, text="⋮", font=("Helvetica", 10), bg="white",
                         fg="#aaa").pack(anchor="w", padx=6)
                continue
            is_me = r["username"] == me["username"]
            row_bg = "#eaf3fb" if is_me else "white"
            row = tk.Frame(mid, bg=row_bg)
            row.pack(fill="x", pady=1)
            badge = medals.get(r["rank"], f"#{num(app, r['rank'])}")
            tk.Label(row, text=badge, width=4, anchor="w", font=("Helvetica", 10),
                     bg=row_bg, fg="#333").pack(side="left")
            name = r["username"] if len(r["username"]) <= 16 else r["username"][:15] + "…"
            if is_me:
                name += f" ({tr(app, 'community_you')})"
            tk.Label(row, text=name, anchor="w", font=("Helvetica", 10, "bold" if is_me else "normal"),
                     bg=row_bg, fg="#333").pack(side="left")
            tk.Label(row, text=f"{num(app, r['xp'])} {tr(app, 'xp_label')}",
                     font=("Helvetica", 10), bg=row_bg, fg="#555").pack(side="right", padx=4)

        # ---- right: you vs the average learner ----
        right = tk.Frame(card, bg="white")
        right.grid(row=0, column=2, sticky="nsew", padx=15, pady=10)
        tk.Label(right, text=tr(app, "community_vs_avg"), font=("Helvetica", 11, "bold"),
                 bg="white", fg="#7f8c8d").pack(anchor="w")

        comparisons = [
            (tr(app, "xp_label"), me["xp"], info["avg_xp"], ""),
            (tr(app, "lessons_completed_label"), info["my_lessons_pct"], info["avg_lessons_pct"], "%"),
            (tr(app, "streak_label"), me["streak"], info["avg_streak"], ""),
        ]
        for label, mine, avg, suffix in comparisons:
            ahead = mine >= avg
            arrow, color = ("▲", "#27ae60") if ahead else ("▼", "#e67e22")
            tk.Label(right, text=f"{arrow} {label}: {num(app, mine)}{suffix}  "
                                 f"({tr(app, 'community_avg')} {num(app, avg)}{suffix})",
                     font=("Helvetica", 10), bg="white", fg=color,
                     anchor="w", justify="left").pack(anchor="w", pady=2)

    def on_show(self):
        self.app.refresh_data()
        self.apply_language()
        app = self.app
        user = app.get_current_user_data()
        data = {
            "lessons": dm.get_lessons(),
            "quizzes": [q for m in ("python", "c", "cpp")
                        for q in dm.get_quizzes_by_module(None, m)],
            "users": {app.current_user: user},
        }

        pct = dm.get_progress_percent(data, app.current_user)
        level = dm.get_level(user["xp"])
        self.stats_label.config(
            text=f"{tr(app, 'lessons_completed_label')}: {pct}%   |   {tr(app, 'xp_label')}: {user['xp']}   |   "
                 f"{tr(app, 'level_label')}: {level}   |   {tr(app, 'streak_label')}: {user['streak']} {tr(app, 'days_label')}"
        )

        for widget in self.chart_container.winfo_children():
            widget.destroy()

        chart_widget = progress_chart.build_progress_chart(self.chart_container, data, user)
        chart_widget.pack(fill="both", expand=True)

        self._render_community()


class CertificateScreen(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG_COLOR)
        self.app = app

        top = tk.Frame(self, bg=BG_COLOR)
        top.pack(fill="x", pady=15, padx=20)
        self.back_btn = tk.Button(top, command=lambda: app.show_frame("HomeScreen"))
        self.back_btn.pack(side="left")
        self.title_label = tk.Label(top, font=("Helvetica", 20, "bold"),
                                     bg=BG_COLOR, fg=ACCENT_COLOR)
        self.title_label.pack(side="left", padx=20)
        LanguageToggle(top, app, on_change=self.on_show).pack(side="right")

        self.info_label = tk.Label(self, font=("Helvetica", 13), bg=BG_COLOR, fg="#333",
                                    wraplength=900, justify="left")
        self.info_label.pack(pady=30, padx=20)

        self.gen_btn = tk.Button(self, bg="#e67e22", fg="white",
                                  font=("Helvetica", 13, "bold"), command=self.generate)
        self.gen_btn.pack(pady=10)

        self.path_label = tk.Label(self, font=("Helvetica", 11), bg=BG_COLOR, fg="#555")
        self.path_label.pack(pady=10)

        self.apply_language()

    def apply_language(self):
        app = self.app
        self.back_btn.config(text=tr(app, "back_btn"))
        self.title_label.config(text=tr(app, "certificate_title"))
        self.gen_btn.config(text=tr(app, "generate_cert_btn"))

    def on_show(self):
        self.app.refresh_data()
        self.apply_language()
        app = self.app
        user = app.get_current_user_data()
        total = len(dm.get_lessons())
        done = len(user["completed_lessons"])

        if done >= total and total > 0:
            self.info_label.config(text=tr(app, "cert_congrats_msg"))
            self.gen_btn.config(state="normal")
        else:
            self.info_label.config(text=tr(app, "cert_incomplete_msg", done=done, total=total))
            self.gen_btn.config(state="disabled")

    def generate(self):
        app = self.app
        username = app.current_user
        path = generate_certificate(username, course_title="One Click Learn Fundamentals")
        self.path_label.config(text=tr(app, "saved_to_label", path=path))
        messagebox.showinfo(tr(app, "cert_generated_title"), tr(app, "cert_generated_msg", path=path))


# ---------------------------------------------------------------------------
# Small code editor behaviour for a tk.Text: colours (comments, strings,
# keywords...), 4-space indentation, auto-indent, and auto-closing brackets
# and quotes. Used by the Code Playground.
# ---------------------------------------------------------------------------

INDENT = "    "
BRACKET_PAIRS = {"(": ")", "[": "]", "{": "}"}
QUOTE_CHARS = ('"', "'")
PAIRS = {**BRACKET_PAIRS, '"': '"', "'": "'"}

_PY_KEYWORDS = frozenset(
    "False None True and as assert async await break class continue def del elif else except "
    "finally for from global if import in is lambda nonlocal not or pass raise return try while "
    "with yield".split())
_PY_BUILTINS = frozenset(
    "print input len range int str float bool list dict set tuple open abs sum min max sorted "
    "enumerate zip map filter type isinstance round".split())
_C_KEYWORDS = frozenset(
    "auto break case char const continue default do double else enum extern float for goto if "
    "inline int long register return short signed sizeof static struct switch typedef union "
    "unsigned void volatile while".split())
_CPP_KEYWORDS = _C_KEYWORDS | frozenset(
    "bool catch class delete explicit false friend namespace new operator private protected "
    "public template this throw true try typename using virtual nullptr".split())
_C_BUILTINS = frozenset("printf scanf puts getchar putchar malloc free strlen strcpy strcmp main".split())
_CPP_BUILTINS = _C_BUILTINS | frozenset(
    "cout cin endl string vector map set pair sort swap size push_back".split())
_WORDS = {
    "python": (_PY_KEYWORDS, _PY_BUILTINS),
    "c": (_C_KEYWORDS, _C_BUILTINS),
    "cpp": (_CPP_KEYWORDS, _CPP_BUILTINS),
}

_DQ3 = '"' * 3
_SQ3 = "'" * 3
_PY_TOKEN = re.compile(
    r"(?P<comment>\#[^\n]*)|(?P<string>(?:[rRbBfFuU]{1,2})?(?:"
    + _DQ3 + r"[\s\S]*?(?:" + _DQ3 + r"|\Z)|"
    + _SQ3 + r"[\s\S]*?(?:" + _SQ3 + r"|\Z)|"
    + r'"(?:\\.|[^"\\\n])*(?:"|(?=\n)|\Z)|'
    + r"'(?:\\.|[^'\\\n])*(?:'|(?=\n)|\Z)"
    + r"))")
_C_TOKEN = re.compile(
    r"(?P<comment>//[^\n]*|/\*[\s\S]*?(?:\*/|\Z))"
    r'|(?P<string>"(?:\\.|[^"\\\n])*(?:"|(?=\n)|\Z)'
    r"|'(?:\\.|[^'\\\n])*(?:'|(?=\n)|\Z))"
    r"|(?P<preproc>^[ \t]*\#[ \t]*\w+(?:[ \t]*<[^>\n]*>)?)",
    re.M)
_WORD = re.compile(r"0[xX][0-9a-fA-F]+|[A-Za-z_]\w*|\d+(?:\.\d+)?(?:[eE][+-]?\d+)?")

_TAG_STYLES = [   # later = stronger, so a comment always wins
    ("keyword", {"foreground": "#ff79c6"}),
    ("builtin", {"foreground": "#8be9fd"}),
    ("number", {"foreground": "#bd93f9"}),
    ("preproc", {"foreground": "#ffb86c"}),
    ("string", {"foreground": "#f1fa8c"}),
    ("comment", {"foreground": "#6fbf73"}),
]


class CodeEditor:
    """Gives a tk.Text the feel of a small code editor.

    get_language is a function that returns "python", "c" or "cpp".
    """

    def __init__(self, text, get_language):
        self.text = text
        self.get_language = get_language
        self._job = None
        for name, style in _TAG_STYLES:
            text.tag_configure(name, **style)
        text.tag_configure("comment", font=self._italic_font())
        text.bind("<KeyPress>", self.on_key)
        text.bind("<Return>", self.on_return)
        text.bind("<Tab>", self.on_tab)
        text.bind("<BackSpace>", self.on_backspace)
        for seq in ("<Shift-Tab>", "<ISO_Left_Tab>"):
            try:
                text.bind(seq, self.on_shift_tab)
            except tk.TclError:
                pass
        text.bind("<<Modified>>", self._on_modified)

    def _italic_font(self):
        base = tkfont.Font(font=self.text.cget("font"))
        base.configure(slant="italic")
        self._comment_font = base    # keep a reference so it is not garbage collected
        return base

    # ---------------------------------------------------------- colours
    def _on_modified(self, event=None):
        if self.text.edit_modified():
            self.schedule_highlight()
            self.text.edit_modified(False)

    def schedule_highlight(self):
        if self._job is not None:
            self.text.after_cancel(self._job)
        self._job = self.text.after(40, self.refresh)

    def refresh(self):
        """Colours the whole text again."""
        self._job = None
        text = self.text
        for name, _ in _TAG_STYLES:
            text.tag_remove(name, "1.0", "end")
        code = text.get("1.0", "end-1c")
        lang = self.get_language()
        pattern = _PY_TOKEN if lang == "python" else _C_TOKEN
        spans = [(mt.start(), mt.end(), mt.lastgroup) for mt in pattern.finditer(code)]

        keywords, builtins = _WORDS.get(lang, _WORDS["python"])
        position = 0
        for start, end, _tag in spans + [(len(code), len(code), None)]:
            for word in _WORD.finditer(code, position, start):
                token = word.group()
                if token in keywords:
                    tag = "keyword"
                elif token in builtins:
                    tag = "builtin"
                elif token[0].isdigit():
                    tag = "number"
                else:
                    continue
                text.tag_add(tag, f"1.0+{word.start()}c", f"1.0+{word.end()}c")
            position = end
        for start, end, tag in spans:
            text.tag_add(tag, f"1.0+{start}c", f"1.0+{end}c")

    # ----------------------------------------------------------- helpers
    def _before(self):
        return self.text.get("insert linestart", "insert")

    def _prev(self):
        return self.text.get("insert-1c", "insert")

    def _next(self):
        return self.text.get("insert", "insert+1c")

    def _has_selection(self):
        return bool(self.text.tag_ranges("sel"))

    @staticmethod
    def _plain_ctrl(event):
        """True for Ctrl+key (shortcuts), but not for AltGr which also sets Ctrl."""
        return bool(event.state & 0x4) and not (event.state & (0x8 | 0x80 | 0x20000))

    # --------------------------------------------------------- key events
    def on_key(self, event):
        ch = event.char
        if not ch or len(ch) != 1 or ch < " " or self._plain_ctrl(event):
            return None
        text = self.text

        if ch in PAIRS:
            closer = PAIRS[ch]
            if self._has_selection():                      # wrap the selection
                text.mark_set("wrap_first", text.index("sel.first"))
                text.mark_set("wrap_last", text.index("sel.last"))
                text.mark_gravity("wrap_first", "left")
                text.mark_gravity("wrap_last", "left")
                text.insert("wrap_last", closer)
                text.insert("wrap_first", ch)
                text.tag_remove("sel", "1.0", "end")
                text.mark_set("insert", "wrap_last+1c")
                text.mark_unset("wrap_first", "wrap_last")
                return "break"
            nxt = self._next()
            if ch in QUOTE_CHARS:
                prv = self._prev()
                if nxt == ch:                              # typed the closing quote: step over it
                    text.mark_set("insert", "insert+1c")
                    return "break"
                if prv.isalnum() or prv == "_" or prv == ch or prv == "\\":
                    return None                            # don't, it's, triple quotes
            if nxt and not (nxt.isspace() or nxt in ")]},;:"):
                return None                                # next to a word: only the opener
            text.insert("insert", ch + closer)
            text.mark_set("insert", "insert-1c")
            return "break"

        if ch in BRACKET_PAIRS.values():
            if self._next() == ch:                         # typed the closer that is already there
                text.mark_set("insert", "insert+1c")
                return "break"
            if ch == "}" and self.get_language() != "python":
                before = self._before()
                after = text.get("insert", "insert lineend")
                if before and not before.strip() and not after.strip():
                    # '}' on an empty indented line. If the editor already put a '}' on the
                    # next line, just move onto it instead of typing a second one.
                    next_line = int(text.index("insert").split(".")[0]) + 1
                    next_text = text.get(f"{next_line}.0", f"{next_line}.end")
                    next_indent = len(next_text) - len(next_text.lstrip())
                    if next_text.strip().startswith("}") and next_indent == max(len(before) - 4, 0):
                        text.delete("insert linestart", f"{next_line}.0")
                        text.mark_set("insert", f"insert linestart+{next_indent + 1}c")
                        return "break"
                    text.delete(f"insert-{len(before) % 4 or 4}c", "insert")   # one level left
            return None
        return None

    def on_return(self, event):
        text = self.text
        if self._has_selection():
            text.delete("sel.first", "sel.last")
        before = self._before()
        indent = before[: len(before) - len(before.lstrip(" \t"))].replace("\t", INDENT)
        code = before.rstrip()
        prv, nxt = self._prev(), self._next()
        lang = self.get_language()

        extra = ""
        if lang == "python":
            if code.endswith(":"):
                extra = INDENT
            elif re.match(r"\s*(return|pass|break|continue|raise)\b", code) and len(indent) >= 4:
                indent = indent[:-4]            # this block is finished, go one level back
        elif code.endswith("{"):
            extra = INDENT

        if prv in BRACKET_PAIRS and nxt == BRACKET_PAIRS[prv]:
            text.insert("insert", "\n" + indent + INDENT + "\n" + indent)
            text.mark_set("insert", "insert-1l lineend")
        else:
            text.insert("insert", "\n" + indent + extra)
        text.see("insert")
        return "break"

    def on_tab(self, event):
        text = self.text
        if self._has_selection():
            self._shift_lines(+1)
        else:
            column = int(text.index("insert").split(".")[1])
            text.insert("insert", " " * (4 - column % 4))
        return "break"

    def on_shift_tab(self, event):
        self._shift_lines(-1)
        return "break"

    def _shift_lines(self, direction):
        """Indent (+1) or un-indent (-1) the selected lines, or the current line."""
        text = self.text
        if self._has_selection():
            first = int(text.index("sel.first").split(".")[0])
            last_index = text.index("sel.last")
            last = int(last_index.split(".")[0])
            if last_index.endswith(".0") and last > first:
                last -= 1
        else:
            first = last = int(text.index("insert").split(".")[0])
        for line in range(first, last + 1):
            start = f"{line}.0"
            if direction > 0:
                if text.get(start, f"{line}.end").strip():
                    text.insert(start, INDENT)
            else:
                lead = text.get(start, f"{line}.end")
                spaces = len(lead) - len(lead.lstrip(" "))
                if spaces:
                    text.delete(start, f"{line}.{min(4, spaces)}")
                elif lead.startswith("\t"):
                    text.delete(start, f"{line}.1")
        if self._has_selection() or last > first:
            text.tag_remove("sel", "1.0", "end")
            text.tag_add("sel", f"{first}.0", f"{last}.end")

    def on_backspace(self, event):
        text = self.text
        if self._has_selection() or self._plain_ctrl(event):
            return None
        prv, nxt = self._prev(), self._next()
        if prv and nxt and PAIRS.get(prv) == nxt:          # between () [] {} "" '' : remove both
            text.delete("insert-1c", "insert+1c")
            return "break"
        before = self._before()
        if before and not before.strip(" "):               # inside the indent: step back 4 spaces
            text.delete(f"insert-{len(before) % 4 or 4}c", "insert")
            return "break"
        return None


class PlaygroundScreen(tk.Frame):
    """Free-form code editor: pick ANY supported language and write ANY code,
    not tied to a specific lesson. Has an input box (stdin) like an online judge."""

    MAX_OUTPUT_CHARS = 20000

    def __init__(self, parent, app):
        super().__init__(parent, bg=BG_COLOR)
        self.app = app

        top = tk.Frame(self, bg=BG_COLOR)
        top.pack(fill="x", pady=10, padx=20)
        self.back_btn = tk.Button(top, command=lambda: app.show_frame("HomeScreen"))
        self.back_btn.pack(side="left")
        self.title_label = tk.Label(top, font=("Helvetica", 20, "bold"),
                                     bg=BG_COLOR, fg=ACCENT_COLOR)
        self.title_label.pack(side="left", padx=20)
        LanguageToggle(top, app, on_change=self.apply_language).pack(side="right")

        lang_frame = tk.Frame(self, bg=BG_COLOR)
        lang_frame.pack(fill="x", padx=20, pady=(5, 0))
        self.language_field_label = tk.Label(lang_frame, font=("Helvetica", 11, "bold"),
                                              bg=BG_COLOR, fg=ACCENT_COLOR)
        self.language_field_label.pack(side="left")

        self.language_var = tk.StringVar(value="python")
        self.language_dropdown = ttk.Combobox(lang_frame, textvariable=self.language_var,
                                               values=LANGUAGES, state="readonly", width=12,
                                               font=("Helvetica", 11))
        self.language_dropdown.pack(side="left", padx=10)
        self.language_dropdown.bind("<<ComboboxSelected>>", self.on_language_change)

        code_frame = tk.Frame(self, bg=BG_COLOR)
        code_frame.pack(fill="both", expand=True, padx=20, pady=(10, 10))
        code_frame.grid_rowconfigure(0, weight=1)
        code_frame.grid_columnconfigure(0, weight=1)
        code_font = tkfont.Font(family="Consolas", size=12)
        self.code_box = tk.Text(code_frame, height=14, font=code_font, bg="#2d2d2d", fg="#f8f8f2",
                                 insertbackground="white", undo=True, wrap="none",
                                 tabs=(code_font.measure(" ") * 4,),
                                 selectbackground="#44475a", inactiveselectbackground="#44475a")
        self.code_box.grid(row=0, column=0, sticky="nsew")
        y_scroll = ttk.Scrollbar(code_frame, orient="vertical", command=self.code_box.yview)
        x_scroll = ttk.Scrollbar(code_frame, orient="horizontal", command=self.code_box.xview)
        self.code_box.config(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll.grid(row=1, column=0, sticky="ew")
        self.editor = CodeEditor(self.code_box, self.language_var.get)

        btn_frame = tk.Frame(self, bg=BG_COLOR)
        btn_frame.pack(fill="x", padx=20)
        self.run_btn = tk.Button(btn_frame, bg="#27ae60", fg="white",
                                  font=("Helvetica", 11, "bold"), command=self.run_code)
        self.run_btn.pack(side="left")

        self.reset_btn = tk.Button(btn_frame, command=self.reset_code, font=("Helvetica", 11))
        self.reset_btn.pack(side="left", padx=10)

        # Input (stdin) on the left, output on the right, like an online judge
        io_frame = tk.Frame(self, bg=BG_COLOR)
        io_frame.pack(fill="both", expand=True, padx=20, pady=(10, 15))
        io_frame.grid_columnconfigure(0, weight=1, uniform="io")
        io_frame.grid_columnconfigure(1, weight=1, uniform="io")
        io_frame.grid_rowconfigure(1, weight=1)

        self.input_title_label = tk.Label(io_frame, font=("Helvetica", 11, "bold"),
                                           bg=BG_COLOR, fg=ACCENT_COLOR)
        self.input_title_label.grid(row=0, column=0, sticky="w")
        self.output_title_label = tk.Label(io_frame, font=("Helvetica", 11, "bold"),
                                            bg=BG_COLOR, fg=ACCENT_COLOR)
        self.output_title_label.grid(row=0, column=1, sticky="w", padx=(10, 0))

        self.input_box = tk.Text(io_frame, height=7, font=("Consolas", 11), bg="#2d2d2d",
                                  fg="#f8f8f2", insertbackground="white", undo=True)
        self.input_box.grid(row=1, column=0, sticky="nsew", pady=(5, 0))
        self.output_box = tk.Text(io_frame, height=7, font=("Consolas", 11), bg="#1e1e1e", fg="#00ff88")
        self.output_box.grid(row=1, column=1, sticky="nsew", pady=(5, 0), padx=(10, 0))
        self.output_box.config(state="disabled")

        self._load_sample()
        self.apply_language()

    def apply_language(self):
        app = self.app
        self.back_btn.config(text=tr(app, "back_btn"))
        self.title_label.config(text=tr(app, "playground_title"))
        self.language_field_label.config(text=tr(app, "language_field_label"))
        self.run_btn.config(text=tr(app, "run_code_btn"))
        self.reset_btn.config(text=tr(app, "reset_btn"))
        self.input_title_label.config(text=tr(app, "playground_input_label"))
        self.output_title_label.config(text=tr(app, "output_label"))

    def _load_sample(self):
        self.code_box.delete("1.0", tk.END)
        self.code_box.insert(tk.END, DEFAULT_SNIPPETS[self.language_var.get()])
        self.input_box.delete("1.0", tk.END)
        self.code_box.edit_reset()
        self.editor.refresh()

    def on_language_change(self, event=None):
        self._load_sample()

    def reset_code(self):
        self._load_sample()

    def run_code(self):
        code = self.code_box.get("1.0", "end-1c")
        stdin_text = self.input_box.get("1.0", "end-1c")
        language = self.language_var.get()

        self._set_output(tr(self.app, "running_code_msg", language=language))
        self.run_btn.config(state="disabled")
        threading.Thread(target=self._run_code_thread, args=(language, code, stdin_text),
                         daemon=True).start()

    def _run_code_thread(self, language, code, stdin_text):
        result = code_runner.run_code(language, code, stdin_text)
        self.after(0, self._show_run_result, result)

    def _show_run_result(self, result):
        output = result["output"]
        if result["success"]:
            self._set_output(output or tr(self.app, "no_output_msg"))
        else:
            # whatever the program printed before it failed, then the error
            gap = "\n" if output and not output.endswith("\n") else ""
            self._set_output(output + gap + tr(self.app, "error_prefix") + result["error"])
        self.run_btn.config(state="normal")

    def _set_output(self, text):
        if len(text) > self.MAX_OUTPUT_CHARS:
            text = text[: self.MAX_OUTPUT_CHARS] + tr(self.app, "output_cut_msg")
        self.output_box.config(state="normal")
        self.output_box.delete("1.0", tk.END)
        self.output_box.insert(tk.END, text)
        self.output_box.config(state="disabled")


class ContestListScreen(tk.Frame):
    """Shows all contests for the current module, with a lock/unlock state
    based on how many lessons of that module the user has completed
    (a new contest unlocks every 4 completed lessons)."""

    def __init__(self, parent, app):
        super().__init__(parent, bg=BG_COLOR)
        self.app = app

        top = tk.Frame(self, bg=BG_COLOR)
        top.pack(fill="x", pady=15, padx=20)
        self.back_btn = tk.Button(top, command=lambda: app.show_frame("LessonListScreen"))
        self.back_btn.pack(side="left")
        self.title_label = tk.Label(top, font=("Helvetica", 20, "bold"), bg=BG_COLOR, fg=ACCENT_COLOR)
        self.title_label.pack(side="left", padx=20)
        LanguageToggle(top, app, on_change=self.on_show).pack(side="right")

        search_frame = tk.Frame(self, bg=BG_COLOR)
        search_frame.pack(fill="x", padx=20, pady=(0, 5))
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *args: self.render_contests())
        self.search_entry = tk.Entry(search_frame, textvariable=self.search_var,
                                      font=("Helvetica", 12), relief="solid", bd=1)
        self.search_entry.pack(fill="x", ipady=6)
        self.clear_search_btn = tk.Button(search_frame, text="✕", font=("Helvetica", 10),
                                           bg=BG_COLOR, bd=0, cursor="hand2",
                                           command=lambda: self.search_var.set(""))
        self.clear_search_btn.place(in_=self.search_entry, relx=1.0, rely=0.5,
                                     anchor="e", x=-6)

        self.list_container = tk.Frame(self, bg=BG_COLOR)
        self.list_container.pack(fill="both", expand=True, padx=20, pady=10)

        self.apply_language()

    def apply_language(self):
        app = self.app
        self.back_btn.config(text=tr(app, "back_btn"))
        self.title_label.config(text=tr(app, "contest_list_title"))
        self._set_placeholder()

    def _set_placeholder(self):
        placeholder = tr(self.app, "search_contests_placeholder")
        current = self.search_var.get()
        if not current or current == getattr(self, "_placeholder_text", None):
            self._suppress_filter = True
            self.search_var.set(placeholder)
            self._suppress_filter = False
        self._placeholder_text = placeholder
        self.search_entry.config(fg="#999999")
        self.search_entry.bind("<FocusIn>", self._clear_placeholder)
        self.search_entry.bind("<FocusOut>", self._restore_placeholder)

    def _clear_placeholder(self, event=None):
        if self.search_var.get() == self._placeholder_text:
            self.search_var.set("")
            self.search_entry.config(fg="black")

    def _restore_placeholder(self, event=None):
        if not self.search_var.get():
            self._set_placeholder()

    def on_show(self):
        app = self.app
        app.refresh_data()
        self.apply_language()
        self.all_contests = dm.get_contests_by_module(app.contests, app.current_module)
        self.render_contests()

    def render_contests(self):
        if getattr(self, "_suppress_filter", False):
            return
        app = self.app
        raw = self.search_var.get().strip()
        placeholder = (getattr(self, "_placeholder_text", None) or "").strip()
        # The grey hint text in the box is not a search
        query = "" if raw == placeholder else raw.lower()

        for widget in self.list_container.winfo_children():
            widget.destroy()

        contests = getattr(self, "all_contests", [])
        shown = 0
        for contest in contests:
            title = contest["title_bn"] if app.language == "bn" else contest["title_en"]
            if query and query not in title.lower() \
                    and query not in contest["title_en"].lower() \
                    and query not in contest["title_bn"].lower():
                continue
            shown += 1
            row = tk.Frame(self.list_container, bg="white", padx=15, pady=12,
                            highlightbackground="#ddd", highlightthickness=1)
            row.pack(fill="x", pady=6)

            unlocked = dm.is_contest_unlocked(app.data, app.current_user, contest)

            tk.Label(row, text=title, font=("Helvetica", 14, "bold"),
                     bg="white", fg=ACCENT_COLOR).pack(side="left")

            if unlocked:
                solved = dm.get_solved_count_in_contest(app.data, app.current_user, contest)
                total = len(contest["problems"])
                status_text = tr(app, "unlocked_label") + "   |   " + \
                    tr(app, "problems_solved_label", solved=solved, total=total)
                status_color = "#27ae60"
                cmd = lambda c=contest: self.open_contest(c)
            else:
                done = dm.get_completed_lesson_count_in_module(app.data, app.current_user, contest["module"])
                remaining = max(0, contest["unlock_after_lessons"] - done)
                status_text = tr(app, "locked_label", n=remaining)
                status_color = "#999"
                cmd = None

            tk.Label(row, text=status_text, font=("Helvetica", 10), bg="white", fg=status_color).pack(side="left", padx=15)

            btn = tk.Button(row, text="→", font=("Helvetica", 12, "bold"), bg=BTN_COLOR, fg="white",
                             width=4, state="normal" if unlocked else "disabled",
                             command=cmd if cmd else (lambda: None))
            btn.pack(side="right")

        if query and shown == 0:
            tk.Label(self.list_container, text=tr(app, "no_results_msg"),
                     font=("Helvetica", 12), bg=BG_COLOR, fg="#999").pack(pady=20)

    def open_contest(self, contest):
        self.app.current_contest = contest
        contest_frame = self.app.frames["ContestScreen"]
        contest_frame.on_show()
        self.app.show_frame("ContestScreen")


class ContestScreen(tk.Frame):
    """Lists the Easy / Medium / Hard problems inside one unlocked contest."""

    def __init__(self, parent, app):
        super().__init__(parent, bg=BG_COLOR)
        self.app = app

        top = tk.Frame(self, bg=BG_COLOR)
        top.pack(fill="x", pady=15, padx=20)
        self.back_btn = tk.Button(top, command=lambda: app.show_frame("ContestListScreen"))
        self.back_btn.pack(side="left")
        self.title_label = tk.Label(top, font=("Helvetica", 20, "bold"), bg=BG_COLOR, fg=ACCENT_COLOR)
        self.title_label.pack(side="left", padx=20)
        LanguageToggle(top, app, on_change=self.on_show).pack(side="right")
        self.leaderboard_btn = tk.Button(top, bg="#fdf3c7", fg="#a67c00",
                                          font=("Helvetica", 10, "bold"), command=self.open_leaderboard)
        self.leaderboard_btn.pack(side="right", padx=10)

        self.time_status_label = tk.Label(self, font=("Helvetica", 11, "bold"), bg=BG_COLOR)
        self.time_status_label.pack(padx=20, anchor="w")

        self.list_container = tk.Frame(self, bg=BG_COLOR)
        self.list_container.pack(fill="both", expand=True, padx=20, pady=10)

        self.apply_language()

    def apply_language(self):
        self.back_btn.config(text=tr(self.app, "back_btn"))
        self.leaderboard_btn.config(text=tr(self.app, "leaderboard_btn"))

    def open_leaderboard(self):
        contest = self.app.current_contest
        if not contest:
            return
        leaderboard_frame = self.app.frames["LeaderboardScreen"]
        leaderboard_frame.on_show()
        self.app.show_frame("LeaderboardScreen")

    DIFFICULTY_COLORS = {"easy": "#d4f4dd", "medium": "#fde3c7", "hard": "#fadbd8"}
    DIFFICULTY_TEXT_COLORS = {"easy": "#1e7a3d", "medium": "#b3620a", "hard": "#a3281f"}

    def on_show(self):
        app = self.app
        app.refresh_data()
        self.apply_language()
        contest = app.current_contest
        if not contest:
            return

        # Starts this user's 7-day submission timer the first time they open
        # this contest. Does nothing if it was already started earlier.
        dm.start_contest_if_needed(app.data, app.current_user, contest["id"])
        app.refresh_data()

        title = contest["title_bn"] if app.language == "bn" else contest["title_en"]
        self.title_label.config(text=title)

        time_status = dm.get_contest_time_status(app.data, app.current_user, contest["id"])
        if time_status["expired"]:
            self.time_status_label.config(text=tr(app, "contest_expired_msg"), fg="#c0392b")
        else:
            self.time_status_label.config(
                text=tr(app, "contest_days_remaining", days=time_status["days_remaining"]), fg="#e67e22")

        for widget in self.list_container.winfo_children():
            widget.destroy()

        for problem in contest["problems"]:
            row = tk.Frame(self.list_container, bg="white", padx=15, pady=12,
                            highlightbackground="#ddd", highlightthickness=1, cursor="hand2")
            row.pack(fill="x", pady=6)

            p_title = problem["title_bn"] if app.language == "bn" else problem["title_en"]
            diff_key = f"difficulty_{problem['difficulty']}"
            diff_text = tr(app, diff_key)
            diff_bg = self.DIFFICULTY_COLORS.get(problem["difficulty"], "#eeeeee")
            diff_fg = self.DIFFICULTY_TEXT_COLORS.get(problem["difficulty"], "#555")

            solved = dm.is_problem_solved(app.data, app.current_user, problem["id"])
            solved_text = tr(app, "solved_mark") if solved else tr(app, "not_solved_mark")

            left = tk.Frame(row, bg="white")
            left.pack(side="left", fill="x", expand=True)
            tk.Label(left, text=p_title, font=("Helvetica", 13, "bold"), bg="white", fg=ACCENT_COLOR).pack(anchor="w")
            tag_frame = tk.Frame(left, bg="white")
            tag_frame.pack(anchor="w", pady=(3, 0))
            tk.Label(tag_frame, text=diff_text, font=("Helvetica", 9, "bold"), bg=diff_bg, fg=diff_fg,
                     padx=8, pady=2).pack(side="left")
            tk.Label(tag_frame, text="   " + solved_text, font=("Helvetica", 9),
                     bg="white", fg="#27ae60" if solved else "#999").pack(side="left")

            for widget in (row, left):
                widget.bind("<Button-1>", lambda e, p=problem: self.open_problem(p))

            arrow = tk.Label(row, text="→", font=("Helvetica", 14, "bold"), bg="white", fg=BTN_COLOR)
            arrow.pack(side="right")
            arrow.bind("<Button-1>", lambda e, p=problem: self.open_problem(p))

    def open_problem(self, problem):
        self.app.current_problem = problem
        problem_frame = self.app.frames["ProblemScreen"]
        problem_frame.load_problem(problem)
        self.app.show_frame("ProblemScreen")


class ProblemScreen(tk.Frame):
    """Problem statement + a multi-language code editor. Submitting runs the
    code against ALL of the problem's test cases (via code_runner.run_test_cases)
    and marks the problem solved (awarding XP once) only if every case passes."""

    def __init__(self, parent, app):
        super().__init__(parent, bg=BG_COLOR)
        self.app = app
        self.current_problem = None
        self.contest_expired = False

        top = tk.Frame(self, bg=BG_COLOR)
        top.pack(fill="x", pady=10, padx=20)
        self.back_btn = tk.Button(top, command=lambda: app.show_frame("ContestScreen"))
        self.back_btn.pack(side="left")
        LanguageToggle(top, app, on_change=self.apply_language).pack(side="right")

        self.title_label = tk.Label(self, font=("Helvetica", 17, "bold"), bg=BG_COLOR, fg=ACCENT_COLOR)
        self.title_label.pack(pady=(5, 0), padx=20, anchor="w")

        self.time_status_label = tk.Label(self, font=("Helvetica", 10, "bold"), bg=BG_COLOR)
        self.time_status_label.pack(padx=20, pady=(2, 0), anchor="w")

        self.diff_label = tk.Label(self, font=("Helvetica", 10, "bold"), fg="white", padx=8, pady=2)
        self.diff_label.pack(padx=20, pady=(4, 8), anchor="w")

        self.description_label = tk.Label(self, font=("Helvetica", 12), bg=BG_COLOR, fg="#333",
                                           wraplength=930, justify="left")
        self.description_label.pack(pady=(0, 10), padx=20, anchor="w")

        lang_frame = tk.Frame(self, bg=BG_COLOR)
        lang_frame.pack(fill="x", padx=20, pady=(0, 5))
        self.language_field_label = tk.Label(lang_frame, font=("Helvetica", 11, "bold"),
                                              bg=BG_COLOR, fg=ACCENT_COLOR)
        self.language_field_label.pack(side="left")
        self.language_var = tk.StringVar(value="python")
        self.language_dropdown = ttk.Combobox(lang_frame, textvariable=self.language_var,
                                               values=LANGUAGES, state="readonly", width=12,
                                               font=("Helvetica", 11))
        self.language_dropdown.pack(side="left", padx=10)
        self.language_dropdown.bind("<<ComboboxSelected>>", self.on_language_change)

        self.code_box = tk.Text(self, height=10, font=("Consolas", 12), bg="#2d2d2d", fg="#f8f8f2",
                                 insertbackground="white")
        self.code_box.pack(fill="both", expand=True, padx=20, pady=(5, 10))

        self.submit_btn = tk.Button(self, bg="#27ae60", fg="white",
                                     font=("Helvetica", 12, "bold"), command=self.submit)
        self.submit_btn.pack(padx=20, anchor="w")

        self.results_box = tk.Text(self, height=8, font=("Consolas", 10), bg="#1e1e1e", fg="#00ff88")
        self.results_box.pack(fill="both", expand=True, padx=20, pady=(10, 15))
        self.results_box.config(state="disabled")

        self.apply_language()

    def apply_language(self):
        app = self.app
        self.back_btn.config(text=tr(app, "back_btn"))
        self.language_field_label.config(text=tr(app, "language_field_label"))
        self.submit_btn.config(text=tr(app, "submit_btn"))
        if self.current_problem:
            self._render_problem_text()
            self._render_time_status()

    DIFFICULTY_COLORS = {"easy": "#d4f4dd", "medium": "#fde3c7", "hard": "#fadbd8"}
    DIFFICULTY_TEXT_COLORS = {"easy": "#1e7a3d", "medium": "#b3620a", "hard": "#a3281f"}

    def _render_problem_text(self):
        app = self.app
        problem = self.current_problem
        title = problem["title_bn"] if app.language == "bn" else problem["title_en"]
        desc = problem["description_bn"] if app.language == "bn" else problem["description_en"]
        self.title_label.config(text=title)
        self.diff_label.config(text=tr(app, f"difficulty_{problem['difficulty']}"),
                                bg=self.DIFFICULTY_COLORS.get(problem["difficulty"], "#eeeeee"),
                                fg=self.DIFFICULTY_TEXT_COLORS.get(problem["difficulty"], "#555"))
        self.description_label.config(text=desc)

    def _render_time_status(self):
        """Shows days-remaining / expired text and enables or disables the
        Submit button based on this user's 7-day window for the CURRENT contest."""
        app = self.app
        contest = app.current_contest
        if not contest:
            return
        time_status = dm.get_contest_time_status(app.data, app.current_user, contest["id"])
        self.contest_expired = time_status["expired"]
        if time_status["expired"]:
            self.time_status_label.config(text=tr(app, "contest_deadline_expired_short"), fg="#c0392b")
            self.submit_btn.config(state="disabled")
        else:
            days = time_status["days_remaining"] if time_status["days_remaining"] is not None else "?"
            self.time_status_label.config(text=tr(app, "contest_days_remaining", days=days), fg="#e67e22")
            self.submit_btn.config(state="normal")

    def load_problem(self, problem):
        self.current_problem = problem
        self.language_var.set("python")
        self.code_box.delete("1.0", tk.END)
        self.code_box.insert(tk.END, DEFAULT_SNIPPETS["python"])
        self._set_results("")
        self._render_problem_text()
        self._render_time_status()

    def on_language_change(self, event=None):
        self.code_box.delete("1.0", tk.END)
        self.code_box.insert(tk.END, DEFAULT_SNIPPETS[self.language_var.get()])

    def submit(self):
        app = self.app
        contest = app.current_contest
        time_status = dm.get_contest_time_status(app.data, app.current_user, contest["id"])
        if time_status["expired"]:
            self._render_time_status()
            messagebox.showwarning(tr(app, "contest_deadline_expired_short"), tr(app, "contest_expired_msg"))
            return

        code = self.code_box.get("1.0", tk.END)
        language = self.language_var.get()
        self.submit_btn.config(state="disabled")
        self._set_results(tr(self.app, "running_code_msg", language=language))
        threading.Thread(target=self._submit_thread, args=(language, code), daemon=True).start()

    def _submit_thread(self, language, code):
        problem = self.current_problem
        results = code_runner.run_test_cases(language, code, problem["test_cases"])
        self.after(0, self._show_submit_results, results)

    def _show_submit_results(self, results):
        app = self.app
        contest = app.current_contest
        lines = []
        all_passed = all(r["passed"] for r in results)

        # Log this attempt (pass or fail) for the leaderboard's penalty/attempt
        # tracking, and store the code itself so the admin's plagiarism
        # checker can compare solutions across students.
        dm.record_submission(app.data, app.current_user, contest["id"],
                              self.current_problem["id"], all_passed,
                              code=self.code_box.get("1.0", tk.END),
                              language=self.language_var.get())
        app.refresh_data()

        for i, r in enumerate(results, start=1):
            status = tr(app, "passed_label") if r["passed"] else tr(app, "failed_label")
            lines.append(f"{tr(app, 'test_case_label', n=i)}: {status}")
            if not r["passed"]:
                lines.append(f"  {tr(app, 'input_label')}: {r['input']}")
                lines.append(f"  {tr(app, 'expected_label')}: {r['expected']}")
                lines.append(f"  {tr(app, 'your_output_label')}: {r['actual']}")
                if r["error"]:
                    lines.append(f"  {tr(app, 'error_prefix')}{r['error']}")

        if all_passed:
            already_solved = dm.is_problem_solved(app.data, app.current_user, self.current_problem["id"])
            dm.mark_problem_solved(app.data, app.current_user, self.current_problem["id"],
                                    self.current_problem["xp_reward"])
            app.refresh_data()
            lines.append("")
            lines.append(tr(app, "all_tests_passed_msg"))
            self._set_results("\n".join(lines))
            if already_solved:
                messagebox.showinfo(tr(app, "problem_solved_title"), tr(app, "already_solved_msg"))
            else:
                messagebox.showinfo(tr(app, "problem_solved_title"),
                                     tr(app, "problem_solved_msg", xp=self.current_problem["xp_reward"]))
        else:
            lines.append("")
            lines.append(tr(app, "some_tests_failed_msg"))
            self._set_results("\n".join(lines))

        self._render_time_status()  # re-enables submit_btn only if still within the 7-day window

    def _set_results(self, text):
        self.results_box.config(state="normal")
        self.results_box.delete("1.0", tk.END)
        self.results_box.insert(tk.END, text)
        self.results_box.config(state="disabled")


class LeaderboardScreen(tk.Frame):
    """ICPC-style ranking table for one contest: Rank, Username, Score,
    Penalty, then one color-coded column per problem showing solve time
    (green) or wrong-attempt count (red) — like a Codeforces/vjudge standings
    page. Scrollable vertically since the student list can grow."""

    DIFFICULTY_COLORS = {"easy": "#d4f4dd", "medium": "#fde3c7", "hard": "#fadbd8"}
    DIFFICULTY_TEXT_COLORS = {"easy": "#1e7a3d", "medium": "#b3620a", "hard": "#a3281f"}
    SOLVED_BG = "#e5f8ec"
    SOLVED_FG = "#1e7a3d"
    ATTEMPTED_BG = "#fdecea"
    ATTEMPTED_FG = "#c0392b"
    UNTOUCHED_BG = "#f0f1f4"
    UNTOUCHED_FG = "#aaaaaa"
    ROW_BG = "white"
    ME_ROW_BG = "#eaf3fb"

    def __init__(self, parent, app):
        super().__init__(parent, bg=BG_COLOR)
        self.app = app

        top = tk.Frame(self, bg=BG_COLOR)
        top.pack(fill="x", pady=15, padx=20)
        self.back_btn = tk.Button(top, command=lambda: app.show_frame("ContestScreen"))
        self.back_btn.pack(side="left")
        self.title_label = tk.Label(top, font=("Helvetica", 18, "bold"), bg=BG_COLOR, fg=ACCENT_COLOR)
        self.title_label.pack(side="left", padx=20)
        LanguageToggle(top, app, on_change=self.on_show).pack(side="right")

        # Scrollable table area
        table_outer = tk.Frame(self, bg=BG_COLOR)
        table_outer.pack(fill="both", expand=True, padx=20, pady=(0, 15))

        self.canvas = tk.Canvas(table_outer, bg=BG_COLOR, highlightthickness=0)
        scrollbar = tk.Scrollbar(table_outer, orient="vertical", command=self.canvas.yview)
        self.table_frame = tk.Frame(self.canvas, bg=BG_COLOR)
        self.table_frame.bind("<Configure>",
                               lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.create_window((0, 0), window=self.table_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.empty_label = tk.Label(self, font=("Helvetica", 12), bg=BG_COLOR, fg="#999")

        self.apply_language()

    def apply_language(self):
        self.back_btn.config(text=tr(self.app, "back_btn"))

    def _fmt_time(self, minutes):
        h, m = divmod(minutes, 60)
        return f"{h}:{m:02d}"

    def on_show(self):
        app = self.app
        app.refresh_data()
        self.apply_language()
        contest = app.current_contest
        if not contest:
            return

        title = contest["title_bn"] if app.language == "bn" else contest["title_en"]
        self.title_label.config(text=f"{tr(app, 'leaderboard_title')}: {title}")

        for widget in self.table_frame.winfo_children():
            widget.destroy()
        self.empty_label.pack_forget()

        rows = dm.get_contest_leaderboard(app.data, contest)
        if not rows:
            self.empty_label.config(text=tr(app, "no_submissions_msg"))
            self.empty_label.pack(pady=30)
            return

        problems = contest["problems"]

        # --- Header row ---
        header_style = {"font": ("Helvetica", 10, "bold"), "bg": BTN_COLOR, "fg": "white",
                         "padx": 8, "pady": 8}
        tk.Label(self.table_frame, text=tr(app, "rank_col"), width=5, **header_style).grid(row=0, column=0, sticky="nsew", padx=1, pady=1)
        tk.Label(self.table_frame, text=tr(app, "team_col"), width=16, **header_style).grid(row=0, column=1, sticky="nsew", padx=1, pady=1)
        tk.Label(self.table_frame, text=tr(app, "score_col"), width=6, **header_style).grid(row=0, column=2, sticky="nsew", padx=1, pady=1)
        tk.Label(self.table_frame, text=tr(app, "penalty_col"), width=8, **header_style).grid(row=0, column=3, sticky="nsew", padx=1, pady=1)
        for j, problem in enumerate(problems):
            label_letter = chr(ord('A') + j)
            diff_bg = self.DIFFICULTY_COLORS.get(problem["difficulty"], "#eeeeee")
            diff_fg = self.DIFFICULTY_TEXT_COLORS.get(problem["difficulty"], "#555")
            tk.Label(self.table_frame, text=label_letter, width=10, font=("Helvetica", 10, "bold"),
                     bg=diff_bg, fg=diff_fg, padx=8, pady=8).grid(row=0, column=4 + j, sticky="nsew", padx=1, pady=1)

        # --- Data rows ---
        for i, row in enumerate(rows, start=1):
            is_me = row["username"] == app.current_user
            name_bg = self.ME_ROW_BG if is_me else self.ROW_BG
            base_style = {"font": ("Helvetica", 10, "bold" if is_me else "normal"), "fg": ACCENT_COLOR, "padx": 8, "pady": 6}

            tk.Label(self.table_frame, text=str(i), bg=name_bg, **base_style).grid(row=i, column=0, sticky="nsew", padx=1, pady=1)
            tk.Label(self.table_frame, text=row["username"], bg=name_bg, anchor="w", **base_style).grid(row=i, column=1, sticky="nsew", padx=1, pady=1)
            tk.Label(self.table_frame, text=str(row["score"]), bg=name_bg, **base_style).grid(row=i, column=2, sticky="nsew", padx=1, pady=1)
            tk.Label(self.table_frame, text=str(row["penalty"]), bg=name_bg, **base_style).grid(row=i, column=3, sticky="nsew", padx=1, pady=1)

            for j, problem in enumerate(problems):
                stats = row["problems"][problem["id"]]
                if stats["solved"]:
                    text = self._fmt_time(stats["solve_time_minutes"] or 0)
                    if stats["wrong_attempts"] > 0:
                        text += f"\n(-{stats['wrong_attempts']})"
                    cell_bg, cell_fg = self.SOLVED_BG, self.SOLVED_FG
                elif stats["attempted"]:
                    text = f"(-{stats['total_attempts']})"
                    cell_bg, cell_fg = self.ATTEMPTED_BG, self.ATTEMPTED_FG
                else:
                    text = ""
                    cell_bg, cell_fg = self.UNTOUCHED_BG, self.UNTOUCHED_FG

                tk.Label(self.table_frame, text=text, bg=cell_bg, fg=cell_fg,
                         font=("Helvetica", 9, "bold"), padx=8, pady=6,
                         justify="center").grid(row=i, column=4 + j, sticky="nsew", padx=1, pady=1)


class AdminLoginScreen(tk.Frame):
    """A separate password gate (not tied to any student account) that
    unlocks the Student Management panel. Default password is 'admin123'
    (see auth.py DEFAULT_ADMIN_PASSWORD) — change it via auth.set_admin_password()."""

    def __init__(self, parent, app):
        super().__init__(parent, bg=BG_COLOR)
        self.app = app

        LanguageToggle(self, app, on_change=self.apply_language).place(relx=1.0, y=15, anchor="ne", x=-20)

        card = tk.Frame(self, bg="white", padx=40, pady=30)
        card.place(relx=0.5, rely=0.5, anchor="center")

        self.title_label = tk.Label(card, font=("Helvetica", 20, "bold"), bg="white", fg=ACCENT_COLOR)
        self.title_label.pack(pady=(0, 20))

        self.password_field_label = tk.Label(card, bg="white", font=("Helvetica", 11))
        self.password_field_label.pack(anchor="w")
        self.password_entry = tk.Entry(card, font=("Helvetica", 12), width=28, show="*")
        self.password_entry.pack(pady=(0, 12))
        self.password_entry.bind("<Return>", lambda e: self.try_login())

        self.enter_btn = tk.Button(card, bg=BTN_COLOR, fg="white", font=("Helvetica", 12, "bold"),
                                    width=24, command=self.try_login)
        self.enter_btn.pack(pady=4)

        self.back_link = tk.Label(card, font=("Helvetica", 9, "underline"), bg="white",
                                   fg="#999", cursor="hand2")
        self.back_link.pack(pady=(12, 0))
        self.back_link.bind("<Button-1>", lambda e: app.show_frame("LoginScreen"))

        self.message_label = tk.Label(card, text="", bg="white", font=("Helvetica", 10), fg="#e74c3c")
        self.message_label.pack(pady=(10, 0))

        self.apply_language()

    def apply_language(self):
        app = self.app
        self.title_label.config(text=tr(app, "admin_login_title"))
        self.password_field_label.config(text=tr(app, "admin_password_label"))
        self.enter_btn.config(text=tr(app, "admin_login_btn"))
        self.back_link.config(text=tr(app, "back_btn"))

    def on_show(self):
        self.password_entry.delete(0, tk.END)
        self.message_label.config(text="")

    def try_login(self):
        password = self.password_entry.get()
        if auth.verify_admin_password(password):
            self.app.show_frame("StudentManagementScreen")
        else:
            self.message_label.config(text=tr(self.app, "admin_wrong_password_msg"))


class StudentManagementScreen(tk.Frame):
    """Admin-only panel with three pages for the registered students:
    Table (lessons, quizzes, contests, XP, certificate, Edit/Delete),
    Student progress (a bar chart per student) and Lesson completion
    (how many students finished each lesson).
    The page refreshes itself every few seconds while it is on screen, and
    there is a Refresh button for an instant update."""

    AUTO_REFRESH_MS = 10000

    def __init__(self, parent, app):
        super().__init__(parent, bg=BG_COLOR)
        self.app = app
        self.view = "table"            # "table", "students" or "lessons"
        self._last_snapshot = None     # what is on screen now, to skip needless redraws
        self._after_id = None

        top = tk.Frame(self, bg=BG_COLOR)
        top.pack(fill="x", pady=15, padx=20)
        self.back_btn = tk.Button(top, command=lambda: app.show_frame("LoginScreen"))
        self.back_btn.pack(side="left")
        self.title_label = tk.Label(top, font=("Helvetica", 20, "bold"), bg=BG_COLOR, fg=ACCENT_COLOR)
        self.title_label.pack(side="left", padx=20)
        LanguageToggle(top, app, on_change=self.on_show).pack(side="right")
        self.plagiarism_btn = tk.Button(top, bg="#f5e6f7", fg="#7d3c9e",
                                         font=("Helvetica", 11, "bold"),
                                         command=lambda: app.show_frame("PlagiarismCheckScreen"))
        self.plagiarism_btn.pack(side="right", padx=8)
        self.add_content_btn = tk.Button(top, bg="#e3f5e6", fg="#1e7a2e",
                                          font=("Helvetica", 11, "bold"),
                                          command=lambda: app.show_frame("AddContentScreen"))
        self.add_content_btn.pack(side="right", padx=8)

        # Second row: Table / Charts switch on the left, refresh on the right
        bar = tk.Frame(self, bg=BG_COLOR)
        bar.pack(fill="x", padx=20, pady=(0, 8))
        self.view_buttons = {}
        for mode in ("table", "students", "lessons"):
            btn = tk.Button(bar, font=("Helvetica", 10, "bold"), relief="flat", bd=0,
                            cursor="hand2", padx=14, pady=5,
                            command=lambda m=mode: self.set_view(m))
            btn.pack(side="left", padx=(0, 6))
            self.view_buttons[mode] = btn
        self.refresh_btn = tk.Button(bar, font=("Helvetica", 10, "bold"), bg="#e8eaed", fg="#333333",
                                      relief="flat", bd=0, cursor="hand2", padx=12, pady=5,
                                      command=lambda: self._refresh(force=True))
        self.refresh_btn.pack(side="right")
        self.updated_label = tk.Label(bar, font=("Helvetica", 10), bg=BG_COLOR, fg="#7f8c8d")
        self.updated_label.pack(side="right", padx=10)

        # Table view
        self.table_outer = tk.Frame(self, bg=BG_COLOR)
        self.canvas = tk.Canvas(self.table_outer, bg=BG_COLOR, highlightthickness=0)
        scrollbar = tk.Scrollbar(self.table_outer, orient="vertical", command=self.canvas.yview)
        self.table_frame = tk.Frame(self.canvas, bg=BG_COLOR)
        self.table_frame.bind("<Configure>",
                               lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.create_window((0, 0), window=self.table_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Charts view (only one of the two is packed at a time)
        self.charts_outer = tk.Frame(self, bg=BG_COLOR)

        self.empty_label = tk.Label(self, font=("Helvetica", 12), bg=BG_COLOR, fg="#999")

        self.apply_language()

    def apply_language(self):
        app = self.app
        self.back_btn.config(text=tr(app, "admin_logout_btn"))
        self.title_label.config(text=tr(app, "student_mgmt_title"))
        self.plagiarism_btn.config(text=tr(app, "plagiarism_check_btn"))
        self.add_content_btn.config(text=tr(app, "add_content_btn"))
        self.refresh_btn.config(text=tr(app, "refresh_btn"))
        self._style_view_buttons()

    def _style_view_buttons(self):
        app = self.app
        labels = {"table": tr(app, "view_table_btn"), "students": tr(app, "view_students_btn"),
                  "lessons": tr(app, "view_lessons_btn")}
        for mode, btn in self.view_buttons.items():
            selected = (mode == self.view)
            btn.config(text=labels[mode],
                       bg=BTN_COLOR if selected else "#e8eaed",
                       fg="white" if selected else "#333333",
                       activebackground="#1f6391" if selected else "#d5d8dc",
                       activeforeground="white" if selected else "#333333")

    def _show_view_container(self):
        self.table_outer.pack_forget()
        self.charts_outer.pack_forget()
        box = self.table_outer if self.view == "table" else self.charts_outer
        box.pack(fill="both", expand=True, padx=20, pady=(0, 15))

    def set_view(self, mode):
        self.view = mode
        self._style_view_buttons()
        self._show_view_container()
        self._refresh(force=True)

    # ------------------------------------------------------------------
    # refreshing
    # ------------------------------------------------------------------
    def on_show(self):
        # Admin summaries are read directly from MySQL; app.data is a legacy
        # empty-dict API and does not need reloading here.
        self.apply_language()
        self._show_view_container()
        self._refresh(force=True)
        self._schedule_auto_refresh()

    def _schedule_auto_refresh(self):
        if not self.winfo_exists():
            return
        if self._after_id is not None:
            try:
                self.after_cancel(self._after_id)
            except tk.TclError:
                pass
        self._after_id = self.after(self.AUTO_REFRESH_MS, self._auto_tick)

    def _is_on_top(self):
        """Tkinter returns child widgets in stacking order, bottom to top."""
        try:
            siblings = self.master.winfo_children()
            return bool(siblings) and siblings[-1] is self
        except tk.TclError:
            return False

    def _auto_tick(self):
        self._after_id = None
        try:
            if not self.winfo_exists() or not self._is_on_top():
                # Stop polling while another screen is visible. on_show()
                # schedules a fresh callback when this screen is opened again.
                return

            # Do not rebuild the page while an edit dialog owns the grab.
            if self.grab_current() is None:
                self._refresh()
        except tk.TclError:
            return
        except Exception:
            import traceback
            traceback.print_exc()

        try:
            if self.winfo_exists() and self._is_on_top():
                self._after_id = self.after(self.AUTO_REFRESH_MS, self._auto_tick)
        except tk.TclError:
            self._after_id = None

    def _refresh(self, force=False):
        """Reads live progress from MySQL and redraws only changed content."""
        app = self.app
        try:
            students = dm.get_all_students_summary(app.data, app.contests)
            lesson_counts = dm.get_lesson_completion_counts() if self.view == "lessons" else None
        except Exception:
            import traceback
            traceback.print_exc()
            try:
                self.updated_label.config(text=tr(app, "refresh_error"))
            except tk.TclError:
                pass
            return False

        self.updated_label.config(text=tr(app, "updated_at",
                                          time=num(app, _time.strftime("%H:%M:%S"))))
        snapshot = (self.view, students, lesson_counts)
        if not force and snapshot == self._last_snapshot:
            return True

        self._last_snapshot = snapshot
        if self.view == "table":
            self._render_table(students)
        else:
            self._render_charts(students, lesson_counts)
        return True

    def _render_charts(self, students, lesson_counts):
        for widget in self.charts_outer.winfo_children():
            widget.destroy()
        self.empty_label.pack_forget()
        if not students:
            self.empty_label.config(text=tr(self.app, "no_students_msg"))
            self.empty_label.pack(pady=30)
            return
        if self.view == "students":
            chart_widget = progress_chart.build_student_progress_chart(self.charts_outer, students)
        else:
            chart_widget = progress_chart.build_lesson_completion_chart(
                self.charts_outer, students, lesson_counts)
        chart_widget.pack(fill="both", expand=True)

    def _render_table(self, students):
        app = self.app
        scroll_pos = self.canvas.yview()[0]     # keep the admin's place in the table

        for widget in self.table_frame.winfo_children():
            widget.destroy()
        self.empty_label.pack_forget()

        if not students:
            self.empty_label.config(text=tr(app, "no_students_msg"))
            self.empty_label.pack(pady=30)
            return

        headers = ["col_username", "col_email", "col_xp", "col_level", "col_streak",
                   "col_lessons", "col_quizzes", "col_contests", "col_certificate", "col_view", "col_actions"]
        header_style = {"font": ("Helvetica", 10, "bold"), "bg": BTN_COLOR, "fg": "white", "padx": 8, "pady": 8}
        for c, key in enumerate(headers):
            tk.Label(self.table_frame, text=tr(app, key), **header_style).grid(
                row=0, column=c, sticky="nsew", padx=1, pady=1)

        for i, s in enumerate(students, start=1):
            row_bg = "white" if i % 2 else "#f7f8fa"
            cell_style = {"font": ("Helvetica", 10), "bg": row_bg, "fg": ACCENT_COLOR, "padx": 8, "pady": 6}

            tk.Label(self.table_frame, text=s["username"], anchor="w", **cell_style).grid(row=i, column=0, sticky="nsew", padx=1, pady=1)
            tk.Label(self.table_frame, text=s["email"] or "—", anchor="w", **cell_style).grid(row=i, column=1, sticky="nsew", padx=1, pady=1)
            tk.Label(self.table_frame, text=str(s["xp"]), **cell_style).grid(row=i, column=2, sticky="nsew", padx=1, pady=1)
            tk.Label(self.table_frame, text=str(s["level"]), **cell_style).grid(row=i, column=3, sticky="nsew", padx=1, pady=1)
            tk.Label(self.table_frame, text=str(s["streak"]), **cell_style).grid(row=i, column=4, sticky="nsew", padx=1, pady=1)
            tk.Label(self.table_frame, text=f"{s['lessons_done']}/{s['lessons_total']}", **cell_style).grid(row=i, column=5, sticky="nsew", padx=1, pady=1)
            tk.Label(self.table_frame, text=f"{s['quizzes_correct']}/{s['quizzes_total']}", **cell_style).grid(row=i, column=6, sticky="nsew", padx=1, pady=1)
            tk.Label(self.table_frame, text=f"{s['contests_solved']}/{s['contests_total']}", **cell_style).grid(row=i, column=7, sticky="nsew", padx=1, pady=1)

            cert_text = tr(app, "cert_yes") if s["certificate_eligible"] else tr(app, "cert_no")
            cert_fg = "#1e7a3d" if s["certificate_eligible"] else "#999"
            tk.Label(self.table_frame, text=cert_text, bg=row_bg, fg=cert_fg,
                     font=("Helvetica", 10, "bold"), padx=8, pady=6).grid(row=i, column=8, sticky="nsew", padx=1, pady=1)

            tk.Button(self.table_frame, text=tr(app, "col_view"), font=("Helvetica", 9, "bold"),
                      bg="#e8f5e9", fg="#237a3b", cursor="hand2",
                      command=lambda u=s["username"]: self.open_student_view(u)).grid(
                          row=i, column=9, sticky="nsew", padx=2, pady=3)

            action_cell = tk.Frame(self.table_frame, bg=row_bg)
            action_cell.grid(row=i, column=10, sticky="nsew", padx=1, pady=1)
            tk.Button(action_cell, text=tr(app, "edit_btn"), font=("Helvetica", 9), bg="#eaf3fb",
                      fg=BTN_COLOR, command=lambda u=s["username"]: self.open_edit_dialog(u)).pack(side="left", padx=2, pady=4)
            tk.Button(action_cell, text=tr(app, "delete_btn"), font=("Helvetica", 9), bg="#fdecea",
                      fg="#c0392b", command=lambda u=s["username"]: self.delete_student(u)).pack(side="left", padx=2, pady=4)

        self.update_idletasks()
        self.canvas.yview_moveto(scroll_pos)

    def open_student_view(self, username):
        """Open a scrollable, detailed progress report for one student."""
        app = self.app
        try:
            details = dm.get_student_progress_details(username)
        except Exception as exc:
            import traceback
            traceback.print_exc()
            messagebox.showerror(
                "Student Progress" if app.language == "en" else "স্টুডেন্ট প্রোগ্রেস",
                str(exc))
            return

        bn = app.language == "bn"
        user = details["user"]
        summary = details["summary"]
        title = f"{username} | " + ("ব্যক্তিগত অগ্রগতি" if bn else "Individual Progress")

        dialog = tk.Toplevel(self)
        dialog.title(title)
        dialog.geometry("760x680")
        dialog.minsize(620, 500)
        dialog.configure(bg="#f5f6fa")
        dialog.transient(self.winfo_toplevel())

        top = tk.Frame(dialog, bg="white", padx=18, pady=14)
        top.pack(fill="x", padx=14, pady=(14, 8))
        tk.Label(top, text=username, font=("Helvetica", 19, "bold"),
                 bg="white", fg=ACCENT_COLOR).pack(anchor="w")
        email = user.get("email") or ("নেই" if bn else "Not provided")
        last_activity = user.get("last_activity_date")
        if last_activity:
            last_activity = str(last_activity)
        else:
            last_activity = "কোনো activity নেই" if bn else "No activity yet"
        meta = (
            f"ইমেইল: {email}   |   XP: {user['xp']}   |   Level: {dm.get_level(user['xp'])}   |   Streak: {user['streak']}\n"
            f"সর্বশেষ activity: {last_activity}"
            if bn else
            f"Email: {email}   |   XP: {user['xp']}   |   Level: {dm.get_level(user['xp'])}   |   Streak: {user['streak']}\n"
            f"Last activity: {last_activity}"
        )
        tk.Label(top, text=meta, font=("Helvetica", 10), bg="white",
                 fg="#555", justify="left", anchor="w").pack(fill="x", pady=(6, 0))

        outer = tk.Frame(dialog, bg="#f5f6fa")
        outer.pack(fill="both", expand=True, padx=14, pady=(0, 12))
        canvas = tk.Canvas(outer, bg="#f5f6fa", highlightthickness=0)
        scrollbar = tk.Scrollbar(outer, orient="vertical", command=canvas.yview)
        content = tk.Frame(canvas, bg="#f5f6fa")
        content.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=content, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        def section(text):
            tk.Label(content, text=text, font=("Helvetica", 13, "bold"),
                     bg="#f5f6fa", fg=ACCENT_COLOR, anchor="w").pack(fill="x", pady=(12, 5))

        def line(text, color="#444", bold=False):
            tk.Label(content, text=text, font=("Helvetica", 10, "bold" if bold else "normal"),
                     bg="white", fg=color, anchor="w", justify="left",
                     padx=12, pady=7, wraplength=680).pack(fill="x", pady=1)

        section("সারসংক্ষেপ" if bn else "Progress Summary")
        line(
            f"লেসন: {summary['lessons_done']}/{summary['lessons_total']}   |   "
            f"কুইজ সঠিক: {summary['quizzes_correct']}/{summary['quizzes_total']}   |   "
            f"কনটেস্ট: {summary['contests_solved']}/{summary['contests_total']}   |   "
            f"লেসন সম্পন্ন: {summary['lesson_percent']}%"
            if bn else
            f"Lessons: {summary['lessons_done']}/{summary['lessons_total']}   |   "
            f"Correct quizzes: {summary['quizzes_correct']}/{summary['quizzes_total']}   |   "
            f"Contest problems: {summary['contests_solved']}/{summary['contests_total']}   |   "
            f"Lesson completion: {summary['lesson_percent']}%",
            color="#237a3b", bold=True)

        section("লেসন অনুযায়ী অগ্রগতি" if bn else "Lesson Progress")
        module_names = {"python": "Python", "c": "C", "cpp": "C++"}
        lessons_by_module = {}
        for item in details["lessons"]:
            lessons_by_module.setdefault(item["module_id"], []).append(item)
        if not details["lessons"]:
            line("কোনো লেসন নেই।" if bn else "No lessons available.")
        for module, items in lessons_by_module.items():
            done = sum(int(x["completed"]) for x in items)
            section(f"{module_names.get(module, module)}: {done}/{len(items)}")
            for item in items:
                status = ("সম্পন্ন" if bn else "Completed") if item["completed"] else ("বাকি" if bn else "Pending")
                title_text = item["title_bn"] if bn and item.get("title_bn") else item["title_en"]
                color = "#237a3b" if item["completed"] else "#777"
                line(f"{'✓' if item['completed'] else '○'}  {title_text}  ·  {status}", color=color)

        section("কুইজের অগ্রগতি" if bn else "Quiz Progress")
        if not details["quizzes"]:
            line("কোনো কুইজ নেই।" if bn else "No quizzes available.")
        for item in details["quizzes"]:
            module = module_names.get(item["module_id"], item["module_id"])
            label = (
                f"{module}: সঠিক {item['correct']}/{item['total']}  |  ভুল {item['incorrect']}"
                if bn else
                f"{module}: Correct {item['correct']}/{item['total']}  |  Incorrect {item['incorrect']}"
            )
            line(label)

        section("কনটেস্টের অগ্রগতি" if bn else "Contest Progress")
        if not details["contests"]:
            line("কোনো কনটেস্ট নেই।" if bn else "No contests available.")
        for item in details["contests"]:
            contest_title = item["title_bn"] if bn and item.get("title_bn") else item["title_en"]
            line(f"{contest_title}: {item['solved']}/{item['total']} " +
                 ("সমাধান" if bn else "solved"))

        tk.Button(dialog, text="বন্ধ করুন" if bn else "Close",
                  command=dialog.destroy, bg=BTN_COLOR, fg="white",
                  font=("Helvetica", 10, "bold"), padx=18, pady=6).pack(pady=(0, 12))

    def delete_student(self, username):
        app = self.app
        if messagebox.askyesno(tr(app, "confirm_delete_title"), tr(app, "confirm_delete_msg", username=username)):
            dm.delete_student(app.data, username)
            self.on_show()

    def open_edit_dialog(self, username):
        app = self.app
        user = dm.get_user(app.data, username)

        dialog = tk.Toplevel(self)
        dialog.title(tr(app, "edit_student_title", username=username))
        dialog.configure(bg="white")
        dialog.geometry("360x260")
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()

        tk.Label(dialog, text=tr(app, "edit_student_title", username=username), font=("Helvetica", 13, "bold"),
                 bg="white", fg=ACCENT_COLOR, wraplength=320, justify="left").pack(pady=(15, 10), padx=15)

        xp_frame = tk.Frame(dialog, bg="white")
        xp_frame.pack(pady=5, padx=15, anchor="w")
        tk.Label(xp_frame, text=tr(app, "xp_field_label"), bg="white", font=("Helvetica", 11)).pack(side="left")
        xp_entry = tk.Entry(xp_frame, font=("Helvetica", 11), width=10)
        xp_entry.insert(0, str(user.get("xp", 0)))
        xp_entry.pack(side="left", padx=8)

        def save_xp():
            try:
                new_xp = int(xp_entry.get())
                if new_xp < 0:
                    raise ValueError
            except ValueError:
                messagebox.showwarning(tr(app, "edit_btn"), tr(app, "invalid_xp_msg"))
                return
            dm.set_student_xp(app.data, username, new_xp)
            dialog.destroy()
            self.on_show()

        btn_frame = tk.Frame(dialog, bg="white")
        btn_frame.pack(pady=10, padx=15, anchor="w")
        tk.Button(btn_frame, text=tr(app, "save_btn"), bg=BTN_COLOR, fg="white",
                  font=("Helvetica", 10, "bold"), command=save_xp).pack(side="left", padx=(0, 8))
        tk.Button(btn_frame, text=tr(app, "cancel_btn"), font=("Helvetica", 10),
                  command=dialog.destroy).pack(side="left")

        def reset_progress():
            if messagebox.askyesno(tr(app, "confirm_reset_title"), tr(app, "confirm_reset_msg", username=username)):
                dm.reset_student_progress(app.data, username)
                dialog.destroy()
                self.on_show()

        tk.Button(dialog, text=tr(app, "reset_progress_btn"), bg="#fdecea", fg="#c0392b",
                  font=("Helvetica", 10, "bold"), command=reset_progress).pack(pady=(15, 10), padx=15, anchor="w")


class PlagiarismCheckScreen(tk.Frame):
    """Admin-only tool: scans every contest problem, compares each pair of
    students' FIRST accepted solution using difflib text similarity, and
    lists pairs at or above a chosen similarity threshold for manual review.
    See the disclaimer shown on-screen — this flags candidates for a human
    to look at, it does not prove copying on its own."""

    THRESHOLD_OPTIONS = [90, 85, 80, 75, 70, 60]

    def __init__(self, parent, app):
        super().__init__(parent, bg=BG_COLOR)
        self.app = app
        self.last_report = []

        top = tk.Frame(self, bg=BG_COLOR)
        top.pack(fill="x", pady=15, padx=20)
        self.back_btn = tk.Button(top, command=lambda: app.show_frame("StudentManagementScreen"))
        self.back_btn.pack(side="left")
        self.title_label = tk.Label(top, font=("Helvetica", 20, "bold"), bg=BG_COLOR, fg=ACCENT_COLOR)
        self.title_label.pack(side="left", padx=20)
        LanguageToggle(top, app, on_change=self.apply_language).pack(side="right")

        self.disclaimer_label = tk.Label(self, font=("Helvetica", 10, "italic"), bg="#fff8e1",
                                          fg="#8a6d3b", wraplength=940, justify="left",
                                          padx=12, pady=8)
        self.disclaimer_label.pack(fill="x", padx=20, pady=(0, 10))

        controls = tk.Frame(self, bg=BG_COLOR)
        controls.pack(fill="x", padx=20, pady=(0, 10))
        self.threshold_field_label = tk.Label(controls, font=("Helvetica", 11, "bold"),
                                               bg=BG_COLOR, fg=ACCENT_COLOR)
        self.threshold_field_label.pack(side="left")
        self.threshold_var = tk.IntVar(value=dm.DEFAULT_PLAGIARISM_THRESHOLD)
        self.threshold_dropdown = ttk.Combobox(controls, textvariable=self.threshold_var,
                                                values=self.THRESHOLD_OPTIONS, state="readonly",
                                                width=6, font=("Helvetica", 11))
        self.threshold_dropdown.pack(side="left", padx=10)
        self.scan_btn = tk.Button(controls, bg=BTN_COLOR, fg="white",
                                   font=("Helvetica", 11, "bold"), command=self.run_scan)
        self.scan_btn.pack(side="left", padx=10)

        table_outer = tk.Frame(self, bg=BG_COLOR)
        table_outer.pack(fill="both", expand=True, padx=20, pady=(0, 15))
        self.canvas = tk.Canvas(table_outer, bg=BG_COLOR, highlightthickness=0)
        scrollbar = tk.Scrollbar(table_outer, orient="vertical", command=self.canvas.yview)
        self.table_frame = tk.Frame(self.canvas, bg=BG_COLOR)
        self.table_frame.bind("<Configure>",
                               lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.create_window((0, 0), window=self.table_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.empty_label = tk.Label(self, font=("Helvetica", 12), bg=BG_COLOR, fg="#999")

        self.apply_language()

    def apply_language(self):
        app = self.app
        self.back_btn.config(text=tr(app, "back_btn"))
        self.title_label.config(text=tr(app, "plagiarism_title"))
        self.disclaimer_label.config(text=tr(app, "plagiarism_disclaimer"))
        self.threshold_field_label.config(text=tr(app, "threshold_label"))
        self.scan_btn.config(text=tr(app, "scan_btn"))
        if self.last_report or hasattr(self, "_scanned_once"):
            self._render_report()

    def on_show(self):
        self.app.refresh_data()
        self.apply_language()

    def run_scan(self):
        app = self.app
        self._scanned_once = True
        self.scan_btn.config(state="disabled", text=tr(app, "scanning_msg"))
        self.update_idletasks()
        threshold = self.threshold_var.get()
        self.last_report = dm.get_plagiarism_report(app.data, app.contests, threshold)
        self.scan_btn.config(state="normal", text=tr(app, "scan_btn"))
        self._render_report()

    def _render_report(self):
        app = self.app
        for widget in self.table_frame.winfo_children():
            widget.destroy()
        self.empty_label.pack_forget()

        if not self.last_report:
            self.empty_label.config(text=tr(app, "no_matches_msg"))
            self.empty_label.pack(pady=30)
            return

        headers = ["col_problem", "col_student_a", "col_student_b", "col_similarity", "col_actions"]
        header_style = {"font": ("Helvetica", 10, "bold"), "bg": BTN_COLOR, "fg": "white", "padx": 8, "pady": 8}
        for c, key in enumerate(headers):
            tk.Label(self.table_frame, text=tr(app, key), **header_style).grid(
                row=0, column=c, sticky="nsew", padx=1, pady=1)

        row_i = 1
        for group in self.last_report:
            problem_title = group["problem_title_bn"] if app.language == "bn" else group["problem_title_en"]
            contest_title = group["contest_title_bn"] if app.language == "bn" else group["contest_title_en"]
            for pair in group["pairs"]:
                row_bg = "white" if row_i % 2 else "#f7f8fa"
                cell_style = {"font": ("Helvetica", 10), "bg": row_bg, "fg": ACCENT_COLOR, "padx": 8, "pady": 6}

                tk.Label(self.table_frame, text=f"{contest_title} — {problem_title}", anchor="w",
                         wraplength=260, justify="left", **cell_style).grid(row=row_i, column=0, sticky="nsew", padx=1, pady=1)
                tk.Label(self.table_frame, text=pair["user_a"], anchor="w", **cell_style).grid(row=row_i, column=1, sticky="nsew", padx=1, pady=1)
                tk.Label(self.table_frame, text=pair["user_b"], anchor="w", **cell_style).grid(row=row_i, column=2, sticky="nsew", padx=1, pady=1)

                sim = pair["similarity"]
                sim_color = "#c0392b" if sim >= 90 else ("#e67e22" if sim >= 80 else "#b3620a")
                tk.Label(self.table_frame, text=f"{sim}%", font=("Helvetica", 10, "bold"),
                         bg=row_bg, fg=sim_color, padx=8, pady=6).grid(row=row_i, column=3, sticky="nsew", padx=1, pady=1)

                action_cell = tk.Frame(self.table_frame, bg=row_bg)
                action_cell.grid(row=row_i, column=4, sticky="nsew", padx=1, pady=1)
                tk.Button(action_cell, text=tr(app, "view_code_btn"), font=("Helvetica", 9), bg="#eaf3fb",
                          fg=BTN_COLOR,
                          command=lambda g=group, p=pair: self.open_code_compare(g, p)).pack(padx=2, pady=4)

                row_i += 1

    def open_code_compare(self, group, pair):
        app = self.app
        code_a, _ = dm.get_first_passing_code(app.data, pair["user_a"], group["contest_id"], group["problem_id"])
        code_b, _ = dm.get_first_passing_code(app.data, pair["user_b"], group["contest_id"], group["problem_id"])

        dialog = tk.Toplevel(self)
        dialog.title(tr(app, "code_compare_title", a=pair["user_a"], b=pair["user_b"]))
        dialog.configure(bg="white")
        dialog.geometry("900x520")
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()

        cols = tk.Frame(dialog, bg="white")
        cols.pack(fill="both", expand=True, padx=10, pady=10)

        left = tk.Frame(cols, bg="white")
        left.pack(side="left", fill="both", expand=True, padx=(0, 5))
        tk.Label(left, text=pair["user_a"], font=("Helvetica", 12, "bold"), bg="white", fg=ACCENT_COLOR).pack(anchor="w")
        left_box = tk.Text(left, font=("Consolas", 10), bg="#2d2d2d", fg="#f8f8f2", wrap="none")
        left_box.pack(fill="both", expand=True, pady=5)
        left_box.insert("1.0", code_a or "")
        left_box.config(state="disabled")

        right = tk.Frame(cols, bg="white")
        right.pack(side="left", fill="both", expand=True, padx=(5, 0))
        tk.Label(right, text=pair["user_b"], font=("Helvetica", 12, "bold"), bg="white", fg=ACCENT_COLOR).pack(anchor="w")
        right_box = tk.Text(right, font=("Consolas", 10), bg="#2d2d2d", fg="#f8f8f2", wrap="none")
        right_box.pack(fill="both", expand=True, pady=5)
        right_box.insert("1.0", code_b or "")
        right_box.config(state="disabled")


class AddContentScreen(tk.Frame):
    """Admin-only tool with three tabs: 'Add Lesson' (a simple form saved to
    the lesson table), 'Add Contest' (build a contest by adding one or
    more problems, each with its own test cases, then save to the contest,
    problem and test_case tables) and 'Add Quiz' (one multiple-choice
    question with its options, saved to the quiz and quiz_option tables).
    New content shows up immediately for students, no manual editing needed."""

    def __init__(self, parent, app):
        super().__init__(parent, bg=BG_COLOR)
        self.app = app
        self.pending_problems = []  # problems staged for the contest being built

        top = tk.Frame(self, bg=BG_COLOR)
        top.pack(fill="x", pady=15, padx=20)
        self.back_btn = tk.Button(top, command=lambda: app.show_frame("StudentManagementScreen"))
        self.back_btn.pack(side="left")
        self.title_label = tk.Label(top, font=("Helvetica", 20, "bold"), bg=BG_COLOR, fg=ACCENT_COLOR)
        self.title_label.pack(side="left", padx=20)
        LanguageToggle(top, app, on_change=self.apply_language).pack(side="right")

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=20, pady=(0, 15))

        self.lesson_tab = tk.Frame(self.notebook, bg=BG_COLOR)
        self.contest_tab = tk.Frame(self.notebook, bg=BG_COLOR)
        self.quiz_tab = tk.Frame(self.notebook, bg=BG_COLOR)
        self.notebook.add(self.lesson_tab, text="")
        self.notebook.add(self.contest_tab, text="")
        self.notebook.add(self.quiz_tab, text="")

        self._build_lesson_tab()
        self._build_contest_tab()
        self._build_quiz_tab()
        self.apply_language()

    def apply_language(self):
        app = self.app
        self.back_btn.config(text=tr(app, "back_btn"))
        self.title_label.config(text=tr(app, "add_content_title"))
        self.notebook.tab(0, text=tr(app, "tab_add_lesson"))
        self.notebook.tab(1, text=tr(app, "tab_add_contest"))
        self.notebook.tab(2, text=tr(app, "tab_add_quiz"))

        self.module_label.config(text=tr(app, "field_module"))
        self.title_en_label.config(text=tr(app, "field_title_en"))
        self.title_bn_label.config(text=tr(app, "field_title_bn"))
        self.content_en_label.config(text=tr(app, "field_content_en"))
        self.content_bn_label.config(text=tr(app, "field_content_bn"))
        self.code_example_label.config(text=tr(app, "field_code_example"))
        self.save_lesson_btn.config(text=tr(app, "save_lesson_btn"))

        self.c_module_label.config(text=tr(app, "field_module"))
        self.unlock_after_label.config(text=tr(app, "field_unlock_after"))
        self.add_problem_btn.config(text=tr(app, "add_problem_btn"))
        self.save_contest_btn.config(text=tr(app, "save_contest_btn"))
        self._refresh_problems_label()

        self.q_module_label.config(text=tr(app, "field_module"))
        self.q_en_label.config(text=tr(app, "field_question_en"))
        self.q_bn_label.config(text=tr(app, "field_question_bn"))
        self.q_options_label.config(text=tr(app, "field_options_label"))
        for n, label in enumerate(self.quiz_option_labels, start=1):
            label.config(text=tr(app, "field_option_n", n=n))
        self.save_quiz_btn.config(text=tr(app, "save_quiz_btn"))

    # ---------------------------------------------------------------
    # Add Lesson tab
    # ---------------------------------------------------------------
    def _build_lesson_tab(self):
        frame = self.lesson_tab
        pad = {"padx": 20, "pady": (10, 2)}

        self.module_label = tk.Label(frame, font=("Helvetica", 11, "bold"), bg=BG_COLOR, fg=ACCENT_COLOR)
        self.module_label.pack(anchor="w", **pad)
        self.lesson_module_var = tk.StringVar(value="python")
        module_row = tk.Frame(frame, bg=BG_COLOR)
        module_row.pack(anchor="w", padx=20)
        ttk.Combobox(module_row, textvariable=self.lesson_module_var,
                     values=["c", "cpp", "python"], state="readonly", width=12).pack(side="left")

        self.title_en_label = tk.Label(frame, font=("Helvetica", 11, "bold"), bg=BG_COLOR, fg=ACCENT_COLOR)
        self.title_en_label.pack(anchor="w", **pad)
        self.lesson_title_en = tk.Entry(frame, font=("Helvetica", 11))
        self.lesson_title_en.pack(fill="x", padx=20)

        self.title_bn_label = tk.Label(frame, font=("Helvetica", 11, "bold"), bg=BG_COLOR, fg=ACCENT_COLOR)
        self.title_bn_label.pack(anchor="w", **pad)
        self.lesson_title_bn = tk.Entry(frame, font=("Helvetica", 11))
        self.lesson_title_bn.pack(fill="x", padx=20)

        self.content_en_label = tk.Label(frame, font=("Helvetica", 11, "bold"), bg=BG_COLOR, fg=ACCENT_COLOR)
        self.content_en_label.pack(anchor="w", **pad)
        self.lesson_content_en = tk.Text(frame, height=3, font=("Helvetica", 11), wrap="word")
        self.lesson_content_en.pack(fill="x", padx=20)

        self.content_bn_label = tk.Label(frame, font=("Helvetica", 11, "bold"), bg=BG_COLOR, fg=ACCENT_COLOR)
        self.content_bn_label.pack(anchor="w", **pad)
        self.lesson_content_bn = tk.Text(frame, height=3, font=("Helvetica", 11), wrap="word")
        self.lesson_content_bn.pack(fill="x", padx=20)

        self.code_example_label = tk.Label(frame, font=("Helvetica", 11, "bold"), bg=BG_COLOR, fg=ACCENT_COLOR)
        self.code_example_label.pack(anchor="w", **pad)
        self.lesson_code_example = tk.Text(frame, height=4, font=("Consolas", 11),
                                            bg="#2d2d2d", fg="#f8f8f2", insertbackground="white")
        self.lesson_code_example.pack(fill="x", padx=20)

        self.save_lesson_btn = tk.Button(frame, bg=BTN_COLOR, fg="white",
                                          font=("Helvetica", 11, "bold"), command=self.save_lesson)
        self.save_lesson_btn.pack(anchor="w", padx=20, pady=15)

    def save_lesson(self):
        app = self.app
        module = self.lesson_module_var.get()
        title_en = self.lesson_title_en.get().strip()
        title_bn = self.lesson_title_bn.get().strip()
        content_en = self.lesson_content_en.get("1.0", tk.END).strip()
        content_bn = self.lesson_content_bn.get("1.0", tk.END).strip()
        code_example = self.lesson_code_example.get("1.0", tk.END).strip()

        if not all([title_en, title_bn, content_en, content_bn, code_example]):
            messagebox.showwarning(tr(app, "add_content_title"), tr(app, "fill_all_fields_msg"))
            return

        dm.add_lesson(app.data, module, title_en, title_bn, content_en, content_bn,
                      code_example, language=module)
        app.refresh_data()

        for widget in [self.lesson_title_en, self.lesson_title_bn]:
            widget.delete(0, tk.END)
        for widget in [self.lesson_content_en, self.lesson_content_bn, self.lesson_code_example]:
            widget.delete("1.0", tk.END)

        messagebox.showinfo(tr(app, "add_content_title"), tr(app, "lesson_saved_msg"))

    # ---------------------------------------------------------------
    # Add Quiz tab
    # ---------------------------------------------------------------
    QUIZ_OPTION_COUNT = 4

    def _build_quiz_tab(self):
        frame = self.quiz_tab
        pad = {"padx": 20, "pady": (10, 2)}

        self.q_module_label = tk.Label(frame, font=("Helvetica", 11, "bold"), bg=BG_COLOR, fg=ACCENT_COLOR)
        self.q_module_label.pack(anchor="w", **pad)
        self.quiz_module_var = tk.StringVar(value="python")
        ttk.Combobox(frame, textvariable=self.quiz_module_var,
                     values=["c", "cpp", "python"], state="readonly", width=12).pack(anchor="w", padx=20)

        self.q_en_label = tk.Label(frame, font=("Helvetica", 11, "bold"), bg=BG_COLOR, fg=ACCENT_COLOR)
        self.q_en_label.pack(anchor="w", **pad)
        self.quiz_question_en = tk.Text(frame, height=3, font=("Helvetica", 11), wrap="word")
        self.quiz_question_en.pack(fill="x", padx=20)

        self.q_bn_label = tk.Label(frame, font=("Helvetica", 11, "bold"), bg=BG_COLOR, fg=ACCENT_COLOR)
        self.q_bn_label.pack(anchor="w", **pad)
        self.quiz_question_bn = tk.Text(frame, height=3, font=("Helvetica", 11), wrap="word")
        self.quiz_question_bn.pack(fill="x", padx=20)

        self.q_options_label = tk.Label(frame, font=("Helvetica", 11, "bold"), bg=BG_COLOR, fg=ACCENT_COLOR)
        self.q_options_label.pack(anchor="w", **pad)

        # One row per option: a radio button (marks the correct one) + the text box.
        self.quiz_correct_var = tk.IntVar(value=0)
        self.quiz_option_entries = []
        self.quiz_option_labels = []
        for i in range(self.QUIZ_OPTION_COUNT):
            row = tk.Frame(frame, bg=BG_COLOR)
            row.pack(fill="x", padx=20, pady=2)
            tk.Radiobutton(row, variable=self.quiz_correct_var, value=i,
                           bg=BG_COLOR, activebackground=BG_COLOR).pack(side="left")
            label = tk.Label(row, width=10, anchor="w", font=("Helvetica", 10), bg=BG_COLOR, fg="#555")
            label.pack(side="left")
            entry = tk.Entry(row, font=("Helvetica", 11))
            entry.pack(side="left", fill="x", expand=True)
            self.quiz_option_labels.append(label)
            self.quiz_option_entries.append(entry)

        self.save_quiz_btn = tk.Button(frame, bg=BTN_COLOR, fg="white",
                                        font=("Helvetica", 11, "bold"), command=self.save_quiz)
        self.save_quiz_btn.pack(anchor="w", padx=20, pady=15)

    def save_quiz(self):
        app = self.app
        title = tr(app, "add_content_title")
        module = self.quiz_module_var.get()
        question_en = self.quiz_question_en.get("1.0", tk.END).strip()
        question_bn = self.quiz_question_bn.get("1.0", tk.END).strip()

        if not question_en or not question_bn:
            messagebox.showwarning(title, tr(app, "fill_all_fields_msg"))
            return

        # Keep the order the admin typed, skip empty boxes, and remember
        # which filled option was ticked as correct.
        raw = [e.get().strip() for e in self.quiz_option_entries]
        correct_index = self.quiz_correct_var.get()
        if not raw[correct_index]:
            messagebox.showwarning(title, tr(app, "need_correct_option_msg"))
            return
        answer = raw[correct_index]
        options = [text for text in raw if text]

        if len(options) < 2:
            messagebox.showwarning(title, tr(app, "need_two_options_msg"))
            return
        if len(set(options)) != len(options):
            messagebox.showwarning(title, tr(app, "duplicate_options_msg"))
            return

        dm.add_quiz(app.data, module, question_en, question_bn, options, answer)
        app.refresh_data()

        self.quiz_question_en.delete("1.0", tk.END)
        self.quiz_question_bn.delete("1.0", tk.END)
        for entry in self.quiz_option_entries:
            entry.delete(0, tk.END)
        self.quiz_correct_var.set(0)

        messagebox.showinfo(title, tr(app, "quiz_saved_msg"))

    # ---------------------------------------------------------------
    # Add Contest tab
    # ---------------------------------------------------------------
    def _build_contest_tab(self):
        frame = self.contest_tab
        pad = {"padx": 20, "pady": (10, 2)}

        self.c_module_label = tk.Label(frame, font=("Helvetica", 11, "bold"), bg=BG_COLOR, fg=ACCENT_COLOR)
        self.c_module_label.pack(anchor="w", **pad)
        self.contest_module_var = tk.StringVar(value="python")
        ttk.Combobox(frame, textvariable=self.contest_module_var,
                     values=["c", "cpp", "python"], state="readonly", width=12).pack(anchor="w", padx=20)

        self.unlock_after_label = tk.Label(frame, font=("Helvetica", 11, "bold"), bg=BG_COLOR, fg=ACCENT_COLOR)
        self.unlock_after_label.pack(anchor="w", **pad)
        self.unlock_after_var = tk.IntVar(value=4)
        tk.Spinbox(frame, from_=0, to=200, textvariable=self.unlock_after_var,
                   width=6, font=("Helvetica", 11)).pack(anchor="w", padx=20)

        self.add_problem_btn = tk.Button(frame, bg="#27ae60", fg="white",
                                          font=("Helvetica", 11, "bold"),
                                          command=self.open_add_problem_dialog)
        self.add_problem_btn.pack(anchor="w", padx=20, pady=(15, 5))

        self.problems_label = tk.Label(frame, font=("Helvetica", 11), bg=BG_COLOR, fg="#555")
        self.problems_label.pack(anchor="w", padx=20)

        self.problems_list_frame = tk.Frame(frame, bg=BG_COLOR)
        self.problems_list_frame.pack(fill="x", padx=20, pady=5)

        self.save_contest_btn = tk.Button(frame, bg=BTN_COLOR, fg="white",
                                           font=("Helvetica", 11, "bold"), command=self.save_contest)
        self.save_contest_btn.pack(anchor="w", padx=20, pady=15)

    def _refresh_problems_label(self):
        app = self.app
        self.problems_label.config(text=tr(app, "problems_added_label", n=len(self.pending_problems)))
        for widget in self.problems_list_frame.winfo_children():
            widget.destroy()
        for i, p in enumerate(self.pending_problems):
            row = tk.Frame(self.problems_list_frame, bg="white", padx=10, pady=6,
                            highlightbackground="#ddd", highlightthickness=1)
            row.pack(fill="x", pady=3)
            label = f"[{p['difficulty'].upper()}] {p['title_en']} — {len(p['test_cases'])} test case(s)"
            tk.Label(row, text=label, font=("Helvetica", 10), bg="white", fg=ACCENT_COLOR).pack(side="left")
            tk.Button(row, text=tr(app, "remove_problem_btn"), font=("Helvetica", 9), bg="#fdecea",
                      fg="#c0392b", command=lambda idx=i: self._remove_problem(idx)).pack(side="right")

    def _remove_problem(self, idx):
        del self.pending_problems[idx]
        self._refresh_problems_label()

    def open_add_problem_dialog(self):
        app = self.app
        dialog = tk.Toplevel(self)
        dialog.title(tr(app, "add_problem_title"))
        dialog.configure(bg=BG_COLOR)
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()
        dialog.geometry("560x640")

        canvas = tk.Canvas(dialog, bg=BG_COLOR, highlightthickness=0)
        scrollbar = tk.Scrollbar(dialog, orient="vertical", command=canvas.yview)
        body = tk.Frame(canvas, bg=BG_COLOR)
        body.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=body, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        pad = {"padx": 15, "pady": (8, 2)}

        tk.Label(body, text=tr(app, "field_difficulty"), font=("Helvetica", 10, "bold"),
                 bg=BG_COLOR, fg=ACCENT_COLOR).pack(anchor="w", **pad)
        difficulty_var = tk.StringVar(value="easy")
        ttk.Combobox(body, textvariable=difficulty_var, values=["easy", "medium", "hard"],
                     state="readonly", width=12).pack(anchor="w", padx=15)

        tk.Label(body, text=tr(app, "field_topic"), font=("Helvetica", 10, "bold"),
                 bg=BG_COLOR, fg=ACCENT_COLOR).pack(anchor="w", **pad)
        topic_var = tk.StringVar(value=dm.CONTEST_TOPICS[0][0])
        ttk.Combobox(body, textvariable=topic_var, values=[t[0] for t in dm.CONTEST_TOPICS],
                     state="readonly", width=20).pack(anchor="w", padx=15)

        tk.Label(body, text=tr(app, "field_title_en"), font=("Helvetica", 10, "bold"),
                 bg=BG_COLOR, fg=ACCENT_COLOR).pack(anchor="w", **pad)
        title_en_entry = tk.Entry(body, font=("Helvetica", 10))
        title_en_entry.pack(fill="x", padx=15)

        tk.Label(body, text=tr(app, "field_title_bn"), font=("Helvetica", 10, "bold"),
                 bg=BG_COLOR, fg=ACCENT_COLOR).pack(anchor="w", **pad)
        title_bn_entry = tk.Entry(body, font=("Helvetica", 10))
        title_bn_entry.pack(fill="x", padx=15)

        tk.Label(body, text=tr(app, "field_description_en"), font=("Helvetica", 10, "bold"),
                 bg=BG_COLOR, fg=ACCENT_COLOR).pack(anchor="w", **pad)
        desc_en_text = tk.Text(body, height=2, font=("Helvetica", 10), wrap="word")
        desc_en_text.pack(fill="x", padx=15)

        tk.Label(body, text=tr(app, "field_description_bn"), font=("Helvetica", 10, "bold"),
                 bg=BG_COLOR, fg=ACCENT_COLOR).pack(anchor="w", **pad)
        desc_bn_text = tk.Text(body, height=2, font=("Helvetica", 10), wrap="word")
        desc_bn_text.pack(fill="x", padx=15)

        tk.Label(body, text=tr(app, "field_xp_reward"), font=("Helvetica", 10, "bold"),
                 bg=BG_COLOR, fg=ACCENT_COLOR).pack(anchor="w", **pad)
        xp_var = tk.IntVar(value=30)
        tk.Spinbox(body, from_=10, to=500, increment=10, textvariable=xp_var,
                   width=6, font=("Helvetica", 10)).pack(anchor="w", padx=15)

        tk.Label(body, text=tr(app, "test_cases_label"), font=("Helvetica", 10, "bold"),
                 bg=BG_COLOR, fg=ACCENT_COLOR).pack(anchor="w", **pad)
        test_case_rows = []
        test_cases_frame = tk.Frame(body, bg=BG_COLOR)
        test_cases_frame.pack(fill="x", padx=15)

        def add_test_case_row():
            row_frame = tk.Frame(test_cases_frame, bg=BG_COLOR)
            row_frame.pack(fill="x", pady=3)
            in_entry = tk.Entry(row_frame, font=("Consolas", 10), width=20)
            in_entry.pack(side="left", padx=(0, 5))
            tk.Label(row_frame, text="→", bg=BG_COLOR, fg="#999").pack(side="left")
            out_entry = tk.Entry(row_frame, font=("Consolas", 10), width=20)
            out_entry.pack(side="left", padx=5)
            test_case_rows.append((in_entry, out_entry))

        add_test_case_row()
        tk.Button(body, text=tr(app, "add_test_case_btn"), font=("Helvetica", 9),
                  bg="#eaf3fb", fg=BTN_COLOR, command=add_test_case_row).pack(anchor="w", padx=15, pady=5)

        def save_problem():
            title_en = title_en_entry.get().strip()
            title_bn = title_bn_entry.get().strip()
            desc_en = desc_en_text.get("1.0", tk.END).strip()
            desc_bn = desc_bn_text.get("1.0", tk.END).strip()
            test_cases = []
            for in_entry, out_entry in test_case_rows:
                inp = in_entry.get().strip()
                out = out_entry.get().strip()
                if inp and out:
                    test_cases.append({"input": inp, "expected_output": out})

            if not all([title_en, title_bn, desc_en, desc_bn]):
                messagebox.showwarning(tr(app, "add_problem_title"), tr(app, "fill_all_fields_msg"))
                return
            if not test_cases:
                messagebox.showwarning(tr(app, "add_problem_title"), tr(app, "need_one_test_case_msg"))
                return

            self.pending_problems.append({
                "difficulty": difficulty_var.get(),
                "topic": topic_var.get(),
                "title_en": title_en,
                "title_bn": title_bn,
                "description_en": desc_en,
                "description_bn": desc_bn,
                "xp_reward": xp_var.get(),
                "test_cases": test_cases,
            })
            self._refresh_problems_label()
            dialog.destroy()

        btn_row = tk.Frame(body, bg=BG_COLOR)
        btn_row.pack(fill="x", padx=15, pady=15)
        tk.Button(btn_row, text=tr(app, "save_problem_btn"), bg=BTN_COLOR, fg="white",
                  font=("Helvetica", 10, "bold"), command=save_problem).pack(side="left")
        tk.Button(btn_row, text=tr(app, "cancel_btn"), font=("Helvetica", 10),
                  command=dialog.destroy).pack(side="left", padx=10)

    def save_contest(self):
        app = self.app
        if not self.pending_problems:
            messagebox.showwarning(tr(app, "add_content_title"), tr(app, "need_one_problem_msg"))
            return

        module = self.contest_module_var.get()
        topics = [p.get("topic", "Other") for p in self.pending_problems]
        title_en, title_bn = dm.suggest_contest_title(module, topics)

        # "topic" was only used to help name the contest, so strip it before
        # saving, since the actual problem schema doesn't store it.
        problems_to_save = [{k: v for k, v in p.items() if k != "topic"} for p in self.pending_problems]

        dm.add_contest(app.contests, module, self.unlock_after_var.get(), title_en, title_bn, problems_to_save)

        self.pending_problems = []
        self._refresh_problems_label()
        messagebox.showinfo(tr(app, "add_content_title"), tr(app, "contest_saved_msg"))


if __name__ == "__main__":
    # A link click starts the app from another folder, so work from our own.
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    if len(sys.argv) > 1 and send_link_to_running_app(sys.argv[1]):
        sys.exit(0)  # the open window took the link, no second window
    app = CodeLearnApp()
    app.start_link_server()
    app.mainloop()