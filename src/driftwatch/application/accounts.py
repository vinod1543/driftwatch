"""Sign-in for the web app: accounts, password hashing and cookie sessions.

Passwords are stored only as scrypt hashes (Python standard library). The
browser receives a random session token in an HttpOnly, SameSite=Strict cookie;
the database keeps only its SHA-256, so a database leak does not leak sessions.
The local API key still works for scripts and tests (see api.authorize).
"""

import hashlib
import hmac
import os
import secrets
import threading
import time
from datetime import timedelta
from uuid import uuid4

from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .models import UserAccount, UserSession, aware, iso, utcnow

COOKIE = "dw_session"
SESSION_DAYS = 7
EMAIL = r"^[^@\s]{1,64}@[^@\s]{1,189}$"
_N, _R, _P = 2**14, 8, 1
MAX_FAILURES, FAILURE_WINDOW = 5, 600.0


class AccountError(ValueError):
    """A sign-in or account request that cannot be accepted (HTTP 4xx)."""

    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


class SetupInput(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: str = Field(min_length=3, max_length=254, pattern=EMAIL)
    password: str = Field(min_length=8, max_length=200)


class LoginInput(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=200)


class PasswordInput(BaseModel):
    current_password: str = Field(min_length=1, max_length=200)
    new_password: str = Field(min_length=8, max_length=200)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=_N, r=_R, p=_P, dklen=32)
    return f"scrypt${_N}${_R}${_P}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        kind, n, r, p, salt, digest = stored.split("$")
        if kind != "scrypt":
            return False
        actual = hashlib.scrypt(
            password.encode(), salt=bytes.fromhex(salt), n=int(n), r=int(r), p=int(p), dklen=32
        )
        return hmac.compare_digest(actual.hex(), digest)
    except (ValueError, TypeError):
        return False


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _public(user: UserAccount) -> dict:
    return {"id": user.id, "name": user.name, "email": user.email, "created_at": iso(user.created_at)}


class Accounts:
    def __init__(self, store):
        self.engine, self.workspace = store.engine, store.settings.workspace_id
        self._failures: dict[str, list[float]] = {}
        self._lock = threading.Lock()
        self._demo = os.getenv("DRIFTWATCH_LOCAL_DEMO") == "1"
        self._demo_sessions: dict[str, float] = {}
        self._guest = {"id": "demo", "name": "Demo", "email": "demo@example.com", "created_at": iso(utcnow())}

    # ----- first run -----
    def user_count(self) -> int:
        with Session(self.engine) as session:
            return session.scalar(
                select(func.count()).select_from(UserAccount).where(UserAccount.workspace_id == self.workspace)
            )

    def setup(self, body: SetupInput) -> tuple[dict, str]:
        """Create the first account. Refused once any account exists."""
        if self.user_count() > 0:
            raise AccountError("An account already exists. Sign in instead.", 409)
        user = self._create(body.name, body.email, body.password)
        return user, self._new_session(user["id"])

    # ----- team -----
    def add_user(self, body: SetupInput) -> dict:
        return self._create(body.name, body.email, body.password)

    def list_users(self) -> list[dict]:
        with Session(self.engine) as session:
            rows = session.scalars(
                select(UserAccount).where(UserAccount.workspace_id == self.workspace).order_by(UserAccount.created_at)
            ).all()
            return [_public(u) for u in rows]

    def _create(self, name: str, email: str, password: str) -> dict:
        user = UserAccount(
            id=str(uuid4()),
            workspace_id=self.workspace,
            email=email.strip().lower(),
            name=name.strip(),
            password_hash=hash_password(password),
        )
        try:
            with Session(self.engine) as session, session.begin():
                session.add(user)
                session.flush()
                return _public(user)
        except IntegrityError:
            raise AccountError("Someone with this email already has an account.", 409) from None

    # ----- sign in / out -----
    def login(self, body: LoginInput) -> tuple[dict, str]:
        email = body.email.strip().lower()
        # Demo sign-ins always use the guest identity, even for a registered email.
        if self._demo:
            token = secrets.token_urlsafe(32)
            with self._lock:
                if len(self._demo_sessions) >= 32:
                    self._demo_sessions.pop(next(iter(self._demo_sessions)))
                self._demo_sessions[_token_hash(token)] = time.monotonic() + 8 * 3600
            return self._guest.copy(), token
        self._check_rate(email)
        with Session(self.engine) as session:
            user = session.scalar(
                select(UserAccount).where(UserAccount.workspace_id == self.workspace, UserAccount.email == email)
            )
            ok = user is not None and verify_password(body.password, user.password_hash)
            if not ok:
                if user is None:  # spend similar time so a missing email is not obvious
                    verify_password(body.password, hash_password("timing-equaliser"))
                self._record_failure(email)
                raise AccountError("Wrong email or password.", 401)
            public = _public(user)
        with self._lock:
            self._failures.pop(email, None)
        return public, self._new_session(public["id"])

    def logout(self, token: str | None) -> None:
        if not token:
            return
        with self._lock:
            if self._demo_sessions.pop(_token_hash(token), None) is not None:
                return
        with Session(self.engine) as session, session.begin():
            session.execute(delete(UserSession).where(UserSession.token_hash == _token_hash(token)))

    def user_for(self, token: str | None) -> dict | None:
        if not token or len(token) > 200:
            return None
        with self._lock:
            if self._demo_sessions.get(_token_hash(token), 0) > time.monotonic():
                return self._guest.copy()
        with Session(self.engine) as session:
            row = session.get(UserSession, _token_hash(token))
            if row is None or aware(row.expires_at) <= utcnow():
                return None
            user = session.get(UserAccount, row.user_id)
            if user is None or user.workspace_id != self.workspace:
                return None
            return _public(user)

    def change_password(self, user_id: str, body: PasswordInput, keep_token: str | None) -> None:
        with Session(self.engine) as session, session.begin():
            user = session.get(UserAccount, user_id)
            if user is None or not verify_password(body.current_password, user.password_hash):
                raise AccountError("Your current password is not correct.", 400)
            user.password_hash = hash_password(body.new_password)
            # Sign out every other browser that used the old password.
            keep = _token_hash(keep_token) if keep_token else ""
            session.execute(
                delete(UserSession).where(UserSession.user_id == user_id, UserSession.token_hash != keep)
            )

    def _new_session(self, user_id: str) -> str:
        token = secrets.token_urlsafe(32)
        now = utcnow()
        with Session(self.engine) as session, session.begin():
            session.execute(delete(UserSession).where(UserSession.expires_at <= now))
            session.add(
                UserSession(
                    token_hash=_token_hash(token),
                    user_id=user_id,
                    created_at=now,
                    expires_at=now + timedelta(days=SESSION_DAYS),
                )
            )
        return token

    # ----- brute-force guard (per email, in memory) -----
    def _check_rate(self, email: str) -> None:
        now = time.monotonic()
        with self._lock:
            recent = [t for t in self._failures.get(email, []) if now - t < FAILURE_WINDOW]
            self._failures[email] = recent
            if len(recent) >= MAX_FAILURES:
                raise AccountError("Too many wrong attempts. Wait 10 minutes and try again.", 429)

    def _record_failure(self, email: str) -> None:
        with self._lock:
            self._failures.setdefault(email, []).append(time.monotonic())
