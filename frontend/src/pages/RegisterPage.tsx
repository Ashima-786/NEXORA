import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowRight, Building2, Cpu, Lock, Mail, User } from "lucide-react";
import { nexoraApi } from "@/services/api/nexora";
import { useAuthStore } from "@/store/authStore";
import { ErrorBanner } from "@/components/common/UIPrimitives";

export default function RegisterPage() {
  const navigate = useNavigate();
  const setSession = useAuthStore((s) => s.setSession);
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [organizationName, setOrganizationName] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const res = await nexoraApi.register({
        full_name: fullName,
        email,
        password,
        organization_name: organizationName.trim() || undefined,
      });
      if (res.verification_token_preview) {
        // Store optional dev verification token in sessionStorage for easy one-click verification in Settings
        sessionStorage.setItem("nexora_verify_token", res.verification_token_preview);
      }
      setSession(res);
      navigate("/dashboard");
    } catch (err: unknown) {
      const axiosErr = err as {
        response?: { status?: number; data?: { detail?: string | Array<{ msg: string }> } };
      };
      const detail = axiosErr?.response?.data?.detail;
      const msg = Array.isArray(detail)
        ? detail.map((d) => d.msg).join(", ")
        : typeof detail === "string" && detail
        ? detail
        : !axiosErr?.response || (axiosErr.response.status ?? 0) >= 500
        ? "Cannot reach NEXORA backend API (port 8000). Ensure the FastAPI server is running."
        : "Registration failed. Please check your details.";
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
          Initialize Your Ecosystem
        </h1>
        <p className="mt-1 text-sm text-slate-400">
          Create your account and primary organization workspace.
        </p>

        {error && (
          <div className="mt-4">
            <ErrorBanner message={error} />
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <div>
            <label htmlFor="reg-name" className="mb-1.5 block text-xs font-medium text-slate-300">
              Full Name
            </label>
            <div className="relative">
              <User className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-slate-500" />
              <input
                id="reg-name"
                type="text"
                required
                minLength={2}
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Alex Mercer"
                className="nexora-input pl-10"
              />
            </div>
          </div>

          <div>
            <label htmlFor="reg-email" className="mb-1.5 block text-xs font-medium text-slate-300">
              Work Email
            </label>
            <div className="relative">
              <Mail className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-slate-500" />
              <input
                id="reg-email"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="alex@company.com"
                className="nexora-input pl-10"
              />
            </div>
          </div>

          <div>
            <label htmlFor="reg-org" className="mb-1.5 block text-xs font-medium text-slate-300">
              Workspace / Organization Name
            </label>
            <div className="relative">
              <Building2 className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-slate-500" />
              <input
                id="reg-org"
                type="text"
                value={organizationName}
                onChange={(e) => setOrganizationName(e.target.value)}
                placeholder="Orion Labs"
                className="nexora-input pl-10"
              />
            </div>
          </div>

          <div>
            <label htmlFor="reg-password" className="mb-1.5 block text-xs font-medium text-slate-300">
              Password (minimum 8 characters)
            </label>
            <div className="relative">
              <Lock className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-slate-500" />
              <input
                id="reg-password"
                type="password"
                required
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="nexora-input pl-10"
              />
            </div>
          </div>

          <button type="submit" disabled={loading} className="nexora-btn-primary w-full py-3">
            {loading ? "Creating Workspace..." : "Create Account"}
            <ArrowRight className="h-4 w-4" />
          </button>
        </form>

        <p className="mt-6 text-center text-sm text-slate-400">
          Already have an account?{" "}
          <Link to="/login" className="font-medium text-cyan-400 hover:underline">
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
}
