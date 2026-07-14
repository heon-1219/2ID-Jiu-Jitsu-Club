import os
from functools import lru_cache
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, status
from dotenv import load_dotenv
from fastapi.staticfiles import StaticFiles

from api.database import CAPACITY, ClubRepository, DuplicateSignup, PostgresRepository, SessionFull, SessionNotFound, SignupNotFound
from api.models import AttendanceUpdate, LoginRequest, SessionDraft, SessionUpdate, SignupRequest
from api.security import login, require_admin


load_dotenv()

app = FastAPI(title="2ID Jiu Jitsu Club API")


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@lru_cache
def get_repository() -> ClubRepository:
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise HTTPException(status_code=503, detail="The club database is not configured.")
    return PostgresRepository(database_url)


def public_session(session) -> dict:
    return {
        "id": session.id,
        "title": session.title,
        "starts_at": session.starts_at,
        "ends_at": session.ends_at,
        "notes": session.notes,
        "capacity": CAPACITY,
        "signup_count": session.signup_count,
        "spots_left": CAPACITY - session.signup_count,
    }


@app.get("/api/sessions")
def list_sessions(repository: ClubRepository = Depends(get_repository)) -> list[dict]:
    return [public_session(session) for session in repository.list_sessions()]


@app.post("/api/sessions/{session_id}/signups", status_code=status.HTTP_201_CREATED)
def create_signup(session_id: int, request: SignupRequest, repository: ClubRepository = Depends(get_repository)) -> dict[str, str]:
    try:
        repository.add_signup(session_id, request)
    except SessionNotFound as error:
        raise HTTPException(status_code=404, detail="This session no longer exists.") from error
    except DuplicateSignup as error:
        raise HTTPException(status_code=409, detail="You are already signed up for this session.") from error
    except SessionFull as error:
        raise HTTPException(status_code=409, detail="This session is full. Please contact the admin for changes.") from error
    return {"message": "Your spot is reserved. The admin will contact you before training."}


def admin_signup(signup) -> dict:
    return {
        "id": signup.id,
        "session_id": signup.session_id,
        "name": signup.name,
        "phone": signup.phone,
        "attended": signup.attended,
        "created_at": signup.created_at,
    }


@app.post("/api/admin/login")
def admin_login(request: LoginRequest) -> dict[str, str]:
    return {"access_token": login(request)}


@app.get("/api/admin/sessions")
def admin_list_sessions(_: str = Depends(require_admin), repository: ClubRepository = Depends(get_repository)) -> list[dict]:
    return [public_session(session) for session in repository.list_sessions()]


@app.post("/api/admin/sessions", status_code=status.HTTP_201_CREATED)
def admin_create_session(draft: SessionDraft, _: str = Depends(require_admin), repository: ClubRepository = Depends(get_repository)) -> dict:
    return public_session(repository.create_session(draft))


@app.patch("/api/admin/sessions/{session_id}")
def admin_update_session(session_id: int, update: SessionUpdate, _: str = Depends(require_admin), repository: ClubRepository = Depends(get_repository)) -> dict:
    try:
        return public_session(repository.update_session(session_id, update))
    except SessionNotFound as error:
        raise HTTPException(status_code=404, detail="This session no longer exists.") from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@app.delete("/api/admin/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def admin_delete_session(session_id: int, _: str = Depends(require_admin), repository: ClubRepository = Depends(get_repository)) -> None:
    try:
        repository.delete_session(session_id)
    except SessionNotFound as error:
        raise HTTPException(status_code=404, detail="This session no longer exists.") from error


@app.get("/api/admin/sessions/{session_id}/signups")
def admin_list_signups(session_id: int, _: str = Depends(require_admin), repository: ClubRepository = Depends(get_repository)) -> list[dict]:
    try:
        return [admin_signup(signup) for signup in repository.list_signups(session_id)]
    except SessionNotFound as error:
        raise HTTPException(status_code=404, detail="This session no longer exists.") from error


@app.patch("/api/admin/signups/{signup_id}")
def admin_update_attendance(signup_id: int, update: AttendanceUpdate, _: str = Depends(require_admin), repository: ClubRepository = Depends(get_repository)) -> dict:
    try:
        return admin_signup(repository.set_attendance(signup_id, update.attended))
    except SignupNotFound as error:
        raise HTTPException(status_code=404, detail="This sign-up no longer exists.") from error


@app.get("/api/admin/stats")
def admin_stats(_: str = Depends(require_admin), repository: ClubRepository = Depends(get_repository)) -> dict:
    return repository.statistics()


frontend_directory = Path(__file__).resolve().parent.parent / "dist"
if frontend_directory.is_dir():
    app.mount("/", StaticFiles(directory=frontend_directory, html=True), name="frontend")
