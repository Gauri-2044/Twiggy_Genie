import { supabase } from "../lib/supabase";

function client() {
  if (!supabase) throw new Error("Supabase is not configured. Add VITE_SUPABASE_URL and VITE_SUPABASE_KEY to twiggy-ui/.env.local.");
  return supabase;
}

export async function signup(
  email: string,
  password: string,
  name: string
) {
  const { data, error } = await client().auth.signUp({
    email,
    password,
    options: { data: { full_name: name } },
  });

  if (error) throw error;
  return data;
}

export async function login(
  email: string,
  password: string
) {
  const { data, error } =
    await client().auth.signInWithPassword({
      email,
      password
    });

  if (error) throw error;

  return data;
}

export async function logout() {
  const { error } = await client().auth.signOut();

  if (error) throw error;
}
