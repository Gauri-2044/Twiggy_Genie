import { FormEvent, useCallback, useEffect, useState } from "react";
import { supabase } from "./lib/supabase";
import { Address, api, Cart, Dish, Favorite, Order, OrderPreview, Profile, Restaurant } from "./services/api.service";
import { AskBar, chip, Guide, Login } from "./ui";

type Message = { me?: boolean; text: string; picks?: Dish[] };
const tabs = ["Home", "Chat", "Favorites", "Cart", "Orders", "Profile"] as const;
const cities = ["Bengaluru", "Chennai", "Delhi", "Hyderabad", "Mumbai", "Pune"];
const emptyCart: Cart = { id: "", restaurant_id: null, items: [], total: 0 };

export default function App() {
  const [signedIn, setSignedIn] = useState(false);
  const [email, setEmail] = useState("");
  const [profile, setProfile] = useState<Profile | null>(null);
  const [tab, setTab] = useState<(typeof tabs)[number]>("Home");
  const [dishes, setDishes] = useState<Dish[]>([]);
  const [restaurants, setRestaurants] = useState<Restaurant[]>([]);
  const [restaurantId, setRestaurantId] = useState("");
  const [cart, setCart] = useState<Cart>(emptyCart);
  const [orders, setOrders] = useState<Order[]>([]);
  const [favorites, setFavorites] = useState<Favorite[]>([]);
  const [addresses, setAddresses] = useState<Address[]>([]);
  const [messages, setMessages] = useState<Message[]>([]);
  const [preview, setPreview] = useState<OrderPreview | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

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
      const menus = await Promise.all(cityRestaurants.map(restaurant => api.restaurantMenu(restaurant.id, { diet: loadedProfile.diet, exclude_allergens: loadedProfile.allergens })));
      setRestaurants(cityRestaurants); setRestaurantId(cityRestaurants[0]?.id ?? ""); setDishes(menus.flat());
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
      if (!session) { setSignedIn(false); setProfile(null); setCart(emptyCart); setOrders([]); setFavorites([]); }
    });
    return () => { active = false; subscription.unsubscribe(); };
  }, [loadApp]);

  const updateProfile = async (values: Partial<Profile>) => {
    if (!profile) return;
    setError("");
    try {
      const updated = await api.updateProfile(values);
      setProfile(updated);
      const cityRestaurants = await api.restaurants(updated.city);
      const menus = await Promise.all(cityRestaurants.map(restaurant => api.restaurantMenu(restaurant.id, { diet: updated.diet, exclude_allergens: updated.allergens })));
      setRestaurants(cityRestaurants); setRestaurantId(cityRestaurants[0]?.id ?? ""); setDishes(menus.flat());
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Profile update failed."); }
  };

  const append = (message: Message) => setMessages(current => [...current, message]);
  const searchMenu = async (raw: string) => {
    if (!profile) return;
    setBusy(true); setError("");
    try {
      const text = raw.trim();
      const budget = Number(text.match(/(?:under|below|less than|₹|rs\.?\s*)\s*₹?\s*(\d+)/i)?.[1]);
      const cleanedSearch = text.replace(/(?:under|below|less than|₹|rs\.?\s*)\s*₹?\s*\d+/ig, "").replace(/\b(spicy|teekha|tikha)\b/ig, "").trim();
      const result = await api.dishes({
        search: cleanedSearch || undefined,
        diet: profile.diet,
        exclude_allergens: profile.allergens,
        max_price: budget || profile.default_budget,
        spice_level: /\b(spicy|teekha|tikha)\b/i.test(text) ? 4 : undefined,
      });
      setDishes(result);
      append({ text: result.length ? `${result.length} matching dishes from the current menu.` : "No menu items matched those filters.", picks: result });
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Menu search failed.");
      append({ text: "I couldn't load menu results from the API. Please try again." });
    } finally { setBusy(false); }
  };

  const ask = (text: string) => {
    setTab("Chat"); append({ me: true, text });
    const lower = text.trim().toLowerCase();
    if (/^(yes|haan|ha|confirm|kar do)[.! ]*$/.test(lower) && preview) { void placePreview(); return; }
    if (/^(no|nahi|cancel)[.! ]*$/.test(lower)) { setPreview(null); append({ text: "Order preview cleared." }); return; }
    if (/checkout|order kar|place order/.test(lower)) { void showPreview(); return; }
    void searchMenu(text);
  };

  const addDish = async (dish: Dish) => {
    setBusy(true); setError("");
    try { await api.addCartItem(dish.id); await refreshCart(); setPreview(null); }
    catch (cause) { setError(cause instanceof Error ? cause.message : "Could not add item."); }
    finally { setBusy(false); }
  };

  const toggleFavorite = async (dish: Dish) => {
    const saved = favorites.some(item => item.dish.id === dish.id);
    setBusy(true); setError("");
    try {
      if (saved) await api.removeFavorite(dish.id);
      else await api.addFavorite(dish.id);
      setFavorites(await api.favorites());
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
    setSignedIn(false); setProfile(null); setCart(emptyCart); setOrders([]); setFavorites([]);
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
      const menus = await Promise.all(cityRestaurants.map(restaurant => api.restaurantMenu(restaurant.id, { diet: created.diet, exclude_allergens: created.allergens })));
      setRestaurants(cityRestaurants); setRestaurantId(cityRestaurants[0]?.id ?? ""); setDishes(menus.flat());
      setCart(currentCart); setOrders(currentOrders);
      const [savedFavorites, savedAddresses] = await Promise.all([api.favorites(), api.addresses()]);
      setFavorites(savedFavorites); setAddresses(savedAddresses);
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Profile setup failed."); }
    finally { setBusy(false); }
  }} />;

  const card = (dish: Dish) => (
    <div key={dish.id} className="card flex items-center gap-4 !p-4">
      <div className="min-w-0 flex-1"><b>{dish.name}</b><p className="text-sm text-zinc-400">₹{dish.price.toFixed(2)} · {dish.prep_minutes} min · {dish.veg_type}</p><p className="text-xs text-zinc-500">Restaurant {dish.restaurant_id} · Rating {dish.rating.toFixed(1)}</p></div>
      <div className="flex flex-col gap-2"><button disabled={busy} aria-pressed={favorites.some(item => item.dish.id === dish.id)} className={chip(favorites.some(item => item.dish.id === dish.id))} onClick={() => void toggleFavorite(dish)}>{favorites.some(item => item.dish.id === dish.id) ? "Saved" : "Save"}</button><button disabled={busy || !dish.is_available} className={chip(false)} onClick={() => void addDish(dish)}>{dish.is_available ? "Add" : "Unavailable"}</button></div>
    </div>
  );

  return (
    <div className="mx-auto max-w-4xl px-4 pb-48">
      <header className="sticky top-0 z-10 space-y-3 bg-black/90 py-4 backdrop-blur">
        <div className="flex items-center justify-between gap-3">
          <img src="/brand/twiggy-genie-logo.svg" alt="Twiggy Genie" className="h-auto w-36 sm:w-44" />
          <span className="text-right text-sm text-zinc-400">Hi, {profile.full_name || email}</span>
        </div>
        <AskBar onAsk={ask} onVoice={voice} />
        <nav className="flex gap-1 overflow-x-auto">
          {tabs.map(item => <button key={item} aria-current={tab === item} onClick={() => setTab(item)} className={`shrink-0 border-b-2 px-4 py-2 ${tab === item ? "border-red-500 font-bold" : "border-transparent text-zinc-400"}`}>{item}{item === "Cart" && cart.total > 0 ? ` (₹${cart.total.toFixed(2)})` : ""}</button>)}
        </nav>
      </header>

      {error && <div role="alert" className="my-3 rounded-xl border border-amber-500/40 bg-amber-950/40 p-3 text-sm text-amber-200">{error}</div>}
      {busy && <p className="py-2 text-sm text-zinc-500" aria-live="polite">Working with the API…</p>}

      {tab === "Home" && <section className="space-y-4 py-4"><h1 className="text-3xl font-bold">Restaurants in {profile.city}</h1>{restaurants.length > 0 && <label className="block text-sm">Restaurant<select className="field mt-1" value={restaurantId} onChange={event => setRestaurantId(event.target.value)}>{restaurants.map(restaurant => <option key={restaurant.id} value={restaurant.id}>{restaurant.name} · {restaurant.cuisine} · ★ {restaurant.rating.toFixed(1)}{restaurant.is_open ? "" : " · Closed"}</option>)}</select></label>}{restaurants.length === 0 ? <p className="text-zinc-400">The API returned no restaurants for this city.</p> : <div className="grid gap-3 sm:grid-cols-2">{dishes.filter(dish => dish.restaurant_id === restaurantId).map(card)}</div>}</section>}

      {tab === "Chat" && <section className="space-y-3 py-4" aria-live="polite">
        {!messages.length && <p className="text-zinc-400">Search the live menu by name or set a price limit. Genie agent chat is not available yet.</p>}
        {messages.map((message, index) => <div key={index} className={message.me ? "text-right" : "space-y-2"}><p className={`inline-block rounded-2xl px-4 py-2 ${message.me ? "bg-red-600" : "bg-white/10"}`}>{message.text}</p>{message.picks?.map(card)}</div>)}
      </section>}

      {tab === "Favorites" && <section className="space-y-3 py-4">{favorites.length ? favorites.map(item => card(item.dish)) : <p className="card">No saved dishes returned by the API.</p>}</section>}

      {tab === "Cart" && <section className="card mt-4 space-y-3">
        {!cart.items.length && <p>Your API cart is empty.</p>}
        {cart.items.map(item => <div key={item.id} className="flex items-center gap-3"><span className="flex-1">{item.dish.name} · ₹{(item.dish.price * item.quantity).toFixed(2)}</span><button disabled={busy} aria-label={`Remove one ${item.dish.name}`} className={chip(false)} onClick={() => void changeQuantity(item, item.quantity - 1)}>−</button><b>{item.quantity}</b><button disabled={busy} aria-label={`Add one ${item.dish.name}`} className={chip(false)} onClick={() => void changeQuantity(item, item.quantity + 1)}>+</button></div>)}
        {cart.items.length > 0 && <><p className="text-right font-bold">Total ₹{cart.total.toFixed(2)}</p><button disabled={busy} className="cta w-full" onClick={() => void showPreview()}>Preview order</button></>}
        {preview && <div className="space-y-2 rounded-xl border border-red-500/40 p-3"><p>API preview total: ₹{preview.total.toFixed(2)}</p>{preview.requires_extra_approval && <p className="text-sm text-amber-300">The API requires a second confirmation for this order.</p>}<button disabled={busy} className="cta w-full" onClick={() => void placePreview()}>{preview.requires_extra_approval ? "Confirm / confirm again" : "Confirm order"}</button></div>}
      </section>}

      {tab === "Orders" && <section className="mt-4 space-y-3">{orders.length ? orders.map(order => <article key={order.id} className="card space-y-2"><div className="flex justify-between"><b>{order.status}</b><span>₹{order.total.toFixed(2)}</span></div><p className="text-sm text-zinc-400">Order {order.id} · ETA {order.eta_minutes} min</p>{order.items.map(item => <p key={`${order.id}-${item.dish_id}`} className="text-sm">{item.quantity} × {item.dish_name}</p>)}</article>) : <p className="card mt-4">No orders returned by the API.</p>}</section>}

      {tab === "Profile" && <section className="mt-4 space-y-4"><div className="card space-y-4"><p className="text-zinc-400">Diet: {profile.diet}. Allergies: {profile.allergens.join(", ") || "none"}. City: {profile.city}.</p><label className="block">Budget ₹{Number(profile.default_budget).toFixed(0)}<input type="range" min="100" max="3000" step="50" value={profile.default_budget} onChange={event => void updateProfile({ default_budget: Number(event.target.value) })} className="w-full accent-red-600" /></label><button className={chip(false)} onClick={() => void doLogout()}>Log out</button></div><AddressBook addresses={addresses} city={profile.city} busy={busy} onSaved={async () => setAddresses(await api.addresses())} onRemove={removeAddress} onDefault={setDefaultAddress} /></section>}

      <Guide profile={profile} onProfile={updateProfile} onAsk={ask} />
    </div>
  );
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
  return <section className="card space-y-4"><h2 className="text-xl font-bold">Saved addresses</h2>{addresses.map(address => <article key={address.id} className="rounded-xl border border-white/10 p-3"><div className="flex justify-between gap-3"><div><b>{address.label}{address.is_default ? " · Default" : ""}</b><p className="text-sm text-zinc-400">{address.address_line}, {address.city}, {address.state} {address.postal_code}</p></div><div className="flex flex-col gap-2">{!address.is_default && <button disabled={busy} className={chip(false)} onClick={() => void onDefault(address.id)}>Make default</button>}<button disabled={busy} className={chip(false)} onClick={() => void onRemove(address.id)}>Delete</button></div></div></article>)}<form className="grid gap-3 sm:grid-cols-2" onSubmit={event => void submit(event)}><input required name="label" className="field" placeholder="Label (Home)"/><input required name="address_line" className="field" placeholder="Street address"/><input required name="city" defaultValue={city} className="field" placeholder="City"/><input required name="state" className="field" placeholder="State"/><input required name="postal_code" className="field" placeholder="Postal code"/><button disabled={busy} className="cta">Add address</button></form>{error && <p role="alert" className="text-sm text-amber-300">{error}</p>}</section>;
}

