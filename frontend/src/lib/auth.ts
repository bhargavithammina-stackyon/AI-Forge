/**
 * Custom JWT authentication using backend API.
 * No longer using Supabase Auth.
 */

interface AuthResponse {
  access_token: string;
  token_type: string;
  user: {
    id: string;
    full_name: string;
    email: string;
  };
}

const API_BASE_KEY = "stackyon_api_base";
const API_BASE = import.meta.env.VITE_API_BASE || "http://127.0.0.1:8001";
const TOKEN_KEY = "stackyon_auth_token";
const USER_KEY = "stackyon_auth_user";

function getApiCandidates(): string[] {
  const stored = localStorage.getItem(API_BASE_KEY);
  const candidates = [
    API_BASE,
    stored,
    "http://127.0.0.1:8001",
    "http://localhost:8001",
    "http://127.0.0.1:8000",
    "http://localhost:8000",
  ].filter(Boolean) as string[];

  return [...new Set(candidates)];
}

async function fetchAuthWithFallback(path: string, init: RequestInit): Promise<Response> {
  let lastError: unknown;

  for (const base of getApiCandidates()) {
    try {
      const response = await fetch(`${base}${path}`, init);
      localStorage.setItem(API_BASE_KEY, base);
      return response;
    } catch (err) {
      lastError = err;
    }
  }

  throw lastError instanceof Error
    ? lastError
    : new Error("Unable to reach backend API");
}

/**
 * Sign up a new user with email and password.
 */
export async function signUpWithPassword(
  fullName: string,
  email: string,
  password: string,
  confirmPassword: string
): Promise<Error | null> {
  try {
    const response = await fetchAuthWithFallback(`/api/auth/signup`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        full_name: fullName,
        email,
        password,
        confirm_password: confirmPassword,
      }),
    });

    if (!response.ok) {
      const errorData = await response.json();
      return new Error(errorData.detail || "Signup failed");
    }

    const data: AuthResponse = await response.json();

    // Store token and user info
    localStorage.setItem(TOKEN_KEY, data.access_token);
    localStorage.setItem(USER_KEY, JSON.stringify(data.user));

    return null;
  } catch (err) {
    if (err instanceof Error && err.message.toLowerCase().includes("fetch")) {
      return new Error("Backend API is unreachable. Start backend server and retry.");
    }
    return err instanceof Error ? err : new Error("Signup failed");
  }
}

/**
 * Sign in with email and password.
 */
export async function signInWithPassword(email: string, password: string): Promise<Error | null> {
  try {
    const response = await fetchAuthWithFallback(`/api/auth/login`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        email,
        password,
      }),
    });

    if (!response.ok) {
      const errorData = await response.json();
      return new Error(errorData.detail || "Login failed");
    }

    const data: AuthResponse = await response.json();

    // Store token and user info
    localStorage.setItem(TOKEN_KEY, data.access_token);
    localStorage.setItem(USER_KEY, JSON.stringify(data.user));

    return null;
  } catch (err) {
    if (err instanceof Error && err.message.toLowerCase().includes("fetch")) {
      return new Error("Backend API is unreachable. Start backend server and retry.");
    }
    return err instanceof Error ? err : new Error("Login failed");
  }
}

/**
 * Sign in with Google OAuth using Supabase.
 * Gets the ID token and exchanges it for our JWT token.
 */
export async function signInWithGoogle(): Promise<Error | null> {
  try {
    // Use Supabase client to handle Google OAuth flow
    const { createClient } = await import("@supabase/supabase-js");
    
    const supabaseUrl = import.meta.env.VITE_SUPABASE_URL;
    const supabaseKey = import.meta.env.VITE_SUPABASE_ANON_KEY;
    
    if (!supabaseUrl || !supabaseKey) {
      return new Error("Supabase configuration missing");
    }
    
    const supabase = createClient(supabaseUrl, supabaseKey);

    // Prevent silent reuse of an old provider session.
    await supabase.auth.signOut();
    
    // Start Google OAuth flow
    const { data, error: signInError } = await supabase.auth.signInWithOAuth({
      provider: "google",
      options: {
        redirectTo: `${window.location.origin}/auth/callback`,
        queryParams: {
          prompt: "select_account",
        },
      },
    });
    
    if (signInError) {
      return signInError;
    }
    
    // Redirect to Google
    if (data?.url) {
      window.location.href = data.url;
    }
    
    return null;
  } catch (err) {
    return err instanceof Error ? err : new Error("Google sign-in failed");
  }
}

/**
 * Exchange Google ID token for our JWT token.
 * Called after Google OAuth redirect.
 */
export async function exchangeGoogleToken(idToken: string): Promise<Error | null> {
  try {
    const response = await fetchAuthWithFallback(`/api/auth/google`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        id_token: idToken,
      }),
    });

    if (!response.ok) {
      const errorData = await response.json();
      return new Error(errorData.detail || "Google authentication failed");
    }

    const data: AuthResponse = await response.json();

    // Store token and user info
    localStorage.setItem(TOKEN_KEY, data.access_token);
    localStorage.setItem(USER_KEY, JSON.stringify(data.user));

    return null;
  } catch (err) {
    if (err instanceof Error && err.message.toLowerCase().includes("fetch")) {
      return new Error("Backend API is unreachable. Start backend server and retry.");
    }
    return err instanceof Error ? err : new Error("Token exchange failed");
  }
}

/**
 * Get the current session/token.
 */
export function getAccessToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

/**
 * Get the current user from storage.
 */
export async function getCurrentUser(): Promise<{ id: string; full_name: string; email: string } | null> {
  const userStr = localStorage.getItem(USER_KEY);
  if (!userStr) return null;

  try {
    return JSON.parse(userStr);
  } catch {
    return null;
  }
}

/**
 * Sign out and clear stored credentials.
 */
export async function signOut(): Promise<void> {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
}

/**
 * Check if user is logged in.
 */
export async function isLoggedIn(): Promise<boolean> {
  const token = getAccessToken();
  return !!token;
}

/**
 * Set up an auth state listener (polling for now, can be improved with events).
 */
export function onAuthStateChange(callback: (isLoggedIn: boolean) => void): () => void {
  // Initial check
  isLoggedIn().then(callback);

  // Poll for changes (every 2 seconds)
  const interval = setInterval(async () => {
    const loggedIn = await isLoggedIn();
    callback(loggedIn);
  }, 2000);

  // Return cleanup function
  return () => clearInterval(interval);
}
