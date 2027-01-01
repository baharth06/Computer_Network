import { useState, type FormEvent } from "react";
import { Lock, Server, ShieldCheck, User } from "lucide-react";
import { useAuth } from "../hooks/useAuth";

export function LoginPage() {
  const { login } = useAuth();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!username.trim() || !password) {
      setError("Please enter both username and password.");
      return;
    }
    setSubmitting(true);
    try {
      await login(username.trim(), password);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen bg-slate-950">
      {/* Left Enterprise Panel */}
      <div className="relative hidden w-1/2 flex-col justify-between overflow-hidden bg-gradient-to-br from-slate-950 via-slate-900 to-blue-950 p-12 text-white lg:flex">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-blue-600 shadow-lg shadow-blue-900/50">
            <ShieldCheck className="h-6 w-6 text-white" />
          </div>
          <div>
            <p className="text-lg font-bold tracking-wide">CampusNet NOC</p>
            <p className="text-xs text-blue-200/80">Centralized Campus Network Management</p>
          </div>
        </div>

        <div className="space-y-6">
          <h2 className="text-3xl font-bold leading-tight">
            Design and Implementation of a Secure, Scalable, and Intelligent Campus Network Management System
          </h2>
          <p className="max-w-lg text-sm leading-relaxed text-slate-300">
            Unified administration portal for hierarchical Core, Distribution, and Access layer visibility,
            six department-wise VLAN segments (10, 20, 30, 40, 50, 99), authorized ICMP/TCP monitoring,
            transparent rule-based health analytics, and CSV audit reporting.
          </p>
          <div className="grid max-w-lg grid-cols-3 gap-4 pt-2">
            {[
              { label: "Hierarchy Layers", value: "3-Tier" },
              { label: "Campus VLANs", value: "6 Subnets" },
              { label: "Auth Security", value: "PBKDF2" },
            ].map((item) => (
              <div key={item.label} className="rounded-xl border border-white/10 bg-white/5 p-3.5">
                <p className="text-lg font-bold text-white">{item.value}</p>
                <p className="text-[11px] text-slate-300">{item.label}</p>
              </div>
            ))}
          </div>
        </div>

        <div className="flex items-center gap-2 text-xs text-slate-400">
          <Server className="h-4 w-4 text-blue-400" />
          Protected administrator gateway — authorized campus access only.
        </div>
      </div>

      {/* Right Login Card */}
      <div className="flex flex-1 items-center justify-center bg-slate-50 px-6 py-12">
        <div className="w-full max-w-md">
          <div className="mb-8 flex items-center gap-3 lg:hidden">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-600">
              <ShieldCheck className="h-5 w-5 text-white" />
            </div>
            <div>
              <p className="text-base font-bold text-slate-900">CampusNet NOC</p>
              <p className="text-xs text-slate-500">Campus Network Management System</p>
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
            <h1 className="text-xl font-bold text-slate-900">Administrator Sign In</h1>
            <p className="mt-1 text-sm text-slate-500">
              Enter your administrator credentials to access the NOC dashboard.
            </p>

            {error && (
              <div className="mt-5 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
                {error}
              </div>
            )}

            <form onSubmit={handleSubmit} className="mt-6 space-y-4">
              <div>
                <label htmlFor="username" className="mb-1.5 block text-xs font-semibold text-slate-700">
                  Username
                </label>
                <div className="relative">
                  <User className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                  <input
                    id="username"
                    type="text"
                    autoComplete="username"
                    value={username}
                    onChange={(e) => setUsername(e.target.value)}
                    placeholder="admin"
                    className="noc-input pl-9"
                  />
                </div>
              </div>

              <div>
                <label htmlFor="password" className="mb-1.5 block text-xs font-semibold text-slate-700">
                  Password
                </label>
                <div className="relative">
                  <Lock className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                  <input
                    id="password"
                    type="password"
                    autoComplete="current-password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Enter administrator password"
                    className="noc-input pl-9"
                  />
                </div>
              </div>

              <button type="submit" disabled={submitting} className="noc-btn-primary mt-2 w-full py-2.5">
                {submitting ? "Signing in..." : "Sign In to Dashboard"}
              </button>
            </form>

            <div className="mt-6 rounded-xl border border-amber-200 bg-amber-50 p-3.5 text-xs text-amber-900">
              <p className="font-semibold">Local Development Note</p>
              <p className="mt-1 opacity-90">
                Default demo credentials are configured via backend environment variables. See{" "}
                <code className="rounded bg-amber-100 px-1 py-0.5 font-mono">README.md</code> and change the
                password after first login in shared environments.
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
