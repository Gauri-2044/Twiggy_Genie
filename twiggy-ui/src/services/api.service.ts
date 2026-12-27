import { supabase } from "../lib/supabase";

const apiUrl = import.meta.env.VITE_API_URL?.replace(/\/$/, "");

export type Diet = "veg" | "jain" | "eggetarian" | "nonveg";
export type Profile = {
  id: string;
  full_name: string;
  city: string;
  diet: Diet;
  allergens: string[];
  default_budget: number;
};
export type Dish = {
  id: string;
  restaurant_id: string;
  name: string;
  veg_type: string;
  jain_friendly: boolean;
  spice_level: number;
  allergens: string[] | null;
  price: number;
  prep_minutes: number;
  rating: number;
  is_available: boolean;
};
export type Restaurant = { id: string; name: string; city: string; cuisine: string; rating: number; is_open: boolean; price_band: number };
export type CartItem = { id: string; quantity: number; dish: Dish };
export type Cart = { id: string; restaurant_id: string | null; items: CartItem[]; total: number };
export type Favorite = { id: string; dish: Dish; created_at: string };
export type Address = { id: string; label: string; address_line: string; city: string; state: string; postal_code: string; is_default: boolean };
export type Order = {
  id: string;
  status: string;
  total: number;
  eta_minutes: number;
  created_at: string;
  items: { dish_id: string; dish_name: string; unit_price: number; quantity: number }[];
};
export type OrderPreview = {
  confirmation_id: string;
  expires_at: string;
  total: number;
  requires_extra_approval: boolean;
};

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  if (!apiUrl) throw new Error("VITE_API_URL is not configured. Add it to twiggy-ui/.env.local.");
  if (!supabase) throw new Error("Supabase is not configured. Add VITE_SUPABASE_URL and VITE_SUPABASE_KEY to twiggy-ui/.env.local.");
  const { data: { session } } = await supabase.auth.getSession();
  const headers = new Headers(init.headers);
  headers.set("Accept", "application/json");
  if (init.body) headers.set("Content-Type", "application/json");
  if (session?.access_token) headers.set("Authorization", `Bearer ${session.access_token}`);
  const response = await fetch(`${apiUrl}${path}`, { ...init, headers });
  if (!response.ok) {
    const body = await response.json().catch(() => null) as { detail?: string } | null;
    throw new Error(body?.detail || `Request failed (${response.status})`);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

const query = (values: Record<string, string | number | string[] | undefined>) => {
  const params = new URLSearchParams();
  Object.entries(values).forEach(([key, value]) => {
    if (Array.isArray(value)) value.forEach(item => params.append(key, item));
    else if (value !== undefined && value !== "") params.set(key, String(value));
  });
  const result = params.toString();
  return result ? `?${result}` : "";
};

export const api = {
  profile: () => request<Profile>("/api/profile"),
  updateProfile: (values: Partial<Pick<Profile, "full_name" | "city" | "diet" | "allergens" | "default_budget">>) =>
    request<Profile>("/api/profile", { method: "PATCH", body: JSON.stringify(values) }),
  addresses: () => request<Address[]>("/api/profile/addresses"),
  addAddress: (value: Omit<Address, "id">) => request<Address>("/api/profile/addresses", { method: "POST", body: JSON.stringify(value) }),
  updateAddress: (id: string, value: Partial<Omit<Address, "id">>) => request<Address>(`/api/profile/addresses/${id}`, { method: "PATCH", body: JSON.stringify(value) }),
  removeAddress: (id: string) => request<void>(`/api/profile/addresses/${id}`, { method: "DELETE" }),
  dishes: (filters: { search?: string; diet?: Diet; exclude_allergens?: string[]; max_price?: number; spice_level?: number }) =>
    request<Dish[]>(`/api/dishes${query(filters)}`),
  restaurants: (city: string) => request<Restaurant[]>(`/api/restaurants${query({ city })}`),
  restaurantMenu: (id: string, filters: { diet: Diet; exclude_allergens: string[] }) =>
    request<Dish[]>(`/api/restaurants/${id}/menu${query(filters)}`),
  cart: () => request<Cart>("/api/cart"),
  addCartItem: (dish_id: string, quantity = 1) =>
    request<CartItem>("/api/cart/items", { method: "POST", body: JSON.stringify({ dish_id, quantity }) }),
  updateCartItem: (id: string, quantity: number) =>
    request<CartItem>(`/api/cart/items/${id}`, { method: "PATCH", body: JSON.stringify({ quantity }) }),
  removeCartItem: (id: string) => request<void>(`/api/cart/items/${id}`, { method: "DELETE" }),
  favorites: () => request<Favorite[]>("/api/favorites"),
  addFavorite: (dish_id: string) => request<Favorite>(`/api/favorites/${dish_id}`, { method: "POST" }),
  removeFavorite: (dish_id: string) => request<void>(`/api/favorites/${dish_id}`, { method: "DELETE" }),
  previewOrder: () => request<OrderPreview>("/api/orders/preview", { method: "POST" }),
  placeOrder: (confirmation_id: string) =>
    request<Order>("/api/orders", { method: "POST", body: JSON.stringify({ confirmation_id }) }),
  orders: () => request<Order[]>("/api/orders?limit=50"),
  logout: () => {
    if (!supabase) throw new Error("Supabase is not configured.");
    return supabase.auth.signOut();
  },
};
