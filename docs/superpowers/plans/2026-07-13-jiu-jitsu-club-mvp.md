# 2ID Jiu Jitsu Club MVP Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:executing-plans` to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Deliver a compact, mobile-first trilingual club website with public class registration and an auditable admin dashboard that deploys as one Vercel project.

**Architecture:** A SolidJS single-page application is compiled to `dist/`; Vercel serves it at the site root and routes `/api/*` to one FastAPI function. The function uses Postgres through `DATABASE_URL`, initializes a small schema on demand, and uses a row lock while enrolling a member so a 20-person cap cannot be exceeded by concurrent requests.

**Tech Stack:** SolidJS, Vite, TypeScript, FastAPI, Psycopg 3, PostgreSQL, JWT authentication, pytest, Vitest, Vercel.

## Global Constraints

- Use SolidJS for the public and admin interface and FastAPI for every server endpoint.
- Keep runtime dependencies to the smallest practical set for a club with at most 30 regular users.
- Store all times in Asia/Seoul and display each session in the visitor's selected English, Korean, or Spanish interface.
- A public sign-up requires a name and phone number, has no self-service cancellation, and reserves one of 20 first-come, first-served places.
- Admin statistics must retain both sign-up counts and confirmed-attendance counts.
- Admin credentials default to username `2idsbdeumt` and password `1q2w3e4r!!`, but are overridable through Vercel environment variables.
- Phone numbers are never returned from public endpoints; they are exposed only after an authenticated admin request.
- All club copy includes the USAG Humphreys / KATUSA / 2nd Infantry Division context, Sittman Gym location, beginner-friendly sportsmanship policy, and KCPL Chang contact number.

---

## File Structure

- `src/` — SolidJS application shell, translations, API client, public schedule, sign-up dialog, login, and admin console.
- `api/index.py` — FastAPI function and HTTP route definitions.
- `api/database.py` — schema initialization, transaction helpers, and SQL operations.
- `api/security.py` — admin authentication and JWT verification.
- `tests/` — FastAPI behaviour tests using a temporary PostgreSQL-compatible test seam.
- `src/**/*.test.tsx` — client-side logic and rendering tests.
- `vercel.json`, `package.json`, `requirements.txt` — Vercel, Node, and Python build configuration.
- `README.md`, `.env.example` — deployment and environment-variable instructions.

### Task 1: Establish the Vercel-ready project and test harness

**Files:**
- Create: `package.json`, `vite.config.ts`, `tsconfig.json`, `index.html`, `vercel.json`, `requirements.txt`, `.gitignore`, `.env.example`
- Create: `src/test/setup.ts`, `api/index.py`, `tests/test_health.py`

**Interfaces:**
- Produces a `GET /api/health` endpoint returning `{\"status\": \"ok\"}`.
- Produces `npm run test`, `npm run build`, and `pytest` commands.

- [ ] **Step 1: Write the failing health test**

```python
from fastapi.testclient import TestClient
from api.index import app

def test_health_reports_ok():
    response = TestClient(app).get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
```

- [ ] **Step 2: Run the health test and verify it fails because `api.index` does not exist**

Run: `python -m pytest tests/test_health.py -v`

- [ ] **Step 3: Implement the minimal FastAPI application and Vite configuration**

```python
app = FastAPI()

@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
```

- [ ] **Step 4: Run the health test, client test runner, and production build**

Run: `python -m pytest tests/test_health.py -v; npm run test -- --run; npm run build`

### Task 2: Implement session, registration, and attendance API behaviour

**Files:**
- Create: `api/database.py`, `api/models.py`, `tests/test_sessions.py`
- Modify: `api/index.py`, `requirements.txt`

**Interfaces:**
- Public: `GET /api/sessions`, `POST /api/sessions/{session_id}/signups`.
- Admin: `POST /api/admin/sessions`, `PATCH /api/admin/sessions/{session_id}`, `DELETE /api/admin/sessions/{session_id}`, `GET /api/admin/sessions/{session_id}/signups`, `PATCH /api/admin/signups/{signup_id}`.
- `POST /api/sessions/{id}/signups` returns 201 until 20 active rows exist, then returns 409 with a clear full-session message.

- [ ] **Step 1: Write failing API tests for a public session, the twentieth reservation, a duplicate phone number, a twenty-first reservation, and confirmed attendance**

```python
def test_full_session_rejects_the_twenty_first_signup(client, admin_token, session_payload):
    session_id = create_session(client, admin_token, session_payload)
    for number in range(20):
        response = client.post(f"/api/sessions/{session_id}/signups", json={"name": f"Member {number}", "phone": f"010-0000-{number:04d}"})
        assert response.status_code == 201
    response = client.post(f"/api/sessions/{session_id}/signups", json={"name": "Late Member", "phone": "010-9999-9999"})
    assert response.status_code == 409
    assert response.json()["detail"] == "This session is full. Please contact the admin for changes."
```

- [ ] **Step 2: Run the selected API test and verify it fails because the session routes are absent**

Run: `python -m pytest tests/test_sessions.py::test_full_session_rejects_the_twenty_first_signup -v`

- [ ] **Step 3: Add schema initialization and transactional registration with `SELECT ... FOR UPDATE`**

