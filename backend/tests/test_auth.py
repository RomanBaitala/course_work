"""
Тести реєстрації, входу й виходу: хешування паролів, сесії та сервіс автентифікації.
Працюють з окремою тимчасовою БД.
"""

from datetime import timedelta
import os
import sys
import tempfile
import unittest

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app.core.security import hash_password, verify_password
from app.database.connection import DatabaseManager
from app.domain.models.entities import User
from app.domain.models.enums import UserRole
from app.repositories import SessionRepository, UserRepository
from app.services.auth_service import AuthError, AuthService, EmailTakenError, InvalidCredentialsError


class TestPasswordHashing(unittest.TestCase):

    def test_hash_is_salted_and_verifiable(self):
        h1, h2 = hash_password("secret123", iterations=1000), hash_password("secret123", iterations=1000)
        self.assertNotEqual(h1, h2)                       # різна сіль
        self.assertNotIn("secret123", h1)                 # пароль не зберігається відкрито
        self.assertTrue(verify_password("secret123", h1))
        self.assertFalse(verify_password("wrong-pass", h1))

    def test_broken_hash_rejected(self):
        self.assertFalse(verify_password("anything", ""))
        self.assertFalse(verify_password("anything", "md5$1$00$00"))


class TestAuthService(unittest.TestCase):

    def setUp(self):
        fd, self.db_path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        db = DatabaseManager(self.db_path)
        self.users, self.sessions = UserRepository(db), SessionRepository(db)
        self.auth = AuthService(self.users, self.sessions)

    def tearDown(self):
        os.remove(self.db_path)

    def test_register_creates_client_and_session(self):
        result = self.auth.register("Марія Іваненко", "Maria@Example.ua", "password1")
        self.assertEqual(result.user.role, UserRole.CLIENT)
        self.assertEqual(result.user.email, "maria@example.ua")
        self.assertEqual(self.auth.authenticate(result.token).id, result.user.id)

    def test_register_validation(self):
        with self.assertRaises(AuthError):
            self.auth.register("", "a@b.ua", "password1")
        with self.assertRaises(AuthError):
            self.auth.register("Ім'я", "not-an-email", "password1")
        with self.assertRaises(AuthError):
            self.auth.register("Ім'я", "a@b.ua", "short")

    def test_duplicate_email_rejected(self):
        self.auth.register("Перший", "same@test.ua", "password1")
        with self.assertRaises(EmailTakenError):
            self.auth.register("Другий", "SAME@test.ua", "password2")

    def test_login_and_wrong_password(self):
        self.auth.register("Гість", "guest@test.ua", "password1")
        self.assertTrue(self.auth.login("guest@test.ua", "password1").token)
        with self.assertRaises(InvalidCredentialsError):
            self.auth.login("guest@test.ua", "password2")
        with self.assertRaises(InvalidCredentialsError):
            self.auth.login("nobody@test.ua", "password1")

    def test_user_without_password_cannot_login(self):
        self.users.save(User(id="u1", full_name="Без пароля", email="nopass@test.ua"))
        with self.assertRaises(InvalidCredentialsError):
            self.auth.login("nopass@test.ua", "")

    def test_logout_invalidates_token(self):
        token = self.auth.register("Гість", "guest@test.ua", "password1").token
        self.auth.logout(token)
        self.assertIsNone(self.auth.authenticate(token))

    def test_expired_session_rejected(self):
        user = self.users.save(User(full_name="Гість", email="exp@test.ua"))
        token = self.sessions.create(user.id, ttl=timedelta(seconds=-1))
        self.assertIsNone(self.auth.authenticate(token))
        self.assertIsNone(self.auth.authenticate(None))

    def test_login_removes_expired_sessions(self):
        user = self.auth.register("Гість", "old@test.ua", "password1").user
        old = self.sessions.create(user.id, ttl=timedelta(seconds=-1))
        fresh = self.auth.login("old@test.ua", "password1").token
        with self.sessions.manager.connection() as conn:
            tokens = {row["token"] for row in conn.execute("SELECT token FROM sessions")}
        self.assertNotIn(old, tokens)
        self.assertIn(fresh, tokens)

    def test_admin_can_login_with_password_set_by_seed(self):
        admin = self.users.save(User(full_name="Адмін", email="admin@test.ua", role=UserRole.ADMIN))
        self.auth.set_password(admin.id, "admin12345")
        self.assertEqual(self.auth.login("admin@test.ua", "admin12345").user.role, UserRole.ADMIN)


if __name__ == "__main__":
    unittest.main()
