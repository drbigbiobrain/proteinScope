"""Password hashing, sign-up validation, lockout and history storage."""

import json
import time

import pytest

from src import auth, db


@pytest.fixture()
def dbpath(tmp_path):
    p = tmp_path / "t.db"
    db.init_db(p)
    return p


def test_hash_unique_salt_and_verify():
    s1, h1, a1 = auth.hash_password("Secret!Pass1")
    s2, h2, _ = auth.hash_password("Secret!Pass1")
    assert s1 != s2 and h1 != h2
    assert auth.verify_password("Secret!Pass1", s1, h1, a1)
    assert not auth.verify_password("secret!pass1", s1, h1, a1)


def test_pbkdf2_supported():
    s, h, a = auth.hash_password("Secret!Pass1", algo="pbkdf2_sha256")
    assert a == "pbkdf2_sha256" and auth.verify_password("Secret!Pass1", s, h, a)


def test_strength():
    assert auth.password_strength("abc")[0] < 3
    assert auth.password_strength("Str0ng!Passw0rd")[0] == 4


def test_register_and_login(dbpath):
    r = auth.register("Ada Lovelace", "ada", "ada@example.org", "Str0ng!Passw0rd", "Str0ng!Passw0rd", dbpath)
    assert r.ok
    assert db.get_user(r.user_id, dbpath)["role"] == "Admin"
    r2 = auth.register("Bob", "bob", "bob@example.org", "Str0ng!Passw0rd", "Str0ng!Passw0rd", dbpath)
    assert db.get_user(r2.user_id, dbpath)["role"] == "Member"
    assert not auth.register("Ada", "ada", "x@example.org", "Str0ng!Passw0rd", "Str0ng!Passw0rd", dbpath).ok
    assert auth.login("ada", "Str0ng!Passw0rd", dbpath).ok
    assert auth.login("ADA@example.org", "Str0ng!Passw0rd", dbpath).ok
    assert not auth.login("ada", "wrong", dbpath).ok


def test_plaintext_never_stored(dbpath):
    auth.register("Ada", "ada", "ada@example.org", "Str0ng!Passw0rd", "Str0ng!Passw0rd", dbpath)
    raw = dbpath.read_bytes()
    assert b"Str0ng!Passw0rd" not in raw


def test_lockout(dbpath):
    auth.register("Ada", "ada", "ada@example.org", "Str0ng!Passw0rd", "Str0ng!Passw0rd", dbpath)
    for _ in range(auth.MAX_ATTEMPTS):
        assert not auth.login("ada", "bad", dbpath).ok
    res = auth.login("ada", "Str0ng!Passw0rd", dbpath)
    assert not res.ok and "locked" in res.message
    user = db.get_user_by_login("ada", dbpath)
    assert user["locked_until"] > time.time() + 250
    db.set_login_state(user["id"], 0, 0, dbpath)
    assert auth.login("ada", "Str0ng!Passw0rd", dbpath).ok


def test_signup_validation():
    errs = auth.validate_signup("", "a", "not-an-email", "weak", "other")
    assert set(errs) == {"full_name", "username", "email", "password", "confirm"}


def test_change_password(dbpath):
    uid = auth.register("Ada", "ada", "ada@example.org", "Str0ng!Passw0rd", "Str0ng!Passw0rd", dbpath).user_id
    assert not auth.change_password(uid, "wrong", "N3w!Passw0rdX", "N3w!Passw0rdX", dbpath).ok
    assert auth.change_password(uid, "Str0ng!Passw0rd", "N3w!Passw0rdX", "N3w!Passw0rdX", dbpath).ok
    assert auth.login("ada", "N3w!Passw0rdX", dbpath).ok


def test_history_and_delete(dbpath):
    uid = auth.register("Ada", "ada", "ada@example.org", "Str0ng!Passw0rd", "Str0ng!Passw0rd", dbpath).user_id
    links = json.dumps([{"label": "UniProt entry P69905", "url": "https://www.uniprot.org/uniprotkb/P69905/entry"}])
    db.add_history(uid, "Physicochemical Analysis", "HBA", "MW 15126.4", links, dbpath)
    db.save_workspace(uid, {"name": "HBA", "seq": "ACDE"}, dbpath)
    h = db.get_history(uid, path=dbpath)
    assert h[0]["source_urls"][0]["url"].startswith("https://www.uniprot.org")
    db.delete_user(uid, dbpath)
    assert db.get_user(uid, dbpath) is None
    assert db.get_history(uid, path=dbpath) == [] and db.load_workspace(uid, dbpath) is None


def test_sql_injection_is_inert(dbpath):
    assert not auth.login("' OR '1'='1", "x", dbpath).ok