function ProfileSetup({ email, busy, error, onSave }: { email: string; busy: boolean; error: string; onSave: (values: Pick<Profile, "full_name" | "city" | "diet">) => Promise<void> }) {
  const [name, setName] = useState(email.split("@")[0]);
  const [city, setCity] = useState(cities[0]);
  const [diet, setDiet] = useState<Profile["diet"]>("veg");
  const submit = (event: FormEvent) => { event.preventDefault(); void onSave({ full_name: name, city, diet }); };
  return <main className="min-h-screen grid place-items-center p-5"><form className="card w-full max-w-md space-y-4" onSubmit={submit}><h1 className="text-2xl font-bold">Set up your profile</h1><p className="text-sm text-zinc-400">These details are saved to your API profile.</p><input required minLength={2} className="field" value={name} onChange={event => setName(event.target.value)} aria-label="Full name" placeholder="Full name" /><label className="block text-sm">City<select className="field mt-1" value={city} onChange={event => setCity(event.target.value)}>{cities.map(item => <option key={item}>{item}</option>)}</select></label><label className="block text-sm">Diet<select className="field mt-1" value={diet} onChange={event => setDiet(event.target.value as Profile["diet"])}>{["veg", "jain", "eggetarian", "nonveg"].map(item => <option key={item}>{item}</option>)}</select></label><button disabled={busy} className="cta w-full">Save profile</button>{error && <p role="alert" className="text-sm text-amber-300">{error}</p>}</form></main>;
}
