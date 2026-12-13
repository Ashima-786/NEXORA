import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { CheckCircle2, Cpu, KeyRound, Mail } from "lucide-react";
import { nexoraApi } from "@/services/api/nexora";
import { ErrorBanner } from "@/components/common/UIPrimitives";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [token, setToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [step, setStep] = useState<"request" | "reset" | "done">("request");
  const [infoMsg, setInfoMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleRequest(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const res = await nexoraApi.forgotPassword(email);
      setInfoMsg(res.message);
      if (res.reset_token_preview) {
        setToken(res.reset_token_preview);
      }
      setStep("reset");
    } catch {
      setError("Failed to generate reset request.");
    } finally {
      setLoading(false);
    }
  }

  async function handleReset(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      await nexoraApi.resetPassword(token, newPassword);
      setStep("done");
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ||
        "Invalid or expired reset token.";
      setError(msg);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-midnight-950 p-4">
      <div className="nexora-glass w-full max-w-md rounded-3xl p-8">
        <Link to="/" className="inline-flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-blue-500 to-violet-600 shadow-glow">
            <Cpu className="h-5 w-5 text-white" />
          </div>
          <span className="font-display text-lg font-bold tracking-wider text-white">
            NEXORA
          </span>
        </Link>

        <h1 className="mt-6 font-display text-2xl font-bold text-white">
          Password Recovery
        </h1>

        {error && (
          <div className="mt-4">
            <ErrorBanner message={error} />
          </div>
        )}

        {step === "request" && (
          <form onSubmit={handleRequest} className="mt-5 space-y-4">
            <p className="text-sm text-slate-400">
              Enter your registered email to request a password reset token.
            </p>
            <div className="relative">
              <Mail className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-slate-500" />
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@company.com"
                className="nexora-input pl-10"
              />
            </div>
            <button type="submit" disabled={loading} className="nexora-btn-primary w-full">
              {loading ? "Generating..." : "Send Reset Token"}
            </button>
          </form>
        )}

        {step === "reset" && (
          <form onSubmit={handleReset} className="mt-5 space-y-4">
            {infoMsg && (
              <p className="rounded-xl border border-cyan-500/30 bg-cyan-950/30 p-3 text-xs text-cyan-200">
                {infoMsg}
              </p>
            )}
            <div>
              <label className="mb-1.5 block text-xs text-slate-300">Reset Token</label>
              <div className="relative">
                <KeyRound className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-slate-500" />
                <input
                  type="text"
                  required
                  value={token}
                  onChange={(e) => setToken(e.target.value)}
                  className="nexora-input pl-10 font-mono text-xs"
                />
              </div>
            </div>
            <div>
              <label className="mb-1.5 block text-xs text-slate-300">New Password</label>
              <input
                type="password"
                required
                minLength={8}
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                placeholder="Minimum 8 characters"
                className="nexora-input"
              />
            </div>
            <button type="submit" disabled={loading} className="nexora-btn-primary w-full">
              {loading ? "Resetting..." : "Confirm Password Reset"}
            </button>
          </form>
        )}

        {step === "done" && (
          <div className="mt-6 space-y-4 text-center">
            <CheckCircle2 className="mx-auto h-10 w-10 text-emerald-400" />
            <p className="text-sm text-slate-200">
              Your password has been updated and all prior sessions were revoked.
            </p>
            <Link to="/login" className="nexora-btn-primary w-full">
              Return to Sign In
            </Link>
          </div>
        )}
      </div>
    </div>
  );
}
