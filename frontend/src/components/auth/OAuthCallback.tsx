import { useEffect, useState } from "react";
import { exchangeGoogleToken } from "../../lib/auth";

export function OAuthCallback() {
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function handleCallback() {
      try {
        // Supabase sends tokens in hash fragment (#access_token=...) not query params
        const hashParams = new URLSearchParams(window.location.hash.substring(1));
        let access_token = hashParams.get("access_token");
        let error_param = hashParams.get("error");
        let error_description = hashParams.get("error_description");

        // Fallback to query params in case it's in search
        if (!access_token) {
          const queryParams = new URLSearchParams(window.location.search);
          access_token = queryParams.get("access_token");
          if (!error_param) error_param = queryParams.get("error");
          if (!error_description) error_description = queryParams.get("error_description");
        }

        if (error_param) {
          setError(`OAuth error: ${error_description || error_param}`);
          setLoading(false);
          return;
        }

        if (!access_token) {
          setError("No authorization token received from OAuth provider");
          setLoading(false);
          return;
        }

        // Exchange the Supabase access_token for our JWT token
        const exchangeError = await exchangeGoogleToken(String(access_token));

        if (exchangeError) {
          setError(exchangeError.message);
          setLoading(false);
          return;
        }

        // Redirect to chat page on success
        window.location.href = "/";
      } catch (err) {
        const message = err instanceof Error ? err.message : "Authentication callback failed";
        setError(message);
        setLoading(false);
      }
    }

    handleCallback();
  }, []);

  if (loading) {
    return (
      <main className="flex h-screen items-center justify-center bg-forest-50">
        <div className="text-center">
          <div className="mb-4 h-8 w-8 animate-spin rounded-full border-4 border-forest-300 border-t-forest-600 mx-auto"></div>
          <p className="text-forest-700">Completing authentication...</p>
        </div>
      </main>
    );
  }

  if (error) {
    return (
      <main className="flex h-screen items-center justify-center bg-forest-50">
        <div className="max-w-md rounded-lg border border-red-300 bg-red-50 p-6">
          <h2 className="text-lg font-semibold text-red-900">Authentication Failed</h2>
          <p className="mt-2 text-red-700">{error}</p>
          <button
            onClick={() => {
              window.location.href = "/";
            }}
            className="mt-4 w-full rounded-lg bg-red-600 px-4 py-2 font-semibold text-white hover:bg-red-700"
          >
            Return to Login
          </button>
        </div>
      </main>
    );
  }

  return null;
}
