import { createSignal, For, Show, type JSX } from "solid-js";

import {
  adminLogin,
  createAdminSession,
  deleteAdminSession,
  fetchAdminSessions,
  fetchAttendees,
  fetchStats,
  type AdminSignup,
  type ClubStats,
  type SessionDraft,
  type TrainingSession,
  updateAdminSession,
  updateAttendance,
} from "../api";
import { type Language, t } from "../i18n";


const emptyDraft = (): SessionDraft => ({ title: "Jiu Jitsu Training", starts_at: "", ends_at: "", notes: "" });

function inputDate(value: string): string {
  if (!value) return "";
  return new Intl.DateTimeFormat("sv-SE", {
    timeZone: "Asia/Seoul", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23",
  }).format(new Date(value)).replace(" ", "T");
}


export function AdminPanel(props: { language: Language; onClose: () => void }) {
  const [token, setToken] = createSignal("");
  const [username, setUsername] = createSignal("");
  const [password, setPassword] = createSignal("");
  const [sessions, setSessions] = createSignal<TrainingSession[]>([]);
  const [stats, setStats] = createSignal<ClubStats>();
  const [attendees, setAttendees] = createSignal<AdminSignup[]>([]);
  const [attendeeSession, setAttendeeSession] = createSignal<TrainingSession>();
  const [draft, setDraft] = createSignal<SessionDraft>(emptyDraft());
  const [editingId, setEditingId] = createSignal<number>();
  const [error, setError] = createSignal("");
  const [busy, setBusy] = createSignal(false);

  const loadDashboard = async (accessToken = token()) => {
    const [nextSessions, nextStats] = await Promise.all([fetchAdminSessions(accessToken), fetchStats(accessToken)]);
    setSessions(nextSessions);
    setStats(nextStats);
  };

  const signIn: JSX.EventHandler<HTMLFormElement, SubmitEvent> = async (event) => {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const response = await adminLogin({ username: username(), password: password() });
      setToken(response.access_token);
      await loadDashboard(response.access_token);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : t(props.language, "adminError"));
    } finally {
      setBusy(false);
    }
  };

  const saveSession: JSX.EventHandler<HTMLFormElement, SubmitEvent> = async (event) => {
    event.preventDefault();
    if (!draft().starts_at || !draft().ends_at) {
      setError(t(props.language, "adminError"));
      return;
    }
    setBusy(true);
    setError("");
    try {
      if (editingId()) await updateAdminSession(token(), editingId()!, draft());
      else await createAdminSession(token(), draft());
      setDraft(emptyDraft());
      setEditingId();
      await loadDashboard();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : t(props.language, "adminError"));
    } finally {
      setBusy(false);
    }
  };

  const startEdit = (session: TrainingSession) => {
    setEditingId(session.id);
    setDraft({ title: session.title, starts_at: inputDate(session.starts_at), ends_at: inputDate(session.ends_at), notes: session.notes });
    setError("");
  };

  const removeSession = async (sessionId: number) => {
    setBusy(true);
    try {
      await deleteAdminSession(token(), sessionId);
      if (editingId() === sessionId) { setEditingId(); setDraft(emptyDraft()); }
      if (attendeeSession()?.id === sessionId) { setAttendeeSession(); setAttendees([]); }
      await loadDashboard();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : t(props.language, "adminError"));
    } finally { setBusy(false); }
  };

  const showAttendees = async (session: TrainingSession) => {
    setBusy(true);
    setError("");
    try {
      setAttendeeSession(session);
      setAttendees(await fetchAttendees(token(), session.id));
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : t(props.language, "adminError"));
    } finally { setBusy(false); }
  };

  const toggleAttendance = async (signup: AdminSignup) => {
    try {
      const updated = await updateAttendance(token(), signup.id, !signup.attended);
      setAttendees((current) => current.map((item) => item.id === updated.id ? updated : item));
      await loadDashboard();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : t(props.language, "adminError"));
    }
  };

  const closeAndSignOut = () => { setToken(""); props.onClose(); };

  return (
    <div class="admin-backdrop">
      <section class="admin-panel" role="dialog" aria-modal="true" aria-labelledby="admin-title">
        <button class="dialog-close" type="button" aria-label={t(props.language, "close")} onClick={props.onClose}>×</button>
        <Show when={!token()} fallback={
          <div class="admin-dashboard">
            <header class="admin-heading">
              <div><p class="dialog-kicker">2ID Jiu Jitsu Club</p><h2 id="admin-title">{t(props.language, "sessionAdmin")}</h2></div>
              <button class="button button-small" type="button" onClick={closeAndSignOut}>{t(props.language, "signOut")}</button>
            </header>
            <Show when={error()}><p class="form-error" role="alert">{error()}</p></Show>
            <div class="admin-layout">
              <form class="session-form" onSubmit={saveSession}>
                <div class="form-heading"><h3>{editingId() ? t(props.language, "editSession") : t(props.language, "newSession")}</h3>{editingId() && <button type="button" onClick={() => { setEditingId(); setDraft(emptyDraft()); }}>{t(props.language, "newSession")}</button>}</div>
                <label>{t(props.language, "sessionTitle")}<input value={draft().title} onInput={(event) => setDraft({ ...draft(), title: event.currentTarget.value })} /></label>
                <label>{t(props.language, "start")}<input type="datetime-local" value={draft().starts_at} onInput={(event) => setDraft({ ...draft(), starts_at: event.currentTarget.value })} /></label>
                <label>{t(props.language, "end")}<input type="datetime-local" value={draft().ends_at} onInput={(event) => setDraft({ ...draft(), ends_at: event.currentTarget.value })} /></label>
                <label>{t(props.language, "notes")}<textarea value={draft().notes} onInput={(event) => setDraft({ ...draft(), notes: event.currentTarget.value })} /></label>
                <button class="button button-primary button-wide" type="submit" disabled={busy()}>{t(props.language, "saveSession")}</button>
              </form>
              <div class="admin-session-list">
                <For each={sessions()}>{(session) => <article class="admin-session-row"><div><strong>{session.title}</strong><span>{inputDate(session.starts_at).replace("T", " · ")}</span><span>{session.signup_count}/{session.capacity} {t(props.language, "attendees").toLowerCase()}</span></div><div class="admin-row-actions"><button type="button" onClick={() => startEdit(session)}>{t(props.language, "editSession")}</button><button type="button" onClick={() => showAttendees(session)}>{t(props.language, "attendees")}</button><button type="button" class="delete-action" onClick={() => removeSession(session.id)}>{t(props.language, "delete")}</button></div></article>}</For>
              </div>
            </div>
            <Show when={attendeeSession()}>
              <section class="attendee-section"><h3>{attendeeSession()!.title} · {t(props.language, "attendees")}</h3><Show when={attendees().length > 0} fallback={<p>{t(props.language, "noAttendees")}</p>}><For each={attendees()}>{(signup) => <div class="attendee-row"><div><strong>{signup.name}</strong><span>{signup.phone}</span></div><button classList={{ attended: signup.attended }} type="button" onClick={() => toggleAttendance(signup)}>{signup.attended ? t(props.language, "attended") : t(props.language, "markAttended")}</button></div>}</For></Show></section>
            </Show>
            <Show when={stats()}>{(report) => <section class="stats-section"><div><h3>{t(props.language, "trainingHours")}</h3><div class="hours-grid"><For each={[["week", report().hours.week], ["month", report().hours.month], ["quarter", report().hours.quarter], ["year", report().hours.year], ["allTime", report().hours.all_time]] as const}>{([period, hours]) => <div><span>{t(props.language, period)}</span><strong>{hours}h</strong></div>}</For></div></div><div><h3>{t(props.language, "memberAttendance")}</h3><For each={report().members}>{(member) => <div class="member-stat"><span>{member.name}</span><span>{member.attendances}/{member.signups}</span></div>}</For></div></section>}</Show>
          </div>
        }>
          <div class="admin-login">
            <p class="dialog-kicker">2ID Jiu Jitsu Club</p><h2 id="admin-title">{t(props.language, "adminSignIn")}</h2>
            <form onSubmit={signIn}>
              <label>{t(props.language, "adminId")}<input value={username()} onInput={(event) => setUsername(event.currentTarget.value)} autocomplete="username" /></label>
              <label>{t(props.language, "password")}<input type="password" value={password()} onInput={(event) => setPassword(event.currentTarget.value)} autocomplete="current-password" /></label>
              <Show when={error()}><p class="form-error" role="alert">{error()}</p></Show>
              <button class="button button-primary button-wide" type="submit" disabled={busy()}>{t(props.language, "signIn")}</button>
            </form>
          </div>
        </Show>
      </section>
    </div>
  );
}
