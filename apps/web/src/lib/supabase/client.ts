import { createBrowserClient } from "@supabase/ssr";

export function createClient() {
  const rawUrl = process.env.NEXT_PUBLIC_SUPABASE_URL?.trim();
  const key = process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY || process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;

  if (!rawUrl || !key) return null;

  // Client components are prerendered on the server during production builds.
  // Validate public configuration so a missing or malformed environment
  // variable cannot crash static generation of the home page.
  let url: URL;
  try {
    url = new URL(rawUrl);
  } catch {
    return null;
  }

  if ((url.protocol !== "https:" && url.protocol !== "http:") || !url.hostname) return null;

  try {
    return createBrowserClient(url.toString(), key);
  } catch {
    // Keep the app renderable when Supabase configuration is invalid.
    return null;
  }
}
