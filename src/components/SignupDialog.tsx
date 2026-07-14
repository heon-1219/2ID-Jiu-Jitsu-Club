import { createSignal, type JSX } from "solid-js";

import type { TrainingSession } from "../api";
import { type Language, t } from "../i18n";


export function SignupDialog(props: {
  language: Language;
  session: TrainingSession;
  onClose: () => void;
  onReserve: (input: { name: string; phone: string }) => Promise<void>;
}) {
  const [name, setName] = createSignal("");
  const [phone, setPhone] = createSignal("");
  const [error, setError] = createSignal("");
  const [saving, setSaving] = createSignal(false);

  const submit: JSX.EventHandler<HTMLFormElement, SubmitEvent> = async (event) => {
    event.preventDefault();
    if (!name().trim() || !phone().trim()) {
      setError(t(props.language, "validation"));
      return;
    }
    setSaving(true);
    setError("");
    try {
      await props.onReserve({ name: name().trim(), phone: phone().trim() });
      props.onClose();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Request failed. Please try again.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div class="dialog-backdrop" role="presentation">
      <section class="signup-dialog" role="dialog" aria-modal="true" aria-labelledby="signup-title">
        <button class="dialog-close" type="button" aria-label={t(props.language, "close")} onClick={props.onClose}>×</button>
        <p class="dialog-kicker">{props.session.title}</p>
        <h2 id="signup-title">{t(props.language, "signUpTitle")}</h2>
        <p>{t(props.language, "signUpText")}</p>
        <form onSubmit={submit} novalidate>
          <label>
            {t(props.language, "name")}
            <input value={name()} onInput={(event) => setName(event.currentTarget.value)} autocomplete="name" />
          </label>
          <label>
            {t(props.language, "phone")}
            <input value={phone()} onInput={(event) => setPhone(event.currentTarget.value)} autocomplete="tel" inputmode="tel" />
          </label>
          {error() && <p class="form-error" role="alert">{error()}</p>}
          <button class="button button-primary button-wide" type="submit" disabled={saving()}>
            {saving() ? "…" : t(props.language, "reserveSpot")}
          </button>
        </form>
      </section>
    </div>
  );
}
