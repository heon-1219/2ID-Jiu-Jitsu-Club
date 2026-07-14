from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from threading import Lock
from typing import Protocol

import psycopg
from psycopg.rows import dict_row

from api.models import SEOUL, SessionDraft, SessionUpdate, SignupRequest, normalized_phone


CAPACITY = 20


class SessionNotFound(Exception):
    pass


class SessionFull(Exception):
    pass


class DuplicateSignup(Exception):
    pass


class SignupNotFound(Exception):
    pass


@dataclass(frozen=True)
class TrainingSession:
    id: int
    title: str
    starts_at: datetime
    ends_at: datetime
    notes: str
    signup_count: int = 0


@dataclass(frozen=True)
class Signup:
    id: int
    session_id: int
    name: str
    phone: str
    attended: bool
    created_at: datetime


class ClubRepository(Protocol):
    def list_sessions(self) -> list[TrainingSession]: ...
    def create_session(self, draft: SessionDraft) -> TrainingSession: ...
    def update_session(self, session_id: int, update: SessionUpdate) -> TrainingSession: ...
    def delete_session(self, session_id: int) -> None: ...
    def add_signup(self, session_id: int, request: SignupRequest) -> Signup: ...
    def list_signups(self, session_id: int) -> list[Signup]: ...
    def set_attendance(self, signup_id: int, attended: bool) -> Signup: ...
    def statistics(self) -> dict: ...


def now_in_seoul() -> datetime:
    return datetime.now(SEOUL)


