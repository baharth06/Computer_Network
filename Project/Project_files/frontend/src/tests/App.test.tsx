import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { SourceBadge, StatusBadge } from "../components/Badge";
import { EmptyState, StatCard } from "../components/UiPrimitives";
import { AuthProvider } from "../hooks/useAuth";
import { ToastProvider } from "../hooks/useToast";
import { LoginPage } from "../pages/LoginPage";
import { ReportsPage } from "../pages/ReportsPage";

describe("UI Components", () => {
  it("renders status and source badges clearly", () => {
    render(
      <div>
        <StatusBadge status="online" />
        <StatusBadge status="offline" />
        <SourceBadge source="live" />
        <SourceBadge source="demo" />
      </div>
    );
    expect(screen.getByText("online")).toBeInTheDocument();
    expect(screen.getByText("offline")).toBeInTheDocument();
    expect(screen.getByText("Live Check")).toBeInTheDocument();
    expect(screen.getByText("Demo Data")).toBeInTheDocument();
  });

  it("renders StatCard and EmptyState content", () => {
    render(
      <div>
        <StatCard label="Total VLANs" value={6} icon={<span>N</span>} />
        <EmptyState title="No Records" description="Nothing to show yet." />
      </div>
    );
    expect(screen.getByText("Total VLANs")).toBeInTheDocument();
    expect(screen.getByText("6")).toBeInTheDocument();
    expect(screen.getByText("No Records")).toBeInTheDocument();
  });
});

describe("LoginPage", () => {
  it("validates empty credentials before submitting", async () => {
    render(
      <ToastProvider>
        <AuthProvider>
          <LoginPage />
        </AuthProvider>
      </ToastProvider>
    );
    fireEvent.click(screen.getByRole("button", { name: /sign in to dashboard/i }));
    await waitFor(() => {
      expect(screen.getByText(/please enter both username and password/i)).toBeInTheDocument();
    });
  });

  it("renders all five CSV report cards", () => {
    vi.stubGlobal("fetch", vi.fn());
    render(
      <ToastProvider>
        <ReportsPage />
      </ToastProvider>
    );
    expect(screen.getByText("Device Inventory Report")).toBeInTheDocument();
    expect(screen.getByText("VLAN Records Report")).toBeInTheDocument();
    expect(screen.getByText("Monitoring History Report")).toBeInTheDocument();
    expect(screen.getByText("Performance Metrics Report")).toBeInTheDocument();
    expect(screen.getByText("Alert History Report")).toBeInTheDocument();
  });
});
