import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { API_BASE } from "../lib/api";

function LLMSettings() {
  const [providers, setProviders] = useState<
    Record<string, { name: string }[]>
  >({});
  const [selectedProvider, setSelectedProvider] = useState("ollama");
  const [selectedModel, setSelectedModel] = useState("");
  useEffect(() => {
    fetch(`${API_BASE}/api/v1/llm/providers`)
      .then((r) => r.json())
      .then((d) => {
        setProviders(d);
        const savedP = localStorage.getItem("llm_provider") || "ollama";
        const savedM = localStorage.getItem("llm_model") || "";
        setSelectedProvider(savedP);
        const models = d[savedP] || [];
        setSelectedModel(
          savedM && models.some((m: { name: string }) => m.name === savedM)
            ? savedM
            : models[0]?.name || "",
        );
      })
      .catch(() => setProviders({}));
  }, []);
  const save = (p: string, m: string) => {
    localStorage.setItem("llm_provider", p);
    localStorage.setItem("llm_model", m);
  };
  const models = providers[selectedProvider] || [];
  return (
    <div className="space-y-3">
      <select
        className="h-9 w-full rounded-md border border-slate-700 bg-slate-900 px-3 text-sm text-slate-200"
        value={selectedProvider}
        onChange={(e) => {
          const provider = e.target.value;
          const first = providers[provider]?.[0]?.name || "";
          setSelectedProvider(provider);
          setSelectedModel(first);
          save(provider, first);
        }}
      >
        <option value="ollama">Ollama</option>
        <option value="lm_studio">LM Studio</option>
      </select>
      <select
        className="h-9 w-full rounded-md border border-slate-700 bg-slate-900 px-3 text-sm text-slate-200"
        value={selectedModel}
        onChange={(e) => {
          setSelectedModel(e.target.value);
          save(selectedProvider, e.target.value);
        }}
      >
        {models.map((m) => (
          <option key={m.name} value={m.name}>
            {m.name}
          </option>
        ))}
      </select>
      {models.length === 0 && (
        <p className="text-xs text-amber-400">
          No models found. Start the selected engine and reload this page.
        </p>
      )}
    </div>
  );
}

export function Settings() {
  const [connection, setConnection] = useState("");
  const testConnection = async () => {
    setConnection("Testing...");
    try {
      const r = await fetch(`${API_BASE}/api/v1/health`);
      const d = await r.json();
      setConnection(`Connected, version ${d.version}`);
    } catch (e) {
      setConnection(`Failed: ${e instanceof Error ? e.message : e}`);
    }
  };
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold tracking-tight text-white">
          Settings
        </h2>
        <p className="text-slate-400">Manage connections and preferences</p>
      </div>

      <div className="grid gap-6">
        <Card className="border-slate-800 bg-slate-950/50">
          <CardHeader>
            <CardTitle className="text-white">
              LLM Provider Configuration
            </CardTitle>
            <CardDescription className="text-slate-400">
              Provider and model selection
            </CardDescription>
          </CardHeader>
          <CardContent>
            <LLMSettings />
          </CardContent>
        </Card>

        <Card className="border-slate-800 bg-slate-950/50">
          <CardHeader>
            <CardTitle className="text-white">
              VCV Rack Bridge Configuration
            </CardTitle>
            <CardDescription className="text-slate-400">
              Connection details for the OSC-mcp backend bridge
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid gap-2">
              <Label className="text-slate-300">Backend API URL</Label>
              <Input
                className="bg-slate-900 border-slate-800 text-slate-100 placeholder:text-slate-400"
                value={API_BASE}
                readOnly
              />
            </div>
            <div className="flex items-center gap-3">
              <Button
                variant="outline"
                className="border-slate-800 text-slate-300 hover:bg-slate-800"
                onClick={testConnection}
              >
                Test Connection
              </Button>
              <span className="text-sm text-slate-400">{connection}</span>
            </div>
          </CardContent>
        </Card>

        <Card className="border-slate-800 bg-slate-950/50">
          <CardHeader>
            <CardTitle className="text-white">OSC Protocol Settings</CardTitle>
            <CardDescription className="text-slate-400">
              UDP Port configuration for OSC communication
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid gap-2">
              <Label className="text-slate-300">
                OSC Receive Port (Inbound)
              </Label>
              <Input
                className="bg-slate-900 border-slate-800 text-slate-100 placeholder:text-slate-400"
                defaultValue="11000"
              />
            </div>
            <div className="grid gap-2">
              <Label className="text-slate-300">OSC Send Port (Outbound)</Label>
              <Input
                className="bg-slate-900 border-slate-800 text-slate-100 placeholder:text-slate-400"
                defaultValue="11001"
              />
            </div>
            <Button
              variant="outline"
              className="border-slate-800 text-slate-300 hover:bg-slate-800"
            >
              Apply Network Settings
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
