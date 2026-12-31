import { FormEvent, ReactNode, useCallback, useEffect, useRef, useState } from "react";
import { supabase } from "./lib/supabase";
import { Address, api, Cart, Dish, Favorite, Order, OrderPreview, Profile, Restaurant, RestaurantDetail } from "./services/api.service";
import { AskBar, chip, Guide, Login, StarIcon } from "./ui";

type ToolTrace = { name: string; summary?: string; error?: string; status: "running" | "completed" | "failed" };
type Message = {
  id: string;
  me?: boolean;
  text: string;
  trace?: ToolTrace[];
  pending?: boolean;
  confirmation?: { total?: number; requires_extra_approval?: boolean };
};
const tabs = ["Home", "Chat", "Favorites", "Cart", "Orders", "Profile"] as const;
const cities = ["Bengaluru", "Chennai", "Delhi", "Hyderabad", "Mumbai", "Pune"];
const emptyCart: Cart = { id: "", restaurant_id: null, items: [], total: 0 };

function formatMoney(value: unknown): string {
  const amount = typeof value === "number" ? value : typeof value === "string" ? Number(value) : NaN;
  return Number.isFinite(amount) ? amount.toFixed(2) : "—";
}

export default function App() {
  const [signedIn, setSignedIn] = useState(false);
  const [email, setEmail] = useState("");
  const [profile, setProfile] = useState<Profile | null>(null);
  const [tab, setTab] = useState<(typeof tabs)[number]>("Home");
  const [restaurantDishes, setRestaurantDishes] = useState<Dish[]>([]);
  const [restaurants, setRestaurants] = useState<Restaurant[]>([]);
  const [restaurantDetail, setRestaurantDetail] = useState<RestaurantDetail | null>(null);
  const [cart, setCart] = useState<Cart>(emptyCart);
  const [orders, setOrders] = useState<Order[]>([]);
  const [favorites, setFavorites] = useState<Favorite[]>([]);
  const [addresses, setAddresses] = useState<Address[]>([]);
  const [messages, setMessages] = useState<Message[]>([]);
  const [agentConversationId, setAgentConversationId] = useState<string | null>(null);
  const [preview, setPreview] = useState<OrderPreview | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const tabRefs = useRef<Array<HTMLButtonElement | null>>([]);

  const loadProfile = useCallback(async () => {
    const result = await api.profile();
    setProfile(result);
    return result;
  }, []);

  const refreshCart = useCallback(async () => setCart(await api.cart()), []);
  const refreshOrders = useCallback(async () => setOrders(await api.orders()), []);

  const loadApp = useCallback(async () => {
    setBusy(true); setError("");
    try {
      const { data: { user } } = await supabase!.auth.getUser();
      setEmail(user?.email ?? "");
      setSignedIn(true);
      const loadedProfile = await loadProfile();
      const [cityRestaurants, currentCart, currentOrders] = await Promise.all([
        api.restaurants(loadedProfile.city), api.cart(), api.orders(),
      ]);
      setRestaurants(cityRestaurants); setRestaurantDetail(null); setRestaurantDishes([]);
      setCart(currentCart); setOrders(currentOrders);
      const [savedFavorites, savedAddresses] = await Promise.all([api.favorites(), api.addresses()]);
      setFavorites(savedFavorites); setAddresses(savedAddresses);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unable to load your account.");
    } finally { setBusy(false); }
  }, [loadProfile]);

  useEffect(() => {
    if (!supabase) {
      setError("Supabase is not configured. Set VITE_SUPABASE_URL and VITE_SUPABASE_KEY in twiggy-ui/.env.local.");
      return;
    }
    let active = true;
    void supabase.auth.getSession().then(({ data }) => {
      if (active && data.session) void loadApp();
    }).catch(cause => setError(cause instanceof Error ? cause.message : "Unable to restore session."));
    const { data: { subscription } } = supabase.auth.onAuthStateChange((_event, session) => {
      if (!session) { setSignedIn(false); setProfile(null); setCart(emptyCart); setOrders([]); setFavorites([]); setMessages([]); setAgentConversationId(null); }
    });
    return () => { active = false; subscription.unsubscribe(); };
  }, [loadApp]);

  const updateProfile = async (values: Partial<Profile>) => {
    if (!profile) return;
    const changingCity = values.city !== undefined && values.city !== profile.city;
    const changingFoodPrefs = values.diet !== undefined || values.allergens !== undefined;
    setBusy(true);
    setError(""); setNotice("");
    try {
      const updated = await api.updateProfile(values);
      setProfile(updated);
      if (changingCity) {
        const cityRestaurants = await api.restaurants(updated.city);
        setRestaurants(cityRestaurants); setRestaurantDetail(null); setRestaurantDishes([]);
        setNotice(`City updated to ${updated.city}; loaded ${cityRestaurants.length} restaurants.`);
      } else if (changingFoodPrefs && restaurantDetail) {
        setRestaurantDishes(await api.restaurantMenu(restaurantDetail.id, { diet: updated.diet, exclude_allergens: updated.allergens }));
        setNotice("Dietary preferences saved and menu refreshed.");
      } else {
        setNotice("Profile preferences saved.");
      }
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Profile update failed."); }
    finally { setBusy(false); }
  };

  const reloadCatalog = async () => {
    if (!profile) return;
    setBusy(true); setError(""); setNotice("");
    try {
      const cityRestaurants = await api.restaurants(profile.city);
      setRestaurants(cityRestaurants); setRestaurantDetail(null); setRestaurantDishes([]);
      setNotice(`Loaded ${cityRestaurants.length} restaurants in ${profile.city}.`);
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Catalog refresh failed."); }
    finally { setBusy(false); }
  };

  const openRestaurant = async (restaurant: Restaurant) => {
    if (!profile) return;
    setBusy(true); setError(""); setNotice("");
    try {
      const [detail, menu] = await Promise.all([
        api.restaurant(restaurant.id),
        api.restaurantMenu(restaurant.id, { diet: profile.diet, exclude_allergens: profile.allergens }),
      ]);
      setRestaurantDetail(detail);
      setRestaurantDishes(menu);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not load restaurant details.");
    } finally { setBusy(false); }
  };

  const append = (message: Omit<Message, "id">) => setMessages(current => [...current, { ...message, id: crypto.randomUUID() }]);

  const sendAgentMessage = async (raw: string) => {
    const message = raw.trim();
    if (!message || busy) return;
    const assistantId = crypto.randomUUID();
    setTab("Chat");
    setMessages(current => [...current,
      { id: crypto.randomUUID(), me: true, text: message },
      { id: assistantId, text: "", trace: [], pending: true },
    ]);
    setBusy(true); setError(""); setNotice("");

    const updateAssistant = (update: (current: Message) => Message) => {
      setMessages(current => current.map(item => item.id === assistantId ? update(item) : item));
    };

    try {
      await api.agentChat(message, agentConversationId, ({ type, data }) => {
        if (type === "message_start" || type === "message_end") {
          if (typeof data.conversation_id === "string") setAgentConversationId(data.conversation_id);
        }
        if (type === "text_delta" && typeof data.text === "string") {
          updateAssistant(item => ({ ...item, text: item.text + (data.text as string) }));
        }
        if (type === "tool_call_started") {
          const name = typeof data.name === "string" ? data.name : "Commerce tool";
          updateAssistant(item => ({ ...item, trace: [...(item.trace ?? []), { name, status: "running" }] }));
        }
        if (type === "tool_call_completed") {
          const name = typeof data.name === "string" ? data.name : "Commerce tool";
          const toolError = typeof data.error === "string" ? data.error : undefined;
          updateAssistant(item => {
            const trace = [...(item.trace ?? [])];
            let runningIndex = -1;
            for (let index = trace.length - 1; index >= 0; index--) {
              if (trace[index].name === name && trace[index].status === "running") { runningIndex = index; break; }
            }
            const entry: ToolTrace = { name, summary: typeof data.summary === "string" ? data.summary : undefined, error: toolError, status: toolError ? "failed" : "completed" };
            if (runningIndex >= 0) trace[runningIndex] = entry;
            else trace.push(entry);
            return { ...item, trace };
          });
        }
        if (type === "confirmation_required") {
          updateAssistant(item => ({ ...item, confirmation: {
            total: typeof data.total === "number" ? data.total : typeof data.total === "string" ? Number(data.total) : undefined,
            requires_extra_approval: data.requires_extra_approval === true,
          } }));
        }
        if (type === "cart_updated") void refreshCart();
        if (type === "order_placed") void Promise.all([refreshCart(), refreshOrders()]);
        if (type === "error") {
          updateAssistant(item => ({ ...item, text: String(data.message ?? "Genie could not complete that request.") }));
        }
        if (type === "message_end") updateAssistant(item => ({ ...item, pending: false }));
      });
    } catch (cause) {
      updateAssistant(item => ({ ...item, text: item.text || (cause instanceof Error ? cause.message : "Genie could not complete that request.") }));
    } finally {
      updateAssistant(item => ({ ...item, pending: false }));
      setBusy(false);
    }
  };

  const ask = (text: string) => {
    if (preview && /^(yes|haan|ha|confirm|kar do)[.! ]*$/i.test(text.trim())) { void placePreview(); return; }
    if (preview && /^(no|nahi|cancel)[.! ]*$/i.test(text.trim())) { setPreview(null); setNotice("Order preview cleared."); return; }
    void sendAgentMessage(text);
  };
  const addDish = async (dish: Dish) => {
    setBusy(true); setError(""); setNotice("");
    try {
      await api.addCartItem(dish.id);
      await refreshCart();
      setPreview(null);
      setNotice(`${dish.name} added to your cart.`);
    }
    catch (cause) { setError(cause instanceof Error ? cause.message : "Could not add item."); }
    finally { setBusy(false); }
  };

  const toggleFavorite = async (dish: Dish) => {
    const saved = favorites.some(item => item.dish.id === dish.id);
    setBusy(true); setError(""); setNotice("");
    try {
      if (saved) await api.removeFavorite(dish.id);
      else await api.addFavorite(dish.id);
      setFavorites(await api.favorites());
      setNotice(saved ? `${dish.name} removed from favorites.` : `${dish.name} saved to favorites.`);
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Favorite update failed."); }
    finally { setBusy(false); }
  };

  const removeAddress = async (id: string) => {
    setBusy(true); setError("");
    try { await api.removeAddress(id); setAddresses(await api.addresses()); }
    catch (cause) { setError(cause instanceof Error ? cause.message : "Address update failed."); }
    finally { setBusy(false); }
  };

  const setDefaultAddress = async (id: string) => {
    setBusy(true); setError("");
    try { await api.updateAddress(id, { is_default: true }); setAddresses(await api.addresses()); }
    catch (cause) { setError(cause instanceof Error ? cause.message : "Address update failed."); }
    finally { setBusy(false); }
  };

  const changeQuantity = async (item: Cart["items"][number], quantity: number) => {
    setBusy(true); setError("");
    try {
      if (quantity < 1) await api.removeCartItem(item.id);
      else await api.updateCartItem(item.id, quantity);
      await refreshCart(); setPreview(null);
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Cart update failed."); }
    finally { setBusy(false); }
  };

  const showPreview = async () => {
    setBusy(true); setError("");
    try {
      const result = await api.previewOrder();
      setPreview(result); setTab("Cart");
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Order preview failed."); }
    finally { setBusy(false); }
  };

  const placePreview = async () => {
    if (!preview) return;
    setBusy(true); setError("");
    try {
      const order = await api.placeOrder(preview.confirmation_id);
      setPreview(null); await Promise.all([refreshCart(), refreshOrders()]);
      setTab("Orders"); append({ text: `Order ${order.id} placed. Current status: ${order.status}.` });
    } catch (cause) {
      const message = cause instanceof Error ? cause.message : "Could not place order.";
      setError(message);
      if (/second confirmation/i.test(message)) append({ text: "This order needs a second confirmation. Confirm again to place it." });
      else if (/changed after preview|expired|already used/i.test(message)) setPreview(null);
    } finally { setBusy(false); }
  };

  const doLogout = async () => {
    const { error: logoutError } = await api.logout();
    if (logoutError) { setError(logoutError.message); return; }
    setSignedIn(false); setProfile(null); setCart(emptyCart); setOrders([]); setFavorites([]); setMessages([]); setAgentConversationId(null);
  };

  const voice = (set: (text: string) => void) => {
    const Speech = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!Speech) { setError("Voice input is not supported by this browser."); return; }
    const recognition = new Speech(); recognition.lang = "en-IN";
    recognition.onresult = (event: any) => set(event.results[0][0].transcript);
    recognition.start();
  };

  if (!signedIn) return <><Login onLogin={loadApp} />{error && <p role="alert" className="fixed bottom-4 left-4 right-4 mx-auto max-w-xl rounded-xl bg-zinc-900 p-3 text-amber-300">{error}</p>}</>;
  if (!profile) return <ProfileSetup email={email} busy={busy} error={error} onSave={async values => {
    setBusy(true); setError("");
    try {
      const created = await api.updateProfile(values);
      setProfile(created);
      const [cityRestaurants, currentCart, currentOrders] = await Promise.all([
        api.restaurants(created.city), api.cart(), api.orders(),
      ]);
      setRestaurants(cityRestaurants); setRestaurantDetail(null); setRestaurantDishes([]);
      setCart(currentCart); setOrders(currentOrders);
      const [savedFavorites, savedAddresses] = await Promise.all([api.favorites(), api.addresses()]);
      setFavorites(savedFavorites); setAddresses(savedAddresses);
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Profile setup failed."); }
    finally { setBusy(false); }
  }} />;

  const card = (dish: Dish) => {
    const isSaved = favorites.some(item => item.dish.id === dish.id);
    const cartQuantity = cart.items.find(item => item.dish.id === dish.id)?.quantity ?? 0;
    return (
      <article key={dish.id} className="group flex h-full flex-col justify-between rounded-3xl border border-white/10 bg-zinc-950/90 p-5 transition duration-200 hover:-translate-y-0.5 hover:border-red-500/40 hover:bg-zinc-900">
        <div>
          <div className="mb-4 flex flex-wrap items-center gap-2 text-xs">
            <span className={`rounded-full px-2.5 py-1 font-semibold ${dish.veg_type === "veg" ? "bg-emerald-500/10 text-emerald-300" : "bg-orange-500/10 text-orange-300"}`}>{dish.veg_type.toUpperCase()}</span>
            {dish.jain_friendly && <span className="rounded-full border border-amber-400/20 bg-amber-400/10 px-2.5 py-1 text-amber-200">Jain friendly</span>}
            <span className="rounded-full border border-white/10 px-2.5 py-1 text-zinc-400">{dish.prep_minutes} min</span>
            <span className="ml-auto inline-flex items-center gap-1 text-zinc-500"><StarIcon className="h-3.5 w-3.5 fill-amber-300 text-amber-300" />{dish.rating.toFixed(1)}</span>
          </div>
          <h3 className="text-lg font-semibold tracking-tight text-white">{dish.name}</h3>
          {dish.allergens?.length ? <p className="mt-2 text-xs text-zinc-500">Contains {dish.allergens.join(", ")}</p> : <p className="mt-2 text-xs text-zinc-500">No allergens listed</p>}
        </div>
        <div className="mt-5 flex items-end justify-between gap-3 border-t border-white/10 pt-4">
          <span className="text-xl font-bold text-white">₹{dish.price.toFixed(2)}</span>
          <div className="flex gap-2">
            <button type="button" disabled={busy} aria-pressed={isSaved} className={chip(isSaved)} onClick={() => void toggleFavorite(dish)}>{isSaved ? "Saved ✓" : "Save"}</button>
            <button type="button" disabled={busy || !dish.is_available} className="rounded-full bg-red-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-red-500 active:scale-95 disabled:cursor-not-allowed disabled:opacity-50" onClick={() => void addDish(dish)}>{!dish.is_available ? "Unavailable" : cartQuantity ? `Add more · ${cartQuantity} in cart` : "+ Add"}</button>
          </div>
        </div>
      </article>
    );
  };
  return (
    <div className="mx-auto max-w-6xl px-4 pb-48">
      <header className="sticky top-0 z-10 space-y-3 bg-black/90 py-4 backdrop-blur">
        <div className="flex items-center justify-between gap-3">
          <img src="/brand/twiggy-genie-logo.png" alt="Twiggy Genie" className="h-auto w-36 sm:w-44" />
          <span className="text-right text-sm text-zinc-400">Hi, {profile.full_name || email}</span>
        </div>
        <AskBar onAsk={ask} onVoice={voice} busy={busy} />
        <nav aria-label="Main navigation" role="tablist" className="flex gap-1 overflow-x-auto">
          {tabs.map((item, index) => <button key={item} ref={element => { tabRefs.current[index] = element; }} id={`tab-${item.toLowerCase()}`} type="button" role="tab" aria-selected={tab === item} aria-controls="main-panel" tabIndex={tab === item ? 0 : -1} onKeyDown={event => {
            if (event.key === "ArrowRight" || event.key === "ArrowLeft" || event.key === "Home" || event.key === "End") {
              event.preventDefault();
              const next = event.key === "Home" ? 0 : event.key === "End" ? tabs.length - 1 : (index + (event.key === "ArrowRight" ? 1 : -1) + tabs.length) % tabs.length;
              setTab(tabs[next]); tabRefs.current[next]?.focus();
            }
          }} onClick={() => setTab(item)} className={`shrink-0 border-b-2 px-4 py-2 ${tab === item ? "border-red-500 font-bold" : "border-transparent text-zinc-400"}`}>{item}{item === "Cart" && cart.total > 0 ? ` (₹${formatMoney(cart.total)})` : ""}</button>)}
        </nav>
      </header>

      {error && <div role="alert" className="my-3 rounded-xl border border-amber-500/40 bg-amber-950/40 p-3 text-sm text-amber-200">{error}</div>}
      {notice && <div role="status" className="my-3 rounded-xl border border-emerald-500/40 bg-emerald-950/40 p-3 text-sm text-emerald-200">✓ {notice}</div>}
      {busy && <p className="py-2 text-sm text-zinc-500" aria-live="polite">Working with the API…</p>}

      <main id="main-panel" role="tabpanel" aria-labelledby={`tab-${tab.toLowerCase()}`} tabIndex={0} className="focus-visible:outline focus-visible:outline-2 focus-visible:outline-amber-300 focus-visible:outline-offset-2">
      {tab === "Home" && (restaurantDetail ? (
        <section className="space-y-7 py-5">
          <button type="button" className={chip(false)} onClick={() => { setRestaurantDetail(null); setRestaurantDishes([]); }}>← All restaurants in {profile.city}</button>
          <article className="overflow-hidden rounded-[2rem] border border-white/10 bg-gradient-to-br from-red-950/70 via-zinc-950 to-zinc-950 p-6 sm:p-9">
            <div className="flex flex-wrap items-center gap-2 text-xs font-medium">
              <span className="rounded-full bg-white/10 px-3 py-1.5 text-zinc-200">{restaurantDetail.cuisine}</span>
              <span className={`rounded-full px-3 py-1.5 ${restaurantDetail.is_open ? "bg-emerald-500/15 text-emerald-300" : "bg-zinc-700/60 text-zinc-300"}`}>{restaurantDetail.is_open ? "Open now" : "Closed"}</span>
            </div>
            <h1 className="mt-5 text-3xl font-bold tracking-tight sm:text-5xl">{restaurantDetail.name}</h1>
            <p className="mt-3 max-w-2xl leading-7 text-zinc-300">{restaurantDetail.description}</p>
            <div className="mt-6 grid gap-3 text-sm text-zinc-300 sm:grid-cols-3">
              <div className="rounded-2xl border border-white/10 bg-black/25 p-4"><span className="block text-xs uppercase tracking-wider text-zinc-500">Rating</span><b className="mt-1 inline-flex items-center gap-1 text-lg"><StarIcon className="h-4 w-4 fill-amber-300 text-amber-300" />{restaurantDetail.rating.toFixed(1)}</b></div>
              <div className="rounded-2xl border border-white/10 bg-black/25 p-4"><span className="block text-xs uppercase tracking-wider text-zinc-500">City</span><b className="mt-1 block text-lg">{restaurantDetail.city}</b></div>
              <div className="rounded-2xl border border-white/10 bg-black/25 p-4"><span className="block text-xs uppercase tracking-wider text-zinc-500">Hours</span><b className="mt-1 block text-lg">{restaurantDetail.opening_time.slice(0, 5)} – {restaurantDetail.closing_time.slice(0, 5)}</b></div>
            </div>
          </article>
          <div className="flex items-end justify-between gap-4"><div><p className="text-sm font-semibold uppercase tracking-[.18em] text-red-300">Menu</p><h2 className="mt-1 text-2xl font-bold">What sounds good?</h2><p className="mt-1 text-sm text-zinc-400">Filtered for your {profile.diet} profile and saved allergens.</p></div><span className="text-sm text-zinc-500">{restaurantDishes.length} dishes</span></div>
          {restaurantDishes.length ? <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{restaurantDishes.map(card)}</div> : <p className="rounded-2xl border border-white/10 bg-zinc-950 p-6 text-zinc-400">No dishes at this restaurant match your current profile filters.</p>}
        </section>
      ) : (
        <section className="space-y-7 py-5">
          <div className="flex flex-wrap items-end justify-between gap-4"><div><p className="text-sm font-semibold uppercase tracking-[.18em] text-red-300">Good food, good mood</p><h1 className="mt-1 text-3xl font-bold tracking-tight sm:text-4xl">Restaurants in {profile.city}</h1><p className="mt-2 text-zinc-400">Explore local kitchens and find your next favourite.</p></div><div className="flex items-center gap-3"><span className="text-sm text-zinc-500">{restaurants.length} places</span><button type="button" disabled={busy} className={chip(false)} onClick={() => void reloadCatalog()}>↻ Refresh</button></div></div>
          {restaurants.length === 0 ? <div className="rounded-3xl border border-dashed border-white/15 bg-zinc-950/60 p-10 text-center"><p className="text-lg font-semibold">No restaurants found in {profile.city}</p><p className="mt-2 text-sm text-zinc-400">Try another city in Profile, or refresh the catalog.</p><button type="button" disabled={busy} className="cta mt-5" onClick={() => void reloadCatalog()}>Refresh catalog</button></div> : <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{restaurants.map(restaurant => <article key={restaurant.id} className="group flex min-h-64 flex-col overflow-hidden rounded-3xl border border-white/10 bg-gradient-to-br from-zinc-900 via-zinc-950 to-black p-5 transition duration-200 hover:-translate-y-1 hover:border-red-500/40 hover:shadow-[0_18px_55px_-30px_rgba(239,68,68,.6)]"><div className="flex items-center justify-between gap-2"><span className="rounded-full border border-white/10 bg-black/30 px-3 py-1.5 text-xs text-zinc-300">{restaurant.cuisine}</span><span className={`rounded-full px-3 py-1.5 text-xs ${restaurant.is_open ? "bg-emerald-500/10 text-emerald-300" : "bg-zinc-800 text-zinc-400"}`}>{restaurant.is_open ? "Open" : "Closed"}</span></div><h2 className="mt-6 text-xl font-bold leading-tight tracking-tight">{restaurant.name}</h2><p className="mt-2 text-sm text-zinc-400">{restaurant.city} <span className="px-1 text-zinc-600">·</span> Price band {restaurant.price_band}</p><div className="mt-auto flex items-center justify-between pt-6"><span className="inline-flex items-center gap-1 text-sm font-semibold text-amber-200"><StarIcon className="h-4 w-4 fill-current" />{restaurant.rating.toFixed(1)} <span className="font-normal text-zinc-500">rating</span></span><button type="button" disabled={busy} className="rounded-full border border-white/15 px-4 py-2 text-sm font-semibold text-white transition hover:border-red-400 hover:bg-red-500/10 active:scale-95 disabled:cursor-not-allowed disabled:opacity-50" onClick={() => void openRestaurant(restaurant)}>Explore menu <span aria-hidden>→</span></button></div></article>)}</div>}
        </section>
      ))}
      {tab === "Chat" && <section className="mx-auto max-w-3xl space-y-5 py-6">
        {!messages.length && <div className="rounded-[2rem] border border-white/10 bg-gradient-to-br from-red-950/35 via-zinc-950 to-black p-7 sm:p-10">
          <div className="flex items-center gap-4"><div className="grid h-14 w-14 shrink-0 place-items-center rounded-2xl border border-red-400/30 bg-red-950/50"><img src="/brand/twiggy-genie-icon.svg" alt="" className="h-9 w-9" /></div><div><p className="text-xs font-semibold uppercase tracking-[.2em] text-red-300">Your food assistant</p><h1 className="mt-1 text-3xl font-bold">Chat with Genie</h1></div></div>
          <p className="mt-6 max-w-xl leading-7 text-zinc-300">Tell Genie what you feel like eating. It can check the live menu, update your cart, and prepare an order preview for you to approve.</p>
          <div className="mt-6 flex flex-wrap gap-2 text-sm text-zinc-400"><span className="rounded-full border border-white/10 px-3 py-1.5">Your diet preferences</span><span className="rounded-full border border-white/10 px-3 py-1.5">Allergen-aware picks</span><span className="rounded-full border border-white/10 px-3 py-1.5">Cart and order help</span></div>
        </div>}
        {messages.map(message => <article key={message.id} className={`flex gap-3 ${message.me ? "justify-end" : "items-start"}`}>
          {!message.me && <div className="mt-1 grid h-9 w-9 shrink-0 place-items-center rounded-xl border border-red-400/25 bg-red-950/40"><img src="/brand/twiggy-genie-icon.svg" alt="Genie avatar" className="h-6 w-6" /></div>}
          <div className={`max-w-[88%] rounded-2xl px-4 py-3 ${message.me ? "bg-red-600 text-white" : "border border-white/10 bg-zinc-950 text-zinc-100"}`}>
            {!message.me && <p className="mb-1 text-xs font-semibold text-red-300">Genie</p>}
            {message.text && <MarkdownMessage text={message.text} pending={message.pending} />}
            {message.pending && !message.text && <p role="status" className="text-sm text-zinc-400">Genie is thinking…</p>}
            {!!message.trace?.length && <div className="mt-3 space-y-2 border-t border-white/10 pt-3">
              <p className="text-xs font-semibold uppercase tracking-wider text-zinc-500">Live tool calls</p>
              {message.trace.map((tool, index) => <details key={`${tool.name}-${index}`} className="rounded-xl border border-white/10 bg-black/30 px-3 py-2 text-xs">
                <summary className="cursor-pointer list-none font-medium text-zinc-300">{tool.name}<span className={`float-right ${tool.status === "failed" ? "text-amber-300" : tool.status === "running" ? "text-sky-300" : "text-emerald-300"}`}>{tool.status}</span></summary>
                {(tool.summary || tool.error) && <p className="mt-2 text-zinc-500">{tool.error || tool.summary}</p>}
              </details>)}
            </div>}
            {message.confirmation && <div className="mt-3 rounded-xl border border-amber-400/30 bg-amber-400/5 p-4 text-sm text-amber-100"><h2 className="font-semibold text-white">Order approval needed</h2><p className="mt-1">Review the current cart before confirming{message.confirmation.total !== undefined ? ` · total ₹${Number(message.confirmation.total).toFixed(2)}` : ""}.</p><ul className="mt-3 divide-y divide-white/10">{cart.items.map(item => <li key={item.id} className="flex justify-between gap-4 py-2"><span>{item.quantity} × {item.dish.name}</span><span className="shrink-0">₹{formatMoney(Number(item.dish.price) * item.quantity)}</span></li>)}</ul>{message.confirmation.requires_extra_approval && <p className="mt-2 rounded-lg bg-amber-500/10 p-2">This order requires an additional confirmation because it exceeds the approval threshold.</p>}<p className="mt-2 text-xs text-zinc-400">The server will validate the preview and cart before placing the order.</p><button type="button" disabled={busy} className="cta mt-3 w-full" onClick={() => void sendAgentMessage("yes")}>Approve order</button></div>}
          </div>
        </article>)}
      </section>}

      {tab === "Favorites" && <section className="space-y-3 py-4">{favorites.length ? favorites.map(item => card(item.dish)) : <p className="card">No saved dishes returned by the API.</p>}</section>}

      {tab === "Cart" && <section className="card mt-4 space-y-3">
        {!cart.items.length && <p>Your API cart is empty.</p>}
        {cart.items.map(item => <div key={item.id} className="flex items-center gap-3"><span className="flex-1">{item.dish.name} · ₹{formatMoney(Number(item.dish.price) * item.quantity)}</span><button disabled={busy} aria-label={`Remove one ${item.dish.name}`} className={chip(false)} onClick={() => void changeQuantity(item, item.quantity - 1)}>−</button><b>{item.quantity}</b><button disabled={busy} aria-label={`Add one ${item.dish.name}`} className={chip(false)} onClick={() => void changeQuantity(item, item.quantity + 1)}>+</button></div>)}
        {cart.items.length > 0 && <><p className="text-right font-bold">Total ₹{formatMoney(cart.total)}</p><button disabled={busy} className="cta w-full" onClick={() => void showPreview()}>Preview order</button></>}
        {preview && <div className="space-y-3 rounded-2xl border border-red-500/40 bg-red-950/15 p-4" aria-labelledby="order-preview-title"><div><h2 id="order-preview-title" className="text-lg font-bold">Review and approve order</h2><p className="text-sm text-zinc-300">You are approving these cart items for placement.</p></div><ul className="divide-y divide-white/10">{cart.items.map(item => <li key={item.id} className="flex justify-between gap-4 py-2 text-sm"><span>{item.quantity} × {item.dish.name}</span><span className="shrink-0">₹{formatMoney(Number(item.dish.price) * item.quantity)}</span></li>)}</ul><p className="flex justify-between border-t border-white/10 pt-3 font-bold"><span>Order total</span><span>₹{formatMoney(preview.total)}</span></p>{preview.expires_at && <p className="text-xs text-zinc-400">This preview expires at {new Date(preview.expires_at).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" })}.</p>}{preview.requires_extra_approval && <p role="note" className="rounded-lg border border-amber-400/30 bg-amber-400/10 p-3 text-sm text-amber-100">A second confirmation is required for this order.</p>}<button type="button" disabled={busy || !cart.items.length} className="cta w-full" onClick={() => void placePreview()}>{preview.requires_extra_approval ? "Confirm order again" : "Approve and place order"}</button></div>}
      </section>}

      {tab === "Orders" && <section className="mt-4 space-y-3">{orders.length ? orders.map(order => <article key={order.id} className="card space-y-2"><div className="flex justify-between"><b>{order.status}</b><span>₹{formatMoney(order.total)}</span></div><p className="text-sm text-zinc-400">Order {order.id} · ETA {order.eta_minutes} min</p>{order.items.map(item => <p key={`${order.id}-${item.dish_id}`} className="text-sm">{item.quantity} × {item.dish_name}</p>)}</article>) : <p className="card mt-4">No orders returned by the API.</p>}</section>}

      {tab === "Profile" && <section className="mt-4 space-y-4"><ProfileSettings profile={profile} busy={busy} onSave={updateProfile} onLogout={doLogout} /><AddressBook addresses={addresses} city={profile.city} busy={busy} onSaved={async () => setAddresses(await api.addresses())} onRemove={removeAddress} onDefault={setDefaultAddress} /></section>}
      </main>
      <Guide profile={profile} onProfile={updateProfile} onAsk={ask} />
    </div>
  );
}

function renderInlineMarkdown(text: string, keyPrefix: string): ReactNode[] {
  const normalized = text.replace(/\\([*_.`])/g, "$1");
  const tokenPattern = /(\*\*([^*]+)\*\*|__([^_]+)__|\*([^*\n]+)\*|_([^_\n]+)_|`([^`\n]+)`)/g;
  const nodes: ReactNode[] = [];
  let cursor = 0;
  let match: RegExpExecArray | null;
  let index = 0;
  while ((match = tokenPattern.exec(normalized)) !== null) {
    if (match.index > cursor) nodes.push(normalized.slice(cursor, match.index));
    if (match[2] || match[3]) nodes.push(<strong key={`${keyPrefix}-${index++}`}>{match[2] ?? match[3]}</strong>);
    else if (match[4] || match[5]) nodes.push(<em key={`${keyPrefix}-${index++}`}>{match[4] ?? match[5]}</em>);
    else nodes.push(<code key={`${keyPrefix}-${index++}`} className="rounded bg-white/10 px-1">{match[6]}</code>);
    cursor = match.index + match[0].length;
  }
  if (cursor < normalized.length) nodes.push(normalized.slice(cursor));
  return nodes;
}

function MarkdownMessage({ text, pending }: { text: string; pending?: boolean }) {
  const lines = text.replace(/\\(?=\r?\n)/g, "").replace(/\\\./g, ".").replace(/\r/g, "").split("\n");
  const blocks: ReactNode[] = [];
  let lineIndex = 0;
  let blockIndex = 0;
  while (lineIndex < lines.length) {
    if (!lines[lineIndex].trim()) {
      lineIndex++;
      continue;
    }
    const ordered = /^\s*\d+[.)]\s+/.test(lines[lineIndex]);
    const unordered = /^\s*[-*+]\s+/.test(lines[lineIndex]);
    if (ordered || unordered) {
      const items: string[] = [];
      while (lineIndex < lines.length) {
        const match = ordered
          ? lines[lineIndex].match(/^\s*\d+[.)]\s+(.*)$/)
          : lines[lineIndex].match(/^\s*[-*+]\s+(.*)$/);
        if (!match) break;
        items.push(match[1]);
        lineIndex++;
      }
      const List = ordered ? "ol" : "ul";
      blocks.push(<List key={`md-${blockIndex++}`} className={`my-2 space-y-1 pl-6 ${ordered ? "list-decimal" : "list-disc"}`}>
        {items.map((item, itemIndex) => <li key={itemIndex}>{renderInlineMarkdown(item, `list-${blockIndex}-${itemIndex}`)}</li>)}
      </List>);
      continue;
    }
    const paragraph: string[] = [];
    while (lineIndex < lines.length && lines[lineIndex].trim() &&
      !/^\s*\d+[.)]\s+/.test(lines[lineIndex]) && !/^\s*[-*+]\s+/.test(lines[lineIndex])) {
      paragraph.push(lines[lineIndex].trim());
      lineIndex++;
    }
    blocks.push(<p key={`md-${blockIndex++}`} className="my-1 leading-6">{paragraph.map((line, lineNumber) => <span key={lineNumber}>{lineNumber > 0 && <br />}{renderInlineMarkdown(line, `paragraph-${blockIndex}-${lineNumber}`)}</span>)}</p>);
  }
  return <div aria-live={pending ? "off" : "polite"} className="leading-6">{blocks}</div>;
}

function ProfileSettings({ profile, busy, onSave, onLogout }: { profile: Profile; busy: boolean; onSave: (values: Partial<Profile>) => Promise<void>; onLogout: () => Promise<void> }) {
  const [budget, setBudget] = useState(Number(profile.default_budget));
  useEffect(() => setBudget(Number(profile.default_budget)), [profile.default_budget]);
  const allergens = ["peanut", "dairy", "gluten", "egg"];
  return <section className="card space-y-5" aria-labelledby="profile-settings-title">
    <h1 id="profile-settings-title" className="text-2xl font-bold">Profile and food preferences</h1>
    <label className="block text-sm font-medium">City<select className="field mt-2" value={profile.city} disabled={busy} onChange={event => void onSave({ city: event.target.value })}>{cities.map(city => <option key={city} value={city}>{city}</option>)}</select></label>
    <label className="block text-sm font-medium">Diet<select className="field mt-2" value={profile.diet} disabled={busy} onChange={event => void onSave({ diet: event.target.value as Profile["diet"] })}>{["veg", "jain", "eggetarian", "nonveg"].map(diet => <option key={diet} value={diet}>{diet}</option>)}</select></label>
    <fieldset className="space-y-2"><legend className="text-sm font-medium">Allergens to exclude</legend><div className="grid grid-cols-2 gap-2 sm:grid-cols-4">{allergens.map(allergen => <label key={allergen} className="flex min-h-11 items-center gap-2 rounded-xl border border-white/10 px-3 text-sm"><input type="checkbox" className="h-4 w-4 accent-red-600" checked={profile.allergens.includes(allergen)} disabled={busy} onChange={() => void onSave({ allergens: profile.allergens.includes(allergen) ? profile.allergens.filter(item => item !== allergen) : [...profile.allergens, allergen] })} />{allergen}</label>)}</div></fieldset>
    <div className="space-y-2"><label htmlFor="profile-budget" className="block text-sm font-medium">Default budget: ₹{budget}</label><input id="profile-budget" type="range" min="100" max="3000" step="50" value={budget} disabled={busy} onChange={event => setBudget(Number(event.target.value))} className="w-full accent-red-600" /><div className="flex justify-between text-xs text-zinc-400"><span>₹100</span><span>₹3,000</span></div><button type="button" className="cta mt-2 w-full sm:w-auto" disabled={busy || budget === Number(profile.default_budget)} onClick={() => void onSave({ default_budget: budget })}>Save budget</button></div>
    <button type="button" className={chip(false)} disabled={busy} onClick={() => void onLogout()}>Log out</button>
  </section>;
}

function AddressBook({ addresses, city, busy, onSaved, onRemove, onDefault }: { addresses: Address[]; city: string; busy: boolean; onSaved: () => Promise<void>; onRemove: (id: string) => Promise<void>; onDefault: (id: string) => Promise<void> }) {
  const [error, setError] = useState("");
  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault(); setError("");
    const form = event.currentTarget;
    const values = new FormData(form);
    try {
      await api.addAddress({ label: String(values.get("label")), address_line: String(values.get("address_line")), city: String(values.get("city")), state: String(values.get("state")), postal_code: String(values.get("postal_code")), is_default: addresses.length === 0 });
      form.reset(); await onSaved();
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Could not save address."); }
  };
  return <section className="card space-y-4"><h2 className="text-xl font-bold">Saved addresses</h2>{addresses.map(address => <article key={address.id} className="rounded-xl border border-white/10 p-3"><div className="flex justify-between gap-3"><div><b>{address.label}{address.is_default ? " · Default" : ""}</b><p className="text-sm text-zinc-400">{address.address_line}, {address.city}, {address.state} {address.postal_code}</p></div><div className="flex flex-col gap-2">{!address.is_default && <button type="button" disabled={busy} className={chip(false)} onClick={() => void onDefault(address.id)}>Make default</button>}<button type="button" disabled={busy} className={chip(false)} onClick={() => void onRemove(address.id)}>Delete</button></div></div></article>)}<form className="grid gap-3 sm:grid-cols-2" onSubmit={event => void submit(event)}><label className="block text-sm">Label<input required name="label" className="field mt-1" placeholder="Home"/></label><label className="block text-sm">Street address<input required name="address_line" className="field mt-1"/></label><label className="block text-sm">City<input required name="city" defaultValue={city} className="field mt-1"/></label><label className="block text-sm">State<input required name="state" className="field mt-1"/></label><label className="block text-sm">Postal code<input required name="postal_code" className="field mt-1"/></label><button disabled={busy} className="cta self-end">Add address</button></form>{error && <p role="alert" className="text-sm text-amber-300">{error}</p>}</section>;
}

function ProfileSetup({ email, busy, error, onSave }: { email: string; busy: boolean; error: string; onSave: (values: Pick<Profile, "full_name" | "city" | "diet">) => Promise<void> }) {
  const [name, setName] = useState(email.split("@")[0]);
  const [city, setCity] = useState(cities[0]);
  const [diet, setDiet] = useState<Profile["diet"]>("veg");
  const submit = (event: FormEvent) => { event.preventDefault(); void onSave({ full_name: name, city, diet }); };
  return <main className="min-h-screen grid place-items-center p-5"><form className="card w-full max-w-md space-y-4" onSubmit={submit}><h1 className="text-2xl font-bold">Set up your profile</h1><p className="text-sm text-zinc-400">These details are saved to your API profile.</p><label className="block text-sm">Full name<input required minLength={2} className="field mt-1" value={name} onChange={event => setName(event.target.value)} autoComplete="name" /></label><label className="block text-sm">City<select className="field mt-1" value={city} onChange={event => setCity(event.target.value)}>{cities.map(item => <option key={item}>{item}</option>)}</select></label><label className="block text-sm">Diet<select className="field mt-1" value={diet} onChange={event => setDiet(event.target.value as Profile["diet"])}>{["veg", "jain", "eggetarian", "nonveg"].map(item => <option key={item}>{item}</option>)}</select></label><button disabled={busy} className="cta w-full">{busy ? "Saving…" : "Save profile"}</button>{error && <p role="alert" className="text-sm text-amber-300">{error}</p>}</form></main>;
}
