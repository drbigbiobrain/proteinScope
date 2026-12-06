"""Authentication: salted password hashing, sign-up validation, login with
lockout, inactivity timeout and session helpers."""

from __future__ import annotations

import hashlib
import hmac
import os
import re
import secrets
import time
from dataclasses import dataclass
from pathlib import Path

from src import db

MAX_ATTEMPTS = 5
LOCK_SECONDS = 5 * 60
IDLE_SECONDS = 30 * 60
PBKDF2_ITERATIONS = 600_000
SCRYPT_N, SCRYPT_R, SCRYPT_P = 2**14, 8, 1

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")


# ------------------------------------------------------------------ hashing
def hash_password(password: str, salt: bytes | None = None, algo: str | None = None) -> tuple[bytes, bytes, str]:
    """Hash a password with a unique per-user salt.

    Uses scrypt when available, otherwise PBKDF2-HMAC-SHA256.
    Returns (salt, hash, algorithm).
    """
    salt = salt or os.urandom(16)
    algo = algo or ("scrypt" if hasattr(hashlib, "scrypt") else "pbkdf2_sha256")
    pw = password.encode("utf-8")
    if algo == "scrypt":
        digest = hashlib.scrypt(pw, salt=salt, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P, dklen=32)
    elif algo == "pbkdf2_sha256":
        digest = hashlib.pbkdf2_hmac("sha256", pw, salt, PBKDF2_ITERATIONS, dklen=32)
    else:
        raise ValueError(f"Unsupported algorithm {algo}")
    return salt, digest, algo


def verify_password(password: str, salt: bytes, expected: bytes, algo: str) -> bool:
    """Constant-time comparison of a candidate password."""
    _, digest, _ = hash_password(password, salt=salt, algo=algo)
    return hmac.compare_digest(digest, expected)


# --------------------------------------------------------------- validation
def password_strength(password: str) -> tuple[int, str, list[str]]:
    """Score 0-4 with a label and unmet suggestions."""
    tips = []
    if len(password) < 10:
        tips.append("at least 10 characters")
    if not re.search(r"[a-z]", password) or not re.search(r"[A-Z]", password):
        tips.append("upper- and lower-case letters")
    if not re.search(r"\d", password):
        tips.append("a number")
    if not re.search(r"[^A-Za-z0-9]", password):
        tips.append("a symbol")
    score = 4 - len(tips)
    if len(password) >= 14 and score == 4:
        score = 4
    if not password:
        score = 0
    label = ["Very weak", "Weak", "Fair", "Good", "Strong"][max(0, score)]
    return max(0, score), label, tips


def validate_signup(full_name: str, username: str, email: str, password: str, confirm: str) -> dict[str, str]:
    """Return a mapping of field name to error message (empty when valid)."""
    errors: dict[str, str] = {}
    if len(full_name.strip()) < 2:
        errors["full_name"] = "Enter your full name."
    if not USERNAME_RE.match(username.strip()):
        errors["username"] = "Use 3-32 letters, digits, dots, hyphens or underscores."
    if not EMAIL_RE.match(email.strip()):
        errors["email"] = "Enter a valid email address."
    score, _, tips = password_strength(password)
    if score < 3:
        errors["password"] = "Password needs " + ", ".join(tips) + "."
    if password != confirm:
        errors["confirm"] = "Passwords do not match."
    return errors


@dataclass
class AuthResult:
    """Outcome of an authentication attempt."""

    ok: bool
    message: str
    user_id: int | None = None


def register(full_name: str, username: str, email: str, password: str, confirm: str, path: Path | None = None) -> AuthResult:
    """Create an account. The first account becomes Admin."""
    errors = validate_signup(full_name, username, email, password, confirm)
    if errors:
        return AuthResult(False, next(iter(errors.values())))
    u_taken, e_taken = db.username_or_email_taken(username.strip(), email.strip(), path)
    if u_taken:
        return AuthResult(False, "That username is already registered.")
    if e_taken:
        return AuthResult(False, "That email address is already registered.")
    salt, digest, algo = hash_password(password)
    role = "Admin" if db.count_users(path) == 0 else "Member"
    uid = db.create_user(full_name.strip(), username.strip(), email.strip().lower(), salt, digest, algo, role, path)
    return AuthResult(True, "Account created. You can now sign in.", uid)


def login(login_name: str, password: str, path: Path | None = None) -> AuthResult:
    """Verify credentials, enforcing a 5-minute lock after 5 failures."""
    generic = "Incorrect username or password."
    user = db.get_user_by_login(login_name.strip(), path)
    if user is None:
        # Spend comparable time to avoid user enumeration by timing.
        hash_password(password or "x", salt=b"0" * 16)
        return AuthResult(False, generic)
    now = time.time()
    if user["locked_until"] and user["locked_until"] > now:
        mins = int((user["locked_until"] - now) // 60) + 1
        return AuthResult(False, f"This account is locked after repeated failed attempts. Try again in {mins} minute{'s' if mins != 1 else ''}.")
    if verify_password(password, user["pw_salt"], user["pw_hash"], user["pw_algo"]):
        db.set_login_state(user["id"], 0, 0, path)
        return AuthResult(True, "Signed in.", user["id"])
    attempts = int(user["failed_attempts"]) + 1
    if attempts >= MAX_ATTEMPTS:
        db.set_login_state(user["id"], 0, now + LOCK_SECONDS, path)
        return AuthResult(False, "Too many failed attempts. The account is locked for 5 minutes.")
    db.set_login_state(user["id"], attempts, 0, path)
    left = MAX_ATTEMPTS - attempts
    return AuthResult(False, f"{generic} {left} attempt{'s' if left != 1 else ''} remaining before the account is locked.")


def change_password(user_id: int, current: str, new: str, confirm: str, path: Path | None = None) -> AuthResult:
    """Change a password after verifying the current one."""
    user = db.get_user(user_id, path)
    if user is None:
        return AuthResult(False, "Account not found.")
    if not verify_password(current, user["pw_salt"], user["pw_hash"], user["pw_algo"]):
        return AuthResult(False, "The current password is incorrect.")
    score, _, tips = password_strength(new)
    if score < 3:
        return AuthResult(False, "New password needs " + ", ".join(tips) + ".")
    if new != confirm:
        return AuthResult(False, "New passwords do not match.")
    salt, digest, algo = hash_password(new)
    db.update_password(user_id, salt, digest, algo, path)
    return AuthResult(True, "Password updated.")


def new_session_token() -> str:
    """Random token identifying a browser session."""
    return secrets.token_urlsafe(24)
