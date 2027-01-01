import type { ReactNode } from "react";

type BadgeVariant = "emerald" | "rose" | "amber" | "blue" | "slate" | "indigo" | "purple";

const VARIANTS: Record<BadgeVariant, string> = {
  emerald: "bg-emerald-50 text-emerald-700 border-emerald-200",
  rose: "bg-rose-50 text-rose-700 border-rose-200",
  amber: "bg-amber-50 text-amber-700 border-amber-200",
  blue: "bg-blue-50 text-blue-700 border-blue-200",
  slate: "bg-slate-100 text-slate-700 border-slate-200",
  indigo: "bg-indigo-50 text-indigo-700 border-indigo-200",
  purple: "bg-purple-50 text-purple-700 border-purple-200",
};

export function Badge({
  children,
  variant = "slate",
  className = "",
}: {
  children: ReactNode;
  variant?: BadgeVariant;
  className?: string;
}) {
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-medium capitalize ${VARIANTS[variant]} ${className}`}
    >
      {children}
    </span>
  );
}

export function StatusBadge({ status }: { status: string }) {
  const key = status.toLowerCase();
  if (key === "online" || key === "healthy" || key === "resolved") {
    return (
      <Badge variant="emerald">
        <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
        {status}
      </Badge>
    );
  }
  if (key === "offline" || key === "critical" || key === "blocked") {
    return (
      <Badge variant="rose">
        <span className="h-1.5 w-1.5 rounded-full bg-rose-500" />
        {status}
      </Badge>
    );
  }
  if (key === "degraded" || key === "high" || key === "medium" || key === "open") {
    return (
      <Badge variant={key === "high" ? "rose" : "amber"}>
        <span className={`h-1.5 w-1.5 rounded-full ${key === "high" ? "bg-rose-500" : "bg-amber-500"}`} />
        {status}
      </Badge>
    );
  }
  if (key === "low") {
    return <Badge variant="blue">{status}</Badge>;
  }
  return <Badge variant="slate">{status}</Badge>;
}

export function SourceBadge({ source }: { source: string }) {
  if (source === "live") return <Badge variant="emerald">Live Check</Badge>;
  if (source === "demo") return <Badge variant="purple">Demo Data</Badge>;
  return <Badge variant="slate">Manual</Badge>;
}
