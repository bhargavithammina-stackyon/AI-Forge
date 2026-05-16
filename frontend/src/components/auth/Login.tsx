import { FormEvent, useState } from "react";
import { signInWithGoogle } from "../../lib/auth";

type LoginProps = {
  onLogin: (email: string, password: string) => Promise<void>;
  onSignup: (fullName: string, email: string, password: string, confirmPassword: string) => Promise<void>;
  error?: string;
};

export function Login({ onLogin, onSignup, error }: LoginProps) {
  const allowedDomain = (import.meta.env.VITE_ALLOWED_EMAIL_DOMAIN || "stackyon.com").toLowerCase();
  const [mode, setMode] = useState<"login" | "signup">("login");
  const [loading, setLoading] = useState(false);
  const [localError, setLocalError] = useState("");
  const [googleLoading, setGoogleLoading] = useState(false);
  
  // Login fields
  const [loginEmail, setLoginEmail] = useState("");
  const [loginPassword, setLoginPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);

  // Signup fields
  const [fullName, setFullName] = useState("");
  const [signupEmail, setSignupEmail] = useState("");
  const [signupEmailConfirm, setSignupEmailConfirm] = useState("");
  const [signupPassword, setSignupPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showSignupPassword, setShowSignupPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);

  // Standard email format validation
  const isValidEmail = (email: string): boolean => {
    const emailPattern = /^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$/;
    return emailPattern.test(email.toLowerCase());
  };

  const isAllowedDomain = (email: string): boolean => {
    const value = email.toLowerCase();
    return value.endsWith(`@${allowedDomain}`);
  };

  // Password strength validation
  const getPasswordStrength = (password: string): { strength: "weak" | "medium" | "strong"; score: number } => {
    let score = 0;
    if (password.length >= 8) score++;
    if (password.length >= 12) score++;
    if (/[A-Z]/.test(password)) score++;
    if (/[a-z]/.test(password)) score++;
    if (/[0-9]/.test(password)) score++;
    if (/[^a-zA-Z0-9]/.test(password)) score++;

    if (score <= 2) return { strength: "weak", score };
    if (score <= 4) return { strength: "medium", score };
    return { strength: "strong", score };
  };

  // Validate login form
  const validateLoginForm = (): boolean => {
    if (!loginEmail.trim()) {
      setLocalError("Email is required");
      return false;
    }
    if (!isValidEmail(loginEmail)) {
      setLocalError("Please enter a valid email address");
      return false;
    }
    if (!isAllowedDomain(loginEmail)) {
      setLocalError(`Use your organization email (@${allowedDomain})`);
      return false;
    }
    if (!loginPassword.trim()) {
      setLocalError("Password is required");
      return false;
    }
    return true;
  };

  // Validate signup form
  const validateSignupForm = (): boolean => {
    if (!fullName.trim()) {
      setLocalError("Full name is required");
      return false;
    }
    if (!signupEmail.trim()) {
      setLocalError("Email is required");
      return false;
    }
    if (!isValidEmail(signupEmail)) {
      setLocalError("Please enter a valid email address");
      return false;
    }
    if (!isAllowedDomain(signupEmail)) {
      setLocalError(`Use your organization email (@${allowedDomain})`);
      return false;
    }
    if (signupEmail !== signupEmailConfirm) {
      setLocalError("Email addresses do not match");
      return false;
    }
    if (!signupPassword.trim()) {
      setLocalError("Password is required");
      return false;
    }
    const { strength } = getPasswordStrength(signupPassword);
    if (strength === "weak") {
      setLocalError("Password is too weak. Use at least 8 characters with uppercase, lowercase, numbers, and symbols");
      return false;
    }
    if (signupPassword !== confirmPassword) {
      setLocalError("Passwords do not match");
      return false;
    }
    return true;
  };

  // Handle login submit
  const handleLoginSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setLocalError("");

    if (!validateLoginForm()) return;

    setLoading(true);
    try {
      await onLogin(loginEmail, loginPassword);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Login failed";
      setLocalError(message);
    } finally {
      setLoading(false);
    }
  };

  // Handle signup submit
  const handleSignupSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setLocalError("");

    if (!validateSignupForm()) return;

    setLoading(true);
    try {
      await onSignup(fullName, signupEmail, signupPassword, confirmPassword);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Signup failed";
      setLocalError(message);
    } finally {
      setLoading(false);
    }
  };

  // Handle Google sign in
  const handleGoogleSignIn = async () => {
    setGoogleLoading(true);
    setLocalError("");
    try {
      const err = await signInWithGoogle();
      if (err) {
        setLocalError(err.message);
        setGoogleLoading(false);
      }
      // Note: signInWithGoogle redirects, so if we get here without redirect,
      // it means there was an error (handled above)
    } catch (err) {
      const message = err instanceof Error ? err.message : "Google sign-in failed";
      setLocalError(message);
      setGoogleLoading(false);
    }
  };

  const passwordStrength = getPasswordStrength(signupPassword);
  const passwordStrengthColor =
    passwordStrength.strength === "weak"
      ? "bg-red-500"
      : passwordStrength.strength === "medium"
        ? "bg-yellow-500"
        : "bg-green-500";

  return (
    <main className="mx-auto mt-8 max-w-lg rounded-3xl border border-forest-900/10 bg-white/85 p-7 shadow-[0_28px_70px_-32px_rgba(7,38,28,0.55)] backdrop-blur-md fade-in-up md:mt-14">
      <div className="mb-5 inline-flex items-center rounded-full border border-forest-200 bg-white/80 px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.12em] text-forest-700">
        Enterprise Workspace
      </div>

      {/* Header */}
      <div className="mb-7 text-center">
        <h1 className="text-4xl font-bold text-forest-900">Secure Access Portal</h1>
        <p className="mt-2 text-sm text-forest-800/80">
          {mode === "login" ? "Sign in to your account" : "Create your account"}
        </p>
      </div>

      {/* Error message */}
      {(localError || error) && (
        <div className="mb-5 rounded-xl border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700">
          {localError || error}
        </div>
      )}

      {/* LOGIN MODE */}
      {mode === "login" ? (
        <form onSubmit={handleLoginSubmit} className="space-y-4" autoComplete="off">
          {/* Email */}
          <div>
            <label className="block text-sm font-medium text-forest-900">Email</label>
            <input
              type="email"
              value={loginEmail}
              onChange={(e) => setLoginEmail(e.target.value)}
              placeholder={`name@${allowedDomain}`}
              className="mt-1 w-full rounded-xl border border-forest-900/20 bg-white/75 px-4 py-2.5 text-sm focus:border-forest-600 focus:outline-none focus:ring-2 focus:ring-forest-600/20"
              disabled={loading}
              autoComplete="new-password"
              name="login_email_no_autofill"
            />
          </div>

          {/* Password */}
          <div>
            <label className="block text-sm font-medium text-forest-900">Password</label>
            <div className="relative mt-1">
              <input
                type={showPassword ? "text" : "password"}
                value={loginPassword}
                onChange={(e) => setLoginPassword(e.target.value)}
                placeholder="Enter your password"
                className="w-full rounded-xl border border-forest-900/20 bg-white/75 px-4 py-2.5 text-sm focus:border-forest-600 focus:outline-none focus:ring-2 focus:ring-forest-600/20"
                disabled={loading}
                autoComplete="new-password"
                name="login_password_no_autofill"
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-forest-600 hover:text-forest-700"
              >
                {showPassword ? "Hide" : "Show"}
              </button>
            </div>
          </div>

          {/* Submit button */}
          <button
            type="submit"
            disabled={loading || !loginEmail || !loginPassword}
            className="w-full rounded-xl bg-gradient-to-r from-forest-600 to-forest-700 px-4 py-2.5 font-semibold text-white transition hover:brightness-105 disabled:opacity-60"
          >
            {loading ? "Signing in..." : "Sign In"}
          </button>

          {/* Divider */}
          <div className="flex items-center gap-3">
            <div className="flex-1 border-t border-forest-900/20" />
            <span className="text-xs text-forest-800">or</span>
            <div className="flex-1 border-t border-forest-900/20" />
          </div>

          {/* Google Sign In Button */}
          <button
            type="button"
            onClick={handleGoogleSignIn}
            disabled={googleLoading}
            className="w-full rounded-xl border border-forest-900/20 bg-white/80 px-4 py-2.5 font-semibold text-forest-900 transition hover:bg-forest-50 disabled:opacity-60"
          >
            {googleLoading ? "Signing in with Google..." : "Sign in with Google"}
          </button>

          {/* Switch to signup */}
          <p className="text-center text-sm text-forest-800">
            Don't have an account?{" "}
            <button
              type="button"
              onClick={() => {
                setMode("signup");
                setLocalError("");
              }}
              className="font-semibold text-forest-600 hover:text-forest-700"
            >
              Create one
            </button>
          </p>
        </form>
      ) : (
        /* SIGNUP MODE */
        <form onSubmit={handleSignupSubmit} className="space-y-4" autoComplete="off">
          {/* Full Name */}
          <div>
            <label className="block text-sm font-medium text-forest-900">Full Name</label>
            <input
              type="text"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="John Doe"
              className="mt-1 w-full rounded-xl border border-forest-900/20 bg-white/75 px-4 py-2.5 text-sm focus:border-forest-600 focus:outline-none focus:ring-2 focus:ring-forest-600/20"
              disabled={loading}
              autoComplete="new-password"
              name="signup_name_no_autofill"
            />
          </div>

          {/* Email */}
          <div>
            <label className="block text-sm font-medium text-forest-900">Organization Email</label>
            <input
              type="email"
              value={signupEmail}
              onChange={(e) => setSignupEmail(e.target.value)}
              placeholder={`name@${allowedDomain}`}
              className="mt-1 w-full rounded-xl border border-forest-900/20 bg-white/75 px-4 py-2.5 text-sm focus:border-forest-600 focus:outline-none focus:ring-2 focus:ring-forest-600/20"
              disabled={loading}
              autoComplete="new-password"
              name="signup_email_no_autofill"
            />
          </div>

          {/* Confirm Email */}
          <div>
            <label className="block text-sm font-medium text-forest-900">Confirm Email</label>
            <input
              type="email"
              value={signupEmailConfirm}
              onChange={(e) => setSignupEmailConfirm(e.target.value)}
              placeholder={`name@${allowedDomain}`}
              className="mt-1 w-full rounded-xl border border-forest-900/20 bg-white/75 px-4 py-2.5 text-sm focus:border-forest-600 focus:outline-none focus:ring-2 focus:ring-forest-600/20"
              disabled={loading}
              autoComplete="new-password"
              name="signup_email_confirm_no_autofill"
            />
            {signupEmail && signupEmailConfirm && signupEmail !== signupEmailConfirm && (
              <p className="mt-1 text-xs text-red-600">Email addresses do not match</p>
            )}
          </div>

          {/* Password */}
          <div>
            <label className="block text-sm font-medium text-forest-900">Password</label>
            <div className="relative mt-1">
              <input
                type={showSignupPassword ? "text" : "password"}
                value={signupPassword}
                onChange={(e) => setSignupPassword(e.target.value)}
                placeholder="Create a strong password"
                autoComplete="new-password"
                name="signup_password_no_autofill"
                className="w-full rounded-xl border border-forest-900/20 bg-white/75 px-4 py-2.5 text-sm focus:border-forest-600 focus:outline-none focus:ring-2 focus:ring-forest-600/20"
                disabled={loading}
              />
              <button
                type="button"
                onClick={() => setShowSignupPassword(!showSignupPassword)}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-forest-600 hover:text-forest-700"
              >
                {showSignupPassword ? "Hide" : "Show"}
              </button>
            </div>
            {signupPassword && (
              <div className="mt-2 space-y-1">
                <div className="flex h-2 gap-1">
                  {[...Array(6)].map((_, i) => (
                    <div
                      key={i}
                      className={`flex-1 rounded ${
                        i < passwordStrength.score ? passwordStrengthColor : "bg-gray-300"
                      }`}
                    />
                  ))}
                </div>
                <p className="text-xs text-forest-800">
                  Strength:{" "}
                  <span
                    className={
                      passwordStrength.strength === "weak"
                        ? "text-red-600"
                        : passwordStrength.strength === "medium"
                          ? "text-yellow-600"
                          : "text-green-600"
                    }
                  >
                    {passwordStrength.strength}
                  </span>
                </p>
              </div>
            )}
          </div>

          {/* Confirm Password */}
          <div>
            <label className="block text-sm font-medium text-forest-900">Confirm Password</label>
            <div className="relative mt-1">
              <input
                type={showConfirmPassword ? "text" : "password"}
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="Re-enter your password"
                className="w-full rounded-xl border border-forest-900/20 bg-white/75 px-4 py-2.5 text-sm focus:border-forest-600 focus:outline-none focus:ring-2 focus:ring-forest-600/20"
                disabled={loading}
                autoComplete="new-password"
                name="signup_confirm_password_no_autofill"
              />
              <button
                type="button"
                onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-forest-600 hover:text-forest-700"
              >
                {showConfirmPassword ? "Hide" : "Show"}
              </button>
            </div>
            {confirmPassword && signupPassword !== confirmPassword && (
              <p className="mt-1 text-xs text-red-600">Passwords do not match</p>
            )}
          </div>

          {/* Submit button */}
          <button
            type="submit"
            disabled={loading || !fullName || !signupEmail || !signupEmailConfirm || !signupPassword || !confirmPassword}
            className="w-full rounded-xl bg-gradient-to-r from-forest-600 to-forest-700 px-4 py-2.5 font-semibold text-white transition hover:brightness-105 disabled:opacity-60"
          >
            {loading ? "Creating account..." : "Create Account"}
          </button>

          {/* Divider */}
          <div className="flex items-center gap-3">
            <div className="flex-1 border-t border-forest-900/20" />
            <span className="text-xs text-forest-800">or</span>
            <div className="flex-1 border-t border-forest-900/20" />
          </div>

          {/* Google Sign In Button */}
          <button
            type="button"
            onClick={handleGoogleSignIn}
            disabled={googleLoading}
            className="w-full rounded-xl border border-forest-900/20 bg-white/80 px-4 py-2.5 font-semibold text-forest-900 transition hover:bg-forest-50 disabled:opacity-60"
          >
            {googleLoading ? "Signing in with Google..." : "Sign up with Google"}
          </button>

          {/* Switch to login */}
          <p className="text-center text-sm text-forest-800">
            Already have an account?{" "}
            <button
              type="button"
              onClick={() => {
                setMode("login");
                setLocalError("");
              }}
              className="font-semibold text-forest-600 hover:text-forest-700"
            >
              Sign in
            </button>
          </p>
        </form>
      )}
    </main>
  );
}