def hour_periods(sessions: list[TrainingSession]) -> dict[str, float]:
    now = now_in_seoul()
    week_start = (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    quarter_month = ((now.month - 1) // 3) * 3 + 1
    quarter_start = now.replace(month=quarter_month, day=1, hour=0, minute=0, second=0, microsecond=0)
    year_start = now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)

    def total_since(start: datetime | None) -> float:
        hours = sum((session.ends_at - session.starts_at).total_seconds() / 3600 for session in held if start is None or session.starts_at >= start)
        return round(hours, 1)

    held = [session for session in sessions if session.ends_at <= now]
    return {
        "week": total_since(week_start),
        "month": total_since(month_start),
        "quarter": total_since(quarter_start),
        "year": total_since(year_start),
        "all_time": total_since(None),
    } if held else {"week": 0.0, "month": 0.0, "quarter": 0.0, "year": 0.0, "all_time": 0.0}


class InMemoryRepository:
    def __init__(self) -> None:
        self._sessions: dict[int, TrainingSession] = {}
        self._signups: dict[int, Signup] = {}
        self._next_session_id = 1
        self._next_signup_id = 1
        self._lock = Lock()

    def list_sessions(self) -> list[TrainingSession]:
        with self._lock:
            return [self._with_signup_count(session) for session in sorted(self._sessions.values(), key=lambda item: item.starts_at)]

    def create_session(self, draft: SessionDraft) -> TrainingSession:
        with self._lock:
            session = TrainingSession(
                id=self._next_session_id,
                title=draft.title,
                starts_at=draft.starts_at,
                ends_at=draft.ends_at,
                notes=draft.notes,
            )
            self._sessions[session.id] = session
            self._next_session_id += 1
            return session

    def update_session(self, session_id: int, update: SessionUpdate) -> TrainingSession:
        with self._lock:
            existing = self._session_or_raise(session_id)
            starts_at = update.starts_at or existing.starts_at
            ends_at = update.ends_at or existing.ends_at
            if ends_at <= starts_at:
                raise ValueError("Training must end after it starts.")
            session = TrainingSession(
                id=existing.id,
                title=update.title if update.title is not None else existing.title,
                starts_at=starts_at,
                ends_at=ends_at,
                notes=update.notes if update.notes is not None else existing.notes,
            )
            self._sessions[session_id] = session
            return self._with_signup_count(session)

    def delete_session(self, session_id: int) -> None:
        with self._lock:
            self._session_or_raise(session_id)
            del self._sessions[session_id]
            self._signups = {signup_id: signup for signup_id, signup in self._signups.items() if signup.session_id != session_id}

    def add_signup(self, session_id: int, request: SignupRequest) -> Signup:
        with self._lock:
            self._session_or_raise(session_id)
            existing = [signup for signup in self._signups.values() if signup.session_id == session_id]
            clean_phone = normalized_phone(request.phone)
            if any(normalized_phone(signup.phone) == clean_phone for signup in existing):
                raise DuplicateSignup
            if len(existing) >= CAPACITY:
                raise SessionFull
            signup = Signup(
                id=self._next_signup_id,
                session_id=session_id,
                name=request.name,
                phone=request.phone,
                attended=False,
                created_at=datetime.now(timezone.utc),
            )
            self._signups[signup.id] = signup
            self._next_signup_id += 1
            return signup

    def list_signups(self, session_id: int) -> list[Signup]:
        with self._lock:
            self._session_or_raise(session_id)
            return sorted((signup for signup in self._signups.values() if signup.session_id == session_id), key=lambda item: item.created_at)

    def set_attendance(self, signup_id: int, attended: bool) -> Signup:
        with self._lock:
            signup = self._signups.get(signup_id)
            if signup is None:
                raise SignupNotFound
            updated = Signup(**{**signup.__dict__, "attended": attended})
            self._signups[signup_id] = updated
            return updated

    def statistics(self) -> dict:
        with self._lock:
            sessions = list(self._sessions.values())
            members: dict[str, dict] = {}
            for signup in self._signups.values():
                phone_key = normalized_phone(signup.phone)
                member = members.setdefault(
                    phone_key,
                    {"name": signup.name, "phone": signup.phone, "signups": 0, "attendances": 0},
                )
                member["signups"] += 1
                member["attendances"] += int(signup.attended)
            return {"members": sorted(members.values(), key=lambda item: (-item["attendances"], item["name"])), "hours": hour_periods(sessions)}

    def _session_or_raise(self, session_id: int) -> TrainingSession:
        session = self._sessions.get(session_id)
        if session is None:
            raise SessionNotFound
        return session

    def _with_signup_count(self, session: TrainingSession) -> TrainingSession:
        count = sum(signup.session_id == session.id for signup in self._signups.values())
        return TrainingSession(**{**session.__dict__, "signup_count": count})


SCHEMA = (
    """
    CREATE TABLE IF NOT EXISTS sessions (
      id BIGSERIAL PRIMARY KEY,
      title VARCHAR(100) NOT NULL,
      starts_at TIMESTAMPTZ NOT NULL,
      ends_at TIMESTAMPTZ NOT NULL,
      notes VARCHAR(500) NOT NULL DEFAULT '',
      CHECK (ends_at > starts_at)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS signups (
      id BIGSERIAL PRIMARY KEY,
      session_id BIGINT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
      name VARCHAR(80) NOT NULL,
      phone VARCHAR(30) NOT NULL,
      normalized_phone VARCHAR(15) NOT NULL,
      attended BOOLEAN NOT NULL DEFAULT FALSE,
      created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
      UNIQUE(session_id, normalized_phone)
    )
    """,
)


class PostgresRepository:
    def __init__(self, database_url: str) -> None:
        self.database_url = database_url
        self._schema_ready = False
        self._schema_lock = Lock()

    def list_sessions(self) -> list[TrainingSession]:
        self._ensure_schema()
        with self._connection() as connection, connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT sessions.*, COUNT(signups.id) AS signup_count
                FROM sessions LEFT JOIN signups ON signups.session_id = sessions.id
                GROUP BY sessions.id ORDER BY sessions.starts_at
                """
            )
            return [self._session_from_row(row) for row in cursor.fetchall()]

    def create_session(self, draft: SessionDraft) -> TrainingSession:
        self._ensure_schema()
        with self._connection() as connection, connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                INSERT INTO sessions (title, starts_at, ends_at, notes)
                VALUES (%(title)s, %(starts_at)s, %(ends_at)s, %(notes)s)
                RETURNING *, 0 AS signup_count
                """,
                draft.model_dump(),
            )
            return self._session_from_row(cursor.fetchone())

    def update_session(self, session_id: int, update: SessionUpdate) -> TrainingSession:
        self._ensure_schema()
        values = update.model_dump(exclude_none=True)
        if not values:
            session = self._fetch_session(session_id)
            return session
        assignments = ", ".join(f"{field} = %({field})s" for field in values)
        values["id"] = session_id
        with self._connection() as connection, connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(f"UPDATE sessions SET {assignments} WHERE id = %(id)s RETURNING *", values)
            row = cursor.fetchone()
            if row is None:
                raise SessionNotFound
            if row["ends_at"] <= row["starts_at"]:
                raise ValueError("Training must end after it starts.")
            cursor.execute("SELECT COUNT(*) AS signup_count FROM signups WHERE session_id = %s", (session_id,))
            row["signup_count"] = cursor.fetchone()["signup_count"]
            return self._session_from_row(row)

    def delete_session(self, session_id: int) -> None:
        self._ensure_schema()
        with self._connection() as connection, connection.cursor() as cursor:
            cursor.execute("DELETE FROM sessions WHERE id = %s", (session_id,))
            if cursor.rowcount == 0:
                raise SessionNotFound

    def add_signup(self, session_id: int, request: SignupRequest) -> Signup:
        self._ensure_schema()
        with self._connection() as connection, connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute("SELECT id FROM sessions WHERE id = %s FOR UPDATE", (session_id,))
            if cursor.fetchone() is None:
                raise SessionNotFound
            cursor.execute("SELECT id FROM signups WHERE session_id = %s AND normalized_phone = %s", (session_id, normalized_phone(request.phone)))
            if cursor.fetchone() is not None:
                raise DuplicateSignup
            cursor.execute("SELECT COUNT(*) AS count FROM signups WHERE session_id = %s", (session_id,))
            if cursor.fetchone()["count"] >= CAPACITY:
                raise SessionFull
            cursor.execute(
                """
                INSERT INTO signups (session_id, name, phone, normalized_phone)
                VALUES (%(session_id)s, %(name)s, %(phone)s, %(normalized_phone)s)
                RETURNING *
                """,
                {"session_id": session_id, "name": request.name, "phone": request.phone, "normalized_phone": normalized_phone(request.phone)},
            )
            return self._signup_from_row(cursor.fetchone())

    def list_signups(self, session_id: int) -> list[Signup]:
        self._ensure_schema()
        with self._connection() as connection, connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute("SELECT id FROM sessions WHERE id = %s", (session_id,))
            if cursor.fetchone() is None:
                raise SessionNotFound
            cursor.execute("SELECT * FROM signups WHERE session_id = %s ORDER BY created_at", (session_id,))
            return [self._signup_from_row(row) for row in cursor.fetchall()]

    def set_attendance(self, signup_id: int, attended: bool) -> Signup:
        self._ensure_schema()
        with self._connection() as connection, connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute("UPDATE signups SET attended = %s WHERE id = %s RETURNING *", (attended, signup_id))
            row = cursor.fetchone()
            if row is None:
                raise SignupNotFound
            return self._signup_from_row(row)

    def statistics(self) -> dict:
        sessions = self.list_sessions()
        self._ensure_schema()
        with self._connection() as connection, connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT MIN(name) AS name, MIN(phone) AS phone,
                       COUNT(*) AS signups,
                       COUNT(*) FILTER (WHERE attended) AS attendances
                FROM signups GROUP BY normalized_phone
                ORDER BY attendances DESC, name
                """
            )
            members = [
                {"name": row["name"], "phone": row["phone"], "signups": row["signups"], "attendances": row["attendances"]}
                for row in cursor.fetchall()
            ]
        return {"members": members, "hours": hour_periods(sessions)}

    def _fetch_session(self, session_id: int) -> TrainingSession:
        with self._connection() as connection, connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT sessions.*, COUNT(signups.id) AS signup_count
                FROM sessions LEFT JOIN signups ON signups.session_id = sessions.id
                WHERE sessions.id = %s GROUP BY sessions.id
                """,
                (session_id,),
            )
            row = cursor.fetchone()
            if row is None:
                raise SessionNotFound
            return self._session_from_row(row)

    def _ensure_schema(self) -> None:
        if self._schema_ready:
            return
        with self._schema_lock:
            if self._schema_ready:
                return
            with self._connection() as connection, connection.cursor() as cursor:
                for statement in SCHEMA:
                    cursor.execute(statement)
            self._schema_ready = True

    def _connection(self):
        return psycopg.connect(self.database_url)

    @staticmethod
    def _session_from_row(row: dict) -> TrainingSession:
        return TrainingSession(
            id=row["id"], title=row["title"], starts_at=row["starts_at"], ends_at=row["ends_at"], notes=row["notes"], signup_count=row["signup_count"]
        )

    @staticmethod
    def _signup_from_row(row: dict) -> Signup:
        return Signup(
            id=row["id"], session_id=row["session_id"], name=row["name"], phone=row["phone"], attended=row["attended"], created_at=row["created_at"]
        )
