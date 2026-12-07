import auth

print(auth.create_user("demo_user", "pass123", "demo@example.com"))
print(auth.verify_login("demo_user", "pass123"))
print(auth.verify_login("demo@example.com", "pass123"))
print(auth.verify_login("demo_user", "wrong"))

auth.save_session("demo_user")
print(auth.load_session())
auth.clear_session()
print(auth.load_session())

print(auth.verify_admin_password("admin123"))