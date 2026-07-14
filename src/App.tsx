import { createSignal, For, onMount, Show } from "solid-js";

import { createSignup, fetchSessions, type TrainingSession } from "./api";
import { SignupDialog } from "./components/SignupDialog";
import { SessionCard } from "./components/SessionCard";
import { AdminPanel } from "./components/AdminPanel";
import { languageName, languages, type Language, t } from "./i18n";


export function App() {
  const [language, setLanguage] = createSignal<Language>("en");
  const [sessions, setSessions] = createSignal<TrainingSession[]>([]);
  const [loading, setLoading] = createSignal(true);
  const [error, setError] = createSignal("");
  const [notice, setNotice] = createSignal("");
  const [selectedSession, setSelectedSession] = createSignal<TrainingSession>();
  const [adminOpen, setAdminOpen] = createSignal(false);

  const loadSessions = async () => {
    setLoading(true);
    setError("");
    try {
      setSessions(await fetchSessions());
    } catch {
      setError(t(language(), "scheduleError"));
    } finally {
      setLoading(false);
    }
  };

  const reserve = async (input: { name: string; phone: string }) => {
    const session = selectedSession();
    if (!session) return;
    const response = await createSignup(session.id, input);
    setNotice(response.message || t(language(), "success"));
    await loadSessions();
  };

  onMount(loadSessions);

  return (
    <main class="site-shell">
      <header class="hero">
        <div class="topline">
          <button class="admin-launch" type="button" onClick={() => setAdminOpen(true)}>{t(language(), "admin")}</button>
          <div class="language-switcher" aria-label="Language">
            <For each={languages}>{(item) => (
              <button type="button" classList={{ active: language() === item }} onClick={() => setLanguage(item)}>{languageName[item]}</button>
            )}</For>
          </div>
        </div>
        <div class="hero-content">
          <p class="eyebrow">{t(language(), "clubLabel")}</p>
          <h1>{t(language(), "trainLearnRespect")}</h1>
          <p class="hero-summary">{t(language(), "heroText")}</p>
          <a class="hero-link" href="#schedule">{t(language(), "scheduleLink")} <span>↓</span></a>
        </div>
        <div class="hero-stripes" aria-hidden="true"><i></i><i></i><i></i></div>
      </header>

      <section class="schedule-section" id="schedule" aria-labelledby="schedule-heading">
        <div class="section-heading">
          <div>
            <p class="eyebrow">{t(language(), "capacity")}</p>
            <h2 id="schedule-heading">{t(language(), "scheduleTitle")}</h2>
          </div>
          <span class="timezone">{t(language(), "time")}</span>
        </div>
        <p class="section-intro">{t(language(), "scheduleText")}</p>
        <Show when={notice()}><p class="notice" role="status">{notice()}</p></Show>
        <Show when={loading()}><p class="state-message">{t(language(), "loading")}</p></Show>
        <Show when={!loading() && error()}><p class="state-message error-state">{error()}</p></Show>
        <Show when={!loading() && !error() && sessions().length === 0}><p class="state-message">{t(language(), "noSessions")}</p></Show>
        <div class="schedule-board">
          <For each={sessions()}>{(session) => <SessionCard language={language()} session={session} onSignUp={setSelectedSession} />}</For>
        </div>
      </section>

      <section class="location-strip" aria-labelledby="location-heading">
        <div class="pin" aria-hidden="true">⌖</div>
        <div>
          <p id="location-heading">{t(language(), "locationLabel")}</p>
          <strong>{t(language(), "location")}</strong>
          <span>{t(language(), "locationDetail")}</span>
        </div>
      </section>

      <section class="values-grid" aria-label="Club values">
        <article>
          <span class="value-symbol">01</span>
          <h2>{t(language(), "beginnerTitle")}</h2>
          <p>{t(language(), "beginnerText")}</p>
        </article>
        <article>
          <span class="value-symbol">02</span>
          <h2>{t(language(), "standardsTitle")}</h2>
          <p>{t(language(), "standardsText")}</p>
        </article>
      </section>

      <footer id="contact" class="contact-footer">
        <p>{t(language(), "contactTitle")}</p>
        <a href="tel:+821072195178"><strong>{t(language(), "contactText")}</strong><span>{t(language(), "contactNumber")}</span></a>
      </footer>

      <Show when={selectedSession()}>{(session) => (
        <SignupDialog language={language()} session={session()} onClose={() => setSelectedSession()} onReserve={reserve} />
      )}</Show>
      <Show when={adminOpen()}><AdminPanel language={language()} onClose={() => setAdminOpen(false)} /></Show>
    </main>
  );
}
