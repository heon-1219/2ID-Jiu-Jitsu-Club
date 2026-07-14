import type { TrainingSession } from "../api";
import { type Language, t } from "../i18n";


const locale: Record<Language, string> = { en: "en-US", ko: "ko-KR", es: "es-ES" };


function sessionDate(value: string, language: Language): string {
  return new Intl.DateTimeFormat(locale[language], {
    weekday: "short",
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
    timeZone: "Asia/Seoul",
  }).format(new Date(value));
}


export function SessionCard(props: {
  language: Language;
  session: TrainingSession;
  onSignUp: (session: TrainingSession) => void;
}) {
  const isFull = () => props.session.spots_left <= 0;

  return (
    <article class="session-card">
      <div class="session-stamp">
        <span>{sessionDate(props.session.starts_at, props.language).split(" ")[0]}</span>
        <strong>{new Intl.DateTimeFormat(locale[props.language], { day: "2-digit", timeZone: "Asia/Seoul" }).format(new Date(props.session.starts_at))}</strong>
      </div>
      <div class="session-copy">
        <p class="session-time">{sessionDate(props.session.starts_at, props.language)}</p>
        <h3>{props.session.title}</h3>
        {props.session.notes && <p class="session-notes">{props.session.notes}</p>}
      </div>
      <div class="session-action">
        <span classList={{ "availability": true, "availability-full": isFull() }}>
          {isFull() ? t(props.language, "full") : t(props.language, "spotsLeft").replace("{count}", String(props.session.spots_left))}
        </span>
        <button class="button button-small" type="button" disabled={isFull()} onClick={() => props.onSignUp(props.session)}>
          {isFull() ? t(props.language, "full") : t(props.language, "signUp")}
        </button>
      </div>
    </article>
  );
}
