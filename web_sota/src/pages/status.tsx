import { Activity, Clock, Send, ShieldCheck } from "lucide-react";
import { useEffect, useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { API_BASE, type Stats } from "../lib/api";

export function Status() {
  const [stats, setStats] = useState<Stats | null>(null);

  useEffect(() => {
    const load = () =>
      fetch(`${API_BASE}/api/v1/stats`)
        .then((r) => (r.ok ? r.json() : null))
        .then(setStats)
        .catch(() => setStats(null));
    load();
    const timer = setInterval(load, 10_000);
    return () => clearInterval(timer);
  }, []);

  const targets = Object.entries(stats?.targets ?? {});
  const count = (status: string) =>
    targets.filter(([, t]) => t.status === status).length;
  const cards = [
    {
      title: "Backend Connection",
      icon: ShieldCheck,
      value: stats ? "Connected" : "Offline",
      note: API_BASE,
    },
    {
      title: "Running Targets",
      icon: Activity,
      value: stats ? count("running") : "--",
      note: `${count("installed")} more installed`,
    },
    {
      title: "Messages Sent",
      icon: Send,
      value: stats?.messages_sent ?? "--",
      note: "Since backend start",
    },
    {
      title: "Uptime",
      icon: Clock,
      value: stats ? `${Math.floor(stats.uptime_seconds / 60)}m` : "--",
      note: "Backend runtime",
    },
  ];

  return (
    <div className="flex flex-col space-y-6">
      <div>
        <h2 className="text-2xl font-bold tracking-tight text-white">
          System Status
        </h2>
        <p className="text-slate-400">
          Target availability and connection health
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {cards.map(({ title, icon: Icon, value, note }) => (
          <Card key={title} className="border-slate-800 bg-slate-950/50">
            <CardHeader className="flex flex-row items-center space-y-0 pb-2">
              <CardTitle className="text-sm font-medium text-slate-300">
                {title}
              </CardTitle>
              <Icon className="h-4 w-4 ml-auto text-blue-500" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold text-white">{value}</div>
              <p className="text-xs text-slate-500 mt-1">{note}</p>
            </CardContent>
          </Card>
        ))}
      </div>

      <Card className="border-slate-800 bg-slate-950/50">
        <CardHeader>
          <CardTitle className="text-white">Targets</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2">
          {targets.map(([name, t]) => (
            <div
              key={name}
              className="flex justify-between rounded border border-slate-800 px-3 py-2 text-sm"
            >
              <span className="capitalize text-slate-200">{name}</span>
              <span className="text-slate-400">
                {t.status.replace("_", " ")}
                {t.port ? ` · port ${t.port}` : ""}
              </span>
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}
