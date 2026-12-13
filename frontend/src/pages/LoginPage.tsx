import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowRight, Cpu, Lock, Mail } from "lucide-react";
import { nexoraApi } from "@/services/api/nexora";
import { useAuthStore } from "@/store/authStore";
import { ErrorBanner } from "@/components/common/UIPrimitives";

export default function LoginPage() {
  const navigate = useNavigate();
  const setSession = useAuthStore((s) => s.setSession);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const res = await nexoraApi.login({ email, password });
      setSession(res);
      navigate("/dashboard");
    } catch (err: unknown) {
      const axiosErr = err as {
        response?: { status?: number; data?: { detail?: string } };
      };
      const detail = axiosErr?.response?.data?.detail;
      const msg = detail
        ? detail
        : !axiosErr?.response || (axiosErr.response.status ?? 0) >= 500
        ? "Cannot reach NEXORA backend API (port 8000). Ensure the FastAPI server is running."
        : "Unable to sign in. Check your credentials.";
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
          Sign in to your Command Center
        </h1>
        <p className="mt-1 text-sm text-slate-400">
          Authenticate to access your workspace agents, memories, and simulations.
        </p>

        {error && (
          <div className="mt-4">
            <ErrorBanner message={error} />
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <div>
            <label htmlFor="login-email" className="mb-1.5 block text-xs font-medium text-slate-300">
              Email Address
            </label>
            <div className="relative">
              <Mail className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-slate-500" />
              <input
                id="login-email"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@company.com"
                className="nexora-input pl-10"
              />
            </div>
          </div>

          <div>
            <div className="mb-1.5 flex items-center justify-between">
              <label htmlFor="login-password" className="text-xs font-medium text-slate-300">
                Password
              </label>
              <Link to="/forgot-password" className="text-xs text-cyan-400 hover:underline">
                Forgot password?
              </Link>
            </div>
            <div className="relative">
              <Lock className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-slate-500" />
              <input
                id="login-password"
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="nexora-input pl-10"
              />
            </div>
          </div>

          <button type="submit" disabled={loading} className="nexora-btn-primary w-full py-3">
            {loading ? "Authenticating..." : "Sign In"}
            <ArrowRight className="h-4 w-4" />
          </button>
        </form>

        <p className="mt-6 text-center text-sm text-slate-400">
          New to NEXORA?{" "}
          <Link to="/register" className="font-medium text-cyan-400 hover:underline">
            Create an account
          </Link>
        </p>
      </div>
    </div>
  );
}
