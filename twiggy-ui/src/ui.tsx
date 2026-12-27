import { FormEvent, useState } from "react";
import { Diet, Profile } from "./services/api.service";
import { login, signup } from "./services/auth.service";

export const chip = (on: boolean) => `rounded-full border px-4 py-2 text-sm capitalize ${on ? "border-red-500 bg-red-600 text-white" : "border-white/15 text-zinc-300"}`;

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
          src="/brand/twiggy-genie-logo.svg"
          alt="Twiggy Genie"
          className="mx-auto h-auto w-56 max-w-full"
        />
        <h1 className="text-4xl font-bold leading-tight">Socho mat.<br />Genie se kaho.</h1>
        <p className="text-zinc-400">{signup ? "Create your account" : "Log in to start your order"}</p>
        {signup && <input className="field" name="name" placeholder="Your name" aria-label="Name" required />}
        <input className="field" name="email" type="email" placeholder="Email" aria-label="Email" required />
        <input className="field" name="password" type="password" minLength={8} placeholder="Password (8+ characters)" aria-label="Password" required />
        <button className="cta w-full">{signup ? "Sign up" : "Log in"}</button>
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

// Glass-pill bar: invites a chat, not a keyword search.
export function AskBar({ onAsk, onVoice }: { onAsk: (t: string) => void; onVoice: (set: (t: string) => void) => void }) {
  const [text, setText] = useState("");
  return (
    <form onSubmit={e => { e.preventDefault(); if (text.trim()) { onAsk(text); setText(""); } }}
      className="flex items-center gap-2 rounded-full border border-red-500/60 bg-white/5 p-2 shadow-[0_10px_50px_-12px_rgba(220,38,38,.55)]">
      <div className="flex flex-1 min-w-0 items-center rounded-full border border-white/10 bg-black px-4">
        <span aria-hidden>✨</span>
        <input value={text} onChange={e => setText(e.target.value)} aria-label="Search menu" placeholder="Search a dish or try spicy under ₹300" className="min-w-0 flex-1 bg-transparent px-3 py-3 outline-none" />
        <button type="button" aria-label="Speak" onClick={() => onVoice(setText)}>🎤</button>
      </div>
      <button className="cta shrink-0">Chat karo</button>
    </form>
  );
}

export function Guide({ profile, onProfile, onAsk }: { profile: Profile; onProfile: (p: Partial<Profile>) => Promise<void>; onAsk: (t: string) => void }) {
  const [open, setOpen] = useState(true);
  const [step, setStep] = useState(0);
  const titles = ["What do you eat?", "Any allergies? Tap all that apply.", "What’s the mood?"];
  return (
    <div className="fixed bottom-4 right-4 z-20 flex flex-col items-end gap-3">
      {open && <div role="dialog" aria-label="Order guide" className="card w-[min(20rem,calc(100vw-2rem))] !border-red-500/50 shadow-2xl">
        <p className="text-sm text-zinc-400">Step {step + 1} of 3</p>
        <h2 className="mb-3 font-bold">{titles[step]}</h2>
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
      </div>}
      <button className="cta shadow-xl" onClick={() => setOpen(!open)}>{open ? "Close guide" : "🧞 Help me choose"}</button>
    </div>
  );
}
