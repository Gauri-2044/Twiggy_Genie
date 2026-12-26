import { useEffect, useState } from "react";
import { allowed, Dish, dishes, Profile } from "./data";
import { AskBar, chip, Guide, Login, Thinking } from "./ui";

type Msg = { me?: boolean; text: string; steps?: string[]; picks?: Dish[] };
const tabs = ["Home", "Chat", "Cart", "Orders", "Profile"] as const;
const stages = ["Placed", "Accepted", "Preparing", "Out for delivery", "Delivered"];

export default function App() {
  const [user, setUser] = useState("");
  const [tab, setTab] = useState<(typeof tabs)[number]>("Home");
  const [profile, setProfile] = useState<Profile>({ diet: "veg", allergens: [], budget: 500 });
  const [cart, setCart] = useState<Record<string, number>>({});
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [preview, setPreview] = useState(0);
  const [order, setOrder] = useState(-1);
  const items = dishes.filter(d => cart[d.id]);
  const total = items.reduce((s, d) => s + d.price * cart[d.id], 0);
  const say = (m: Msg) => setMsgs(a => [...a, m]);

  useEffect(() => {
    if (order < 0 || order >= 4) return;
    const t = setTimeout(() => setOrder(order + 1), 3000);
    return () => clearTimeout(t);
  }, [order]);

  const qty = (id: string, n: number) => {
    setPreview(0);
    setCart(c => { const x = { ...c, [id]: Math.min(n, 20) }; if (n < 1) delete x[id]; return x; });
  };
  const update = (p: Profile) => {
    setProfile(p); setPreview(0);
    setCart(c => Object.fromEntries(Object.entries(c).filter(([id]) => allowed(dishes.find(d => d.id === id)!, p))));
  };
  const add = (d: Dish) => allowed(d, profile) && qty(d.id, (cart[d.id] || 0) + 1);
  const reply = (text: string, steps: string[], picks?: Dish[]) => say({ text, steps, picks });
  const showPreview = () => {
    setTab("Chat");
    if (!total) return reply("Your cart is empty. Pick a dish first.", ["Checking your cart"]);
    setPreview(1);
    reply(`Total ₹${total}${total > profile.budget ? `, above your ₹${profile.budget} budget` : ""}. Say yes to place it.`, ["Reading your cart", "Checking diet and allergies", "Calculating the total"]);
  };
  const confirm = () => {
    if (!preview) return showPreview();
    if (total > 2000 && preview === 1) { setPreview(2); return reply(`₹${total} is a big order. Say yes once more.`, ["Total is above ₹2,000"]); }
    setPreview(0); setCart({}); setOrder(0);
    reply("Order placed (demo). See the Orders tab.", ["Got your confirmation", "Placing the order"]);
  };

  // Mock agent: replace with your streaming chat API.
  const ask = (raw: string) => {
    setTab("Chat"); say({ me: true, text: raw });
    const t = raw.trim().toLowerCase();
    if (/^(yes|haan|ha|confirm|kar do)[.! ]*$/.test(t)) return confirm();
    if (/^(no|nahi|cancel)[.! ]*$/.test(t)) { setPreview(0); return reply("Okay, nothing was ordered.", ["Cancelling the preview"]); }
    if (/checkout|order kar|place/.test(t)) return showPreview();
    let p = profile;
    if (/peanut|moongphali/.test(t) && !p.allergens.includes("peanut")) update(p = { ...p, allergens: [...p.allergens, "peanut"] });
    const max = Number(t.match(/(?:under|₹|rs\.?)\s*₹?(\d+)/)?.[1]) || p.budget;
    const mins = Number(t.match(/(\d+)\s*min/)?.[1]) || 99;
    const spicy = /spicy|teekha|tikha/.test(t);
    const named = dishes.filter(d => d.name.toLowerCase().split(" ").some(w => t.includes(w)));
    if (!spicy && !named.length && max === p.budget && mins === 99) return reply("Do you feel like something spicy, or something mild?", ["Your request is open-ended"]);
    const picks = (named.length ? named : dishes).filter(d => allowed(d, p) && d.price <= max && d.mins <= mins && (!spicy || d.spicy)).slice(0, 3);
    reply(picks.length ? "These fit you:" : "Nothing matches. Try a higher price or more time.",
      [`Diet: ${p.diet}. Avoiding: ${p.allergens.join(", ") || "nothing"}`, `Price up to ₹${max}${mins < 99 ? `, within ${mins} min` : ""}`, `Found ${picks.length} matching dishes`], picks);
  };

  const voice = (set: (t: string) => void) => {
    const SR = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SR) return alert("Voice isn’t supported here. Try Chrome.");
    const r = new SR(); r.lang = "en-IN";
    r.onresult = (e: any) => set(e.results[0][0].transcript);
    r.start();
  };

  const card = (d: Dish) => (
    <div key={d.id} className="card flex items-center gap-4 !p-4">
      <span className="text-4xl">{d.emoji}</span>
      <div className="flex-1"><b>{d.name}</b><p className="text-sm text-zinc-400">₹{d.price}, {d.mins} min</p></div>
      <button className={chip(!!cart[d.id])} onClick={() => add(d)}>{cart[d.id] ? `Added ${cart[d.id]}` : "Add"}</button>
    </div>
  );

  if (!user) return <Login onLogin={setUser} />;
  return (
    <div className="mx-auto max-w-4xl px-4 pb-48">
      <header className="sticky top-0 z-10 space-y-3 bg-black/90 py-4 backdrop-blur">
        <div className="flex justify-between"><b>Twiggy <span className="text-red-500">Genie</span></b><span className="text-sm text-zinc-400">Hi, {user}</span></div>
        <AskBar onAsk={ask} onVoice={voice} />
        <nav className="flex gap-1 overflow-x-auto">
          {tabs.map(x => <button key={x} aria-current={tab === x} onClick={() => setTab(x)} className={`shrink-0 border-b-2 px-4 py-2 ${tab === x ? "border-red-500 font-bold" : "border-transparent text-zinc-400"}`}>{x}{x === "Cart" && total > 0 ? ` (₹${total})` : ""}</button>)}
        </nav>
      </header>

      {tab === "Home" && <section className="space-y-4 py-4">
        <h1 className="text-3xl font-bold">Menu scroll kyun? Bas baat karo.</h1>
        <div className="grid gap-3 sm:grid-cols-2">{dishes.filter(d => allowed(d, profile)).map(card)}</div>
      </section>}

      <section className={tab === "Chat" ? "space-y-4 py-4" : "hidden"} aria-live="polite">
        {!msgs.length && <p className="text-zinc-400">Type above or use the guide. Genie will show each step it takes.</p>}
        {msgs.map((m, i) => <div key={i} className={m.me ? "text-right" : "space-y-2"}>
          {m.me ? <p className="inline-block rounded-2xl bg-red-600 px-4 py-2">{m.text}</p> : <Thinking steps={m.steps!} text={m.text} />}
          {m.picks?.map(card)}
        </div>)}
        {preview > 0 && <button className="cta" onClick={confirm}>Confirm order, ₹{total}</button>}
      </section>

      {tab === "Cart" && <section className="card mt-4 space-y-3">
        {!items.length && <p>Your cart is empty. Ask Genie for a dish.</p>}
        {items.map(d => <div key={d.id} className="flex items-center gap-3">
          <span className="flex-1">{d.emoji} {d.name}</span>
          <button aria-label={`Remove one ${d.name}`} className={chip(false)} onClick={() => qty(d.id, cart[d.id] - 1)}>−</button>
          <b>{cart[d.id]}</b>
          <button aria-label={`Add one ${d.name}`} className={chip(false)} onClick={() => qty(d.id, cart[d.id] + 1)}>+</button>
        </div>)}
        {total > 0 && <button className="cta w-full" onClick={showPreview}>Preview order, ₹{total}</button>}
      </section>}

      {tab === "Orders" && <section className="card mt-4">
        {order < 0 ? <p>No orders yet.</p> : stages.map((s, i) => <p key={s} className={i <= order ? "font-bold text-green-400" : "text-zinc-600"}>{i <= order ? "●" : "○"} {s}</p>)}
      </section>}

      {tab === "Profile" && <section className="card mt-4 space-y-4">
        <p>Change your diet and allergies in “Help me choose”.</p>
        <p className="text-zinc-400">Diet: {profile.diet}. Allergies: {profile.allergens.join(", ") || "none"}.</p>
        <label className="block">Budget ₹{profile.budget}
          <input type="range" min="100" max="3000" step="50" value={profile.budget} onChange={e => update({ ...profile, budget: +e.target.value })} className="w-full accent-red-600" />
        </label>
        <button className={chip(false)} onClick={() => location.reload()}>Log out</button>
      </section>}

      <Guide profile={profile} onProfile={update} onAsk={ask} />
    </div>
  );
}
