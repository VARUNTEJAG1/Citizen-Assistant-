import { useState } from "react";
import { api } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { useI18n } from "../context/I18nContext";
import { Button, Card, ErrorNote, Field, inputCls } from "../components/ui";

export default function Login() {
  const { login } = useAuth();
  const { t, lang, setLang } = useI18n();
  const [mode, setMode] = useState("login");
  const [step, setStep] = useState("details");
  const [form, setForm] = useState({ identifier: "", full_name: "", email: "", phone: "" });
  const [code, setCode] = useState("");
  const [devCode, setDevCode] = useState(null);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });
  const identifier = mode === "login" ? form.identifier.trim() : (form.email || form.phone).trim();

  async function sendCode(e) {
    e.preventDefault(); setBusy(true); setError(null);
    try {
      const r = mode === "login" ? await api.requestOtp(identifier)
        : await api.register({ full_name: form.full_name, email: form.email || null, phone: form.phone || null, preferred_language: lang });
      setDevCode(r.dev_otp); setStep("code");
    } catch (err) { setError(err); } finally { setBusy(false); }
  }
  async function verify(e) {
    e.preventDefault(); setBusy(true); setError(null);
    try { login(await api.verifyOtp(identifier, code)); } catch (err) { setError(err); } finally { setBusy(false); }
  }

  return (
    <div className="min-h-screen grid place-items-center p-4">
      <div className="w-full max-w-md">
        <div className="flex justify-between items-center mb-4">
          <h1 className="text-2xl font-semibold text-river-dark">{t("appName")}</h1>
          <div className="flex border border-line rounded-md overflow-hidden bg-white" role="group" aria-label={t("language")}>
            {[["en", "English"], ["te", "తెలుగు"]].map(([c, n]) => (
              <button key={c} onClick={() => setLang(c)} aria-pressed={lang === c}
                className={`px-3 min-h-10 text-sm font-semibold ${lang === c ? "bg-river text-white" : "hover:bg-river-soft"}`}>{n}</button>))}
          </div>
        </div>
        <Card>
          {step === "details" && (
            <>
              <div className="flex gap-2 mb-4" role="tablist">
                {[["login", t("signIn")], ["register", t("register")]].map(([m, label]) => (
                  <button key={m} role="tab" aria-selected={mode === m} onClick={() => { setMode(m); setError(null); }}
                    className={`flex-1 min-h-11 rounded-md font-semibold border ${mode === m ? "bg-river text-white border-river" : "border-line hover:bg-river-soft"}`}>{label}</button>))}
              </div>
              <form onSubmit={sendCode} className="space-y-3">
                {mode === "login" ? (
                  <Field label={t("identifier")}><input required className={inputCls} value={form.identifier} onChange={set("identifier")} autoComplete="username" /></Field>
                ) : (
                  <>
                    <Field label={t("fullName")}><input required minLength={2} className={inputCls} value={form.full_name} onChange={set("full_name")} autoComplete="name" /></Field>
                    <Field label={t("email")}><input type="email" className={inputCls} value={form.email} onChange={set("email")} autoComplete="email" /></Field>
                    <Field label={t("phone")}><input type="tel" className={inputCls} value={form.phone} onChange={set("phone")} autoComplete="tel" placeholder="+91" /></Field>
                  </>
                )}
                <ErrorNote error={error} />
                <Button type="submit" className="w-full" disabled={busy || (mode === "register" && !form.email && !form.phone)}>{t("sendCode")}</Button>
              </form>
            </>
          )}
          {step === "code" && (
            <form onSubmit={verify} className="space-y-3">
              {devCode && <p className="bg-sand-bg text-sand-text border border-sand-line rounded-md p-2 text-sm">{t("devCode")} <strong>{devCode}</strong></p>}
              <Field label={t("code")}><input required inputMode="numeric" pattern="\d{6}" maxLength={6} className={inputCls} value={code} onChange={(e) => setCode(e.target.value)} autoComplete="one-time-code" /></Field>
              <ErrorNote error={error} />
              <Button type="submit" className="w-full" disabled={busy}>{t("verify")}</Button>
              <Button type="button" variant="quiet" className="w-full" onClick={() => { setStep("details"); setCode(""); setDevCode(null); }}>{t("back")}</Button>
            </form>
          )}
        </Card>
      </div>
    </div>
  );
}
