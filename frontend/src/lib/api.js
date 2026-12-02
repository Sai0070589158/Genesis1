import { supabase } from "./supabase.js";

/**
 * Send a request to the GENESIS API with the current Supabase access token.
 * Supabase refreshes the session when needed before the token is returned.
 */
export async function authenticatedFetch(input, init = {}) {
  if (!supabase) {
    throw new Error("Supabase is not configured. Please check your frontend environment variables.");
  }

  const { data, error } = await supabase.auth.getSession();
  if (error) {
    throw new Error("Could not verify your sign-in. Please sign in again.");
  }

  const accessToken = data?.session?.access_token;
  if (!accessToken) {
    throw new Error("Your session has expired. Please sign in again.");
  }

  const headers = new Headers(init.headers || {});
  headers.set("Authorization", `Bearer ${accessToken}`);

  return fetch(input, { ...init, headers });
}
