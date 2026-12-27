import { FormEvent, useEffect, useRef, useState } from "react";
import { Diet, Profile } from "./services/api.service";
import { login, signup } from "./services/auth.service";

export const chip = (on: boolean) => `cursor-pointer rounded-full border px-4 py-2 text-sm capitalize transition duration-150 active:scale-95 disabled:cursor-not-allowed disabled:opacity-50 ${on ? "border-red-500 bg-red-600 text-white hover:bg-red-500" : "border-white/15 text-zinc-300 hover:border-red-400 hover:bg-red-500/10 hover:text-white"}`;

export function Login({ onLogin }: { onLogin: () => Promise<void> }) {
  const [signup, setSignup] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const submit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    setBusy(true); setError("");
    try {
      const email = String(f.get("email"));
      const password = String(f.get("password"));
      if (signup) {
        await signupUser(email, password, String(f.get("name")));
        setError("Account created. If email confirmation is enabled, confirm your email and then log in.");
        setSignup(false);
      } else {
        await login(email, password);
        await onLogin();
      }
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unable to sign in.");
    } finally { setBusy(false); }
  };
  return (
    <main className="min-h-screen grid place-items-center p-5 bg-[radial-gradient(circle_at_top,#3b0710,#000_60%)]">
      <form onSubmit={submit} className="card w-full max-w-md space-y-4">
        <img
          src="/brand/twiggy-genie-logo.png"
          alt="Twiggy Genie"
          className="mx-auto h-auto w-56 max-w-full"
        />
        <h1 className="text-4xl font-bold leading-tight">Socho mat.<br />Genie se kaho.</h1>
        <p className="text-zinc-400">{signup ? "Create your account" : "Log in to start your order"}</p>
        {signup && <label className="block text-sm">Name<input className="field mt-1" name="name" autoComplete="name" required /></label>}
        <label className="block text-sm">Email<input className="field mt-1" name="email" type="email" autoComplete="email" required /></label>
        <label className="block text-sm">Password<input className="field mt-1" name="password" type="password" autoComplete={signup ? "new-password" : "current-password"} minLength={8} required /></label>
        <button disabled={busy} className="cta w-full">{busy ? "Please wait…" : signup ? "Sign up" : "Log in"}</button>
        {error && <p role="alert" className="text-sm text-amber-300">{error}</p>}
        <button type="button" className="w-full text-sm text-zinc-400 underline" onClick={() => setSignup(!signup)}>
          {signup ? "I already have an account" : "New here? Create an account"}
        </button>
      </form>
    </main>
  );
}

async function signupUser(email: string, password: string, name: string) {
  return signup(email, password, name);
}

export function StarIcon({ className = "h-4 w-4" }: { className?: string }) {
  return <svg aria-hidden="true" className={className} viewBox="0 0 20 20" fill="currentColor"><path d="m10 1.6 2.55 5.17 5.7.83-4.13 4.02.98 5.68L10 14.62l-5.1 2.68.98-5.68L1.75 7.6l5.7-.83L10 1.6Z" /></svg>;
}

function SearchIcon() {
  return <svg aria-hidden="true" className="h-5 w-5 shrink-0 text-zinc-500" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"><circle cx="10.8" cy="10.8" r="6.8" /><path d="m16 16 4.2 4.2" /></svg>;
}

function MicIcon() {
  return <svg aria-hidden="true" className="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><rect x="9" y="3" width="6" height="12" rx="3" /><path d="M5.5 11.5a6.5 6.5 0 0 0 13 0M12 18v3m-4 0h8" /></svg>;
}

// Glass-pill bar for the authenticated Genie conversation.
export function AskBar({ onAsk, onVoice, busy = false }: { onAsk: (t: string) => void; onVoice: (set: (t: string) => void) => void; busy?: boolean }) {
  const [text, setText] = useState("");
  return (
    <form onSubmit={e => { e.preventDefault(); if (text.trim()) { onAsk(text); setText(""); } }}
      className="flex items-center gap-2 rounded-full border border-red-500/60 bg-white/5 p-2 shadow-[0_10px_50px_-12px_rgba(220,38,38,.55)]">
      <div className="flex flex-1 min-w-0 items-center rounded-full border border-white/10 bg-black px-4">
        <SearchIcon />
        <input value={text} disabled={busy} onChange={e => setText(e.target.value)} aria-label="Message Genie" placeholder="Ask Genie what you’re craving..." className="min-w-0 flex-1 bg-transparent px-3 py-3 outline-none disabled:opacity-60" />
        <button type="button" disabled={busy} aria-label="Use voice input" title="Use voice input" className="rounded-full p-2 text-zinc-400 hover:bg-white/10 hover:text-white" onClick={() => onVoice(setText)}><MicIcon /></button>
      </div>
      <button disabled={busy || !text.trim()} className="cta shrink-0 disabled:cursor-not-allowed disabled:opacity-50">{busy ? "Thinking…" : "Send"}</button>
    </form>
  );
}

export function Guide({ profile, onProfile, onAsk }: { profile: Profile; onProfile: (p: Partial<Profile>) => Promise<void>; onAsk: (t: string) => void }) {
  const [open, setOpen] = useState(false);
  const [step, setStep] = useState(0);
  const trigger = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (!open) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") { setOpen(false); trigger.current?.focus(); }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open]);
  const titles = ["What do you eat?", "Any allergies? Tap all that apply.", "What’s the mood?"];
  return (
    <div className="fixed bottom-4 right-4 z-20 flex flex-col items-end gap-3">
      <div id="order-guide" role="dialog" aria-labelledby="order-guide-title" hidden={!open} className="card max-h-[min(70vh,36rem)] w-[min(20rem,calc(100vw-2rem))] overflow-y-auto !border-red-500/50 shadow-2xl">
        <p className="text-sm text-zinc-400">Step {step + 1} of 3</p>
        <h2 id="order-guide-title" className="mb-3 font-bold">{titles[step]}</h2>
        <div className="flex flex-wrap gap-2">
          {step === 0 && (["veg", "jain", "eggetarian", "nonveg"] as Diet[]).map(x =>
            <button key={x} className={chip(profile.diet === x)} onClick={() => { void onProfile({ diet: x }); setStep(1); }}>{x}</button>)}
          {step === 1 && ["peanut", "dairy", "gluten", "egg"].map(a => {
            const on = profile.allergens.includes(a);
            return <button key={a} aria-pressed={on} className={chip(on)} onClick={() => void onProfile({ allergens: on ? profile.allergens.filter(x => x !== a) : [...profile.allergens, a] })}>{a}</button>;
          })}
          {step === 2 && ["Something spicy", "Something under ₹200", "Food in 20 min"].map(q =>
            <button key={q} className={chip(false)} onClick={() => { setOpen(false); setStep(0); onAsk(q); }}>{q}</button>)}
        </div>
        <div className="mt-4 flex justify-between text-sm">
          <button disabled={!step} className="disabled:opacity-30" onClick={() => setStep(step - 1)}>Back</button>
          {step === 1 && <button className="font-bold text-red-400" onClick={() => setStep(2)}>Next</button>}
        </div>
      </div>
      <button ref={trigger} type="button" className="cta shadow-xl" aria-expanded={open} aria-controls="order-guide" onClick={() => setOpen(!open)}>{open ? "Close guide" : <><svg aria-hidden="true" className="mr-2 inline h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"><circle cx="12" cy="12" r="9"/><path d="M9.6 9a2.5 2.5 0 1 1 4.2 1.8c-1.1 1-1.8 1.3-1.8 2.7m0 3h.01"/></svg>Help me choose</>}</button>
    </div>
  );
}