```sql
SELECT id FROM sessions WHERE id = %(session_id)s FOR UPDATE;
SELECT COUNT(*) FROM signups WHERE session_id = %(session_id)s AND status = 'registered';
```

- [ ] **Step 4: Run all backend tests**

Run: `python -m pytest -v`

### Task 3: Add secure admin access and club-level reporting

**Files:**
- Create: `api/security.py`, `tests/test_admin.py`
- Modify: `api/index.py`, `api/database.py`

**Interfaces:**
- `POST /api/admin/login` accepts `{\"username\": string, \"password\": string}` and returns `{\"access_token\": string}` only for the configured administrator.
- `GET /api/admin/stats` returns registration and attendance totals by member plus weekly, monthly, quarterly, and yearly session hours.

- [ ] **Step 1: Write failing tests for rejected credentials, successful login, protected reports, and distinct attendance versus registration totals**

```python
def test_stats_keep_signup_and_attendance_totals_separate(client, admin_token, seeded_session):
    payload = client.get("/api/admin/stats", headers={"Authorization": f"Bearer {admin_token}"}).json()
    member = next(item for item in payload["members"] if item["name"] == "Member One")
    assert member["signups"] == 2
    assert member["attendances"] == 1
```

- [ ] **Step 2: Run the selected admin test and verify it fails because authentication and reporting are absent**

Run: `python -m pytest tests/test_admin.py::test_stats_keep_signup_and_attendance_totals_separate -v`

- [ ] **Step 3: Implement signed, expiring JWT access and the reporting queries**

```python
def require_admin(credentials: HTTPAuthorizationCredentials = Depends(bearer)) -> None:
    payload = jwt.decode(credentials.credentials, settings.jwt_secret, algorithms=["HS256"])
    if payload.get("sub") != settings.admin_username:
        raise HTTPException(status_code=401, detail="Admin login required")
```

- [ ] **Step 4: Run the complete backend suite**

Run: `python -m pytest -v`

### Task 4: Build the public, responsive, trilingual SolidJS experience

**Files:**
- Create: `src/main.tsx`, `src/App.tsx`, `src/i18n.ts`, `src/api.ts`, `src/styles.css`, `src/components/SessionCard.tsx`, `src/components/SignupDialog.tsx`, `src/App.test.tsx`

**Interfaces:**
- `fetchSessions(): Promise<Session[]>` provides the public schedule.
- `createSignup(sessionId: string, input: { name: string; phone: string }): Promise<void>` creates a registration.
- `t(language, key)` returns English, Korean, and Spanish copy for every visible UI string.

- [ ] **Step 1: Write a failing Solid rendering test for the club location, language toggle, full-session state, and sign-up validation**

```tsx
it("shows the Sittman Gym location and prevents submission without both fields", async () => {
  render(() => <App />)
  expect(screen.getByText(/2nd floor Sittman Gym/i)).toBeInTheDocument()
  await userEvent.click(screen.getByRole("button", { name: /sign up/i }))
  await userEvent.click(screen.getByRole("button", { name: /reserve spot/i }))
  expect(screen.getByText(/enter your name and phone number/i)).toBeInTheDocument()
})
```

- [ ] **Step 2: Run the selected client test and verify it fails before the components exist**

Run: `npm run test -- src/App.test.tsx --run`

- [ ] **Step 3: Implement a restrained mobile-first interface**

```tsx
<main class="site-shell">
  <header class="club-hero">...</header>
  <section aria-labelledby="schedule-heading">...</section>
  <footer>KCPL Chang · +82 10-7219-5178</footer>
</main>
```

- [ ] **Step 4: Run client tests and build**

Run: `npm run test -- --run; npm run build`

### Task 5: Build the admin console and deployment guide

**Files:**
- Create: `src/components/AdminPanel.tsx`, `src/components/AdminPanel.test.tsx`, `README.md`
- Modify: `src/App.tsx`, `src/api.ts`, `src/styles.css`, `vercel.json`

**Interfaces:**
- Admin panel creates, edits, deletes sessions; lists protected sign-ups; marks attendance; and renders every required report period.
- README documents a Vercel project, a Postgres `DATABASE_URL`, secure admin environment variables, and the production deploy command.

- [ ] **Step 1: Write a failing admin-console test for protected login and attendance-toggle labels**

```tsx
it("does not show protected data until admin login succeeds", async () => {
  render(() => <AdminPanel />)
  expect(screen.getByText(/admin sign in/i)).toBeInTheDocument()
  expect(screen.queryByText(/member attendance/i)).not.toBeInTheDocument()
})
```

- [ ] **Step 2: Run the selected client test and verify it fails before the panel exists**

Run: `npm run test -- src/components/AdminPanel.test.tsx --run`

- [ ] **Step 3: Implement the protected session editor, attendee list, attendance actions, and reporting layout**

```tsx
<button onClick={() => updateSignup(signup.id, { attended: !signup.attended })}>
  {signup.attended ? t(language, "attended") : t(language, "markAttended")}
</button>
```

- [ ] **Step 4: Run the full verification sequence**

Run: `python -m pytest -v; npm run test -- --run; npm run build`

