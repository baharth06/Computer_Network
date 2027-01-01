import { useState } from "react";
import { Activity, Bell, Download, FileSpreadsheet, Network, Router } from "lucide-react";
import { DataSourceBanner } from "../components/UiPrimitives";
import { useToast } from "../hooks/useToast";
import { api } from "../services/api";

const REPORT_CARDS = [
  {
    type: "devices",
    title: "Device Inventory Report",
    description: "Complete list of registered routers, switches, servers, printers, APs, and endpoints with VLAN and status metadata.",
    icon: Router,
    filename: "campus_devices_inventory.csv",
  },
  {
    type: "vlans",
    title: "VLAN Records Report",
    description: "All configured VLAN IDs, departments, network addresses, subnet masks, default gateways, and device counts.",
    icon: Network,
    filename: "campus_vlans_report.csv",
  },
  {
    type: "monitoring",
    title: "Monitoring History Report",
    description: "Historical ICMP, TCP, and demo connectivity probe records including reachability, latency, packet loss, and source tags.",
    icon: Activity,
    filename: "campus_monitoring_history.csv",
  },
  {
    type: "performance",
    title: "Performance Metrics Report",
    description: "Time-series availability, average latency, packet loss, and demo throughput snapshots directly from the database.",
    icon: FileSpreadsheet,
    filename: "campus_performance_metrics.csv",
  },
  {
    type: "alerts",
    title: "Alert History Report",
    description: "Full operational alert audit log with severity, rule name, metric vs threshold, data source, and resolution details.",
    icon: Bell,
    filename: "campus_alert_history.csv",
  },
];

export function ReportsPage() {
  const { notify } = useToast();
  const [downloading, setDownloading] = useState<string | null>(null);

  const handleDownload = async (reportType: string) => {
    setDownloading(reportType);
    try {
      const { filename, blob } = await api.downloadReport(reportType);
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = filename;
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      notify("success", `Downloaded ${filename}`);
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Failed to download CSV report.");
    } finally {
      setDownloading(null);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-slate-900">Downloadable CSV Reports</h2>
        <p className="text-sm text-slate-500">
          Export live database records in CSV format for academic documentation, audits, and offline analysis.
        </p>
      </div>

      <DataSourceBanner
        title="Database-Backed Exports"
        description="Every CSV file is streamed directly from live SQLite/PostgreSQL database tables. Monitoring, performance, and alert exports preserve explicit live vs demo source columns."
      />

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {REPORT_CARDS.map(({ type, title, description, icon: Icon, filename }) => (
          <div key={type} className="noc-card flex flex-col justify-between p-5">
            <div>
              <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-lg bg-blue-50 text-blue-600">
                <Icon className="h-5 w-5" />
              </div>
              <h3 className="text-base font-bold text-slate-900">{title}</h3>
              <p className="mt-1.5 text-xs leading-relaxed text-slate-500">{description}</p>
              <p className="mt-3 rounded-md bg-slate-50 px-2.5 py-1.5 font-mono text-[11px] text-slate-600">
                {filename}
              </p>
            </div>
            <button
              type="button"
              disabled={downloading === type}
              onClick={() => handleDownload(type)}
              className="noc-btn-primary mt-5 w-full"
            >
              <Download className="h-4 w-4" />
              {downloading === type ? "Exporting..." : "Download CSV"}
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
