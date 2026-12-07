import data_manager as dm

lessons = dm.get_lessons()
print(len(lessons), "lessons")
print(dm.get_lesson_by_id(None, lessons[0]["id"])["title_en"])
quizzes = dm.get_quizzes_by_module(None, "python")
print(len(quizzes), "python quizzes")
print(quizzes[0])
contests = dm.load_contests()
print(len(contests), "contests")
print(contests[0]["id"], len(contests[0]["problems"]), "problems")