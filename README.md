CodeLearn - Bilingual Coding Learning App

CodeLearn is a desktop-based coding education application built with Python and Tkinter. It helps beginners learn programming through bilingual (Bangla and English) lessons, quizzes, coding practice, contests, and progress tracking.

The application uses MySQL for storing user accounts, lessons, quizzes, contest data, submissions, and learning progress.

Features

User Authentication

Sign up and log in using a username or email.

Secure password hashing with individual salts.

Remember Me session with a 30-day expiry.

Bilingual Learning

Programming lessons in Bangla and English.

Learning modules for C, C++, and Python.

Search lessons by English or Bangla titles.

Code Editor and Runner

Write and execute code inside the application.

Supports Python, C, C++, and Java.

Uses local subprocess execution.

Quizzes

Multiple-choice questions.

Instant feedback.

Progress Tracking

XP and streak system.

Track completed lessons and programming problems.

Progress dashboard with charts.

Contest System

Topic-based programming contests.

Problems with different difficulty levels.

Test cases and code submissions.

Leaderboard with problem-solving and penalty-time ranking.

Admin Panel

Manage student accounts and progress.

Manage learning content and contests.

Review code similarity between accepted submissions.

Certificates

Generate PDF certificates after completing all lessons.

Technologies Used

Component

Technology

Programming Language

Python

GUI

Tkinter

Database

MySQL

Database Connector

mysql-connector-python

Code Execution

Python subprocess

Progress Charts

Matplotlib

PDF Certificates

ReportLab

Version Control

Git and GitHub

Project Structure

One-Click-Learn/
│
├── main.py                  # Main Tkinter application
├── auth.py                  # Login, signup and authentication
├── db.py                    # MySQL database connection
├── data_manager.py          # Database operations and learning data
├── code_runner.py           # Local code execution
├── progress_chart.py        # Progress charts
├── certificate_generator.py # PDF certificate generation
├── auth_test.py             # Authentication tests
├── test_lesson.py           # Lesson-related tests
├── requirements.txt         # Python dependencies
├── .gitignore               # Ignored files
└── README.md

Installation and Setup

1. Requirements

Make sure you have:

Python 3.8 or later

MySQL Server

MySQL Workbench or another MySQL client (optional)

GCC for C and C++ code execution

JDK for Java code execution

2. Clone the Repository

git clone https://github.com/ChyRupanjana/One-Click-Learn.git
cd One-Click-Learn

3. Create a Virtual Environment

python -m venv .venv

Activate it on Windows:

.venv\Scripts\activate

4. Install Dependencies

pip install -r requirements.txt

5. Configure MySQL

Start your MySQL server.

Create a database named code_learn.

Configure the MySQL host, username, password, and port in db.py.

Initialize the database tables and required learning content using a trusted SQL initialization script.

Note: A sanitized database initialization script is not currently included in this repository. Do not use or publish a database dump containing personal user records, submissions, or password hashes.

6. Configure the Admin Password

Set the CODELEARN_ADMIN_PASSWORD environment variable before the first admin account setup.

On Windows Command Prompt:

set CODELEARN_ADMIN_PASSWORD=your_strong_password

Replace your_strong_password with a strong password.

This command sets the variable for the current Command Prompt session.

7. Run the Application

python main.py

Database and Security

Application data is stored in MySQL instead of local JSON files.

User passwords are hashed using PBKDF2 with individual salts.

The default admin password is not hardcoded in the application.

Database credentials should be configured locally and should not be committed to GitHub.

Personal user data and password hashes should never be included in public database dumps.

Future Improvements

Add a sanitized database initialization script.

Improve database configuration using environment variables.

Add password reset and account recovery.

Improve admin analytics and reporting.

Package the application as a standalone executable.

Author

Rupanjana Chowdhury

GitHub: ChyRupanjana

CodeLearn - Learn Programming in Your Own Language.