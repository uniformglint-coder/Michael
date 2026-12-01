import { createBrowserClient } from "@supabase/ssr";

export type SupabaseConfigIssue =
  | "missing_url"
  | "missing_key"
  | "invalid_url"
  | "client_init_failed"
  | null;

export function getSupabaseConfigIssue(): SupabaseConfigIssue {
  const rawUrl = process.env.NEXT_PUBLIC_SUPABASE_URL?.trim();
  const key = (
    process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY ||
    process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY ||
    ""
  ).trim();

  if (!rawUrl) return "missing_url";
  if (!key) return "missing_key";

  try {
    const url = new URL(rawUrl);
    if ((url.protocol !== "https:" && url.protocol !== "http:") || !url.hostname) {
      return "invalid_url";
    }
  } catch {
    return "invalid_url";
  }

  return null;
}

export function createClient() {
  const issue = getSupabaseConfigIssue();
  if (issue) return null;

  const rawUrl = process.env.NEXT_PUBLIC_SUPABASE_URL!.trim();
  const key = (
    process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY ||
    process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!
  ).trim();

  try {
    return createBrowserClient(new URL(rawUrl).toString(), key);
  } catch {
    // Keep the app renderable and let the UI report a safe diagnostic.
    return null;
  }
}
