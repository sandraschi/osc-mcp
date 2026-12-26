// The installed app has its own backend port, baked in by native/build.ps1
export const API_BASE: string =
  import.meta.env.VITE_API_BASE ?? "http://127.0.0.1:10767";

export type Stats = {
  targets: Record<
    string,
    { status: "running" | "installed" | "not_installed"; port: number | null }
  >;
  messages_sent: number;
  uptime_seconds: number;
  backend_port: number;
};

/** Run an MCP tool and return its own result, without the API envelope. */
export async function callTool(
  name: string,
  args: Record<string, unknown> = {},
): Promise<any> {
  const response = await fetch(`${API_BASE}/api/v1/tools/call`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name, arguments: args }),
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.detail ?? `HTTP ${response.status}`);
  }
  return data.result?.structured_content ?? data;
}
