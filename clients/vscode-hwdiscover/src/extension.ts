import * as vscode from "vscode";

async function fetchJson(url: string): Promise<any> {
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`HTTP ${response.status}: ${response.statusText}`);
  }
  return response.json();
}

function getApiBaseUrl(): string {
  const config = vscode.workspace.getConfiguration("hwdiscover");
  return config.get<string>("apiBaseUrl", "http://127.0.0.1:8765").replace(/\/$/, "");
}

export function activate(context: vscode.ExtensionContext): void {
  context.subscriptions.push(
    vscode.commands.registerCommand("hwdiscover.health", async () => {
      try {
        const data = await fetchJson(`${getApiBaseUrl()}/api/v1/health`);
        vscode.window.showInformationMessage(`hwdiscover health loaded: ${Object.keys(data).length} fields.`);
      } catch (error) {
        vscode.window.showErrorMessage(`hwdiscover health failed: ${String(error)}`);
      }
    })
  );

  context.subscriptions.push(
    vscode.commands.registerCommand("hwdiscover.platformProfile", async () => {
      try {
        const data = await fetchJson(`${getApiBaseUrl()}/api/v1/platform-profile`);
        const targets = (data.supported_targets || []).join(", ");
        vscode.window.showInformationMessage(`Supported targets: ${targets}`);
      } catch (error) {
        vscode.window.showErrorMessage(`platform profile failed: ${String(error)}`);
      }
    })
  );
}

export function deactivate(): void {
  // No-op for extension shutdown.
}
