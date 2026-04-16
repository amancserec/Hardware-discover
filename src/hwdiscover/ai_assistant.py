from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib import error as urllib_error
from urllib import request as urllib_request

from .database import HardwareDatabase
from .utils import read_text


_DEFAULT_CONTEXT_FILES = (
    "README.md",
    "pyproject.toml",
    "src/hwdiscover/service.py",
    "src/hwdiscover/api.py",
    "src/hwdiscover/cli.py",
    "src/hwdiscover/application_compatibility.py",
    "src/hwdiscover/unified_resource_management.py",
    "src/hwdiscover/universal_launcher.py",
    "src/hwdiscover/unified_security.py",
)


@dataclass(slots=True)
class AIFinding:
    category: str
    severity: str
    title: str
    evidence: str
    recommendation: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "category": self.category,
            "severity": self.severity,
            "title": self.title,
            "evidence": self.evidence,
            "recommendation": self.recommendation,
        }


@dataclass(slots=True)
class AIResponse:
    prompt: str
    answer: str
    findings: list[AIFinding] = field(default_factory=list)
    context: dict[str, Any] = field(default_factory=dict)
    source: str = "local"
    external_used: bool = False
    external_model: str | None = None
    external_error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "prompt": self.prompt,
            "answer": self.answer,
            "findings": [finding.to_dict() for finding in self.findings],
            "context": self.context,
            "source": self.source,
            "external_used": self.external_used,
            "external_model": self.external_model,
            "external_error": self.external_error,
        }


class ProjectAIAssistant:
    def __init__(self, database: HardwareDatabase | None, project_root: str | Path | None = None) -> None:
        self.database = database
        self.project_root = Path(project_root or Path.cwd()).resolve()

    def ask(
        self,
        prompt: str,
        goal: str = "general",
        mode: str = "balanced",
        include_files: list[str] | None = None,
        max_findings: int = 12,
        use_external: bool = True,
        external_model: str | None = None,
    ) -> AIResponse:
        snapshot = self._latest_snapshot()
        history = self._history(limit=80)
        files = self._collect_files(include_files)
        prompt_lc = prompt.lower().strip()

        findings = self._analyze_prompt(prompt_lc, snapshot, history, files)
        if len(findings) > max_findings:
            findings = findings[:max_findings]

        answer = self._compose_answer(prompt, goal, mode, findings, files, snapshot)
        context = {
            "project_root": str(self.project_root),
            "snapshot_available": snapshot is not None,
            "history_samples": len(history),
            "files_reviewed": list(files.keys()),
            "goal": goal,
            "mode": mode,
            "external_fallback_enabled": use_external,
        }
        response = AIResponse(prompt=prompt, answer=answer, findings=findings, context=context)

        if use_external and self._should_escalate(prompt_lc, findings):
            external_result = self._ask_openrouter(
                prompt=prompt,
                goal=goal,
                mode=mode,
                local_answer=answer,
                findings=findings,
                snapshot=snapshot,
                history=history,
                files=files,
                model=external_model,
            )
            if external_result["ok"]:
                response.answer = external_result["answer"]
                response.source = "openrouter"
                response.external_used = True
                response.external_model = external_result["model"]
            else:
                response.external_error = external_result["error"]
                response.context["external_fallback_error"] = external_result["error"]
        return response

    def _latest_snapshot(self) -> dict[str, Any] | None:
        if self.database is None:
            return None
        return self.database.latest_snapshot()

    def _history(self, limit: int = 80) -> list[dict[str, Any]]:
        if self.database is None:
            return []
        return self.database.history(limit=limit)

    def _collect_files(self, include_files: list[str] | None) -> dict[str, str]:
        relative_files = include_files or list(_DEFAULT_CONTEXT_FILES)
        collected: dict[str, str] = {}
        for rel_path in relative_files:
            path = (self.project_root / rel_path).resolve()
            if not path.exists() or not str(path).startswith(str(self.project_root)):
                continue
            text = read_text(path)
            if text:
                collected[rel_path] = text[:6000]
        return collected

    def _analyze_prompt(
        self,
        prompt: str,
        snapshot: dict[str, Any] | None,
        history: list[dict[str, Any]],
        files: dict[str, str],
    ) -> list[AIFinding]:
        findings: list[AIFinding] = []
        combined_text = "\n".join(files.values()).lower()

        if any(token in prompt for token in ("problem", "issue", "error", "bug", "fail", "broken", "diagnose", "troubleshoot")):
            findings.extend(self._diagnostic_findings(snapshot, history, combined_text))
        if any(token in prompt for token in ("config", "configuration", "setup", "settings", "run", "live", "deploy", "start")):
            findings.extend(self._configuration_findings(snapshot, combined_text))
        if any(token in prompt for token in ("security", "malware", "privacy", "isolation", "permission")):
            findings.extend(self._security_findings(snapshot, history, combined_text))
        if any(token in prompt for token in ("launcher", "app", "application", "compatibility", "android", "windows")):
            findings.extend(self._application_findings(snapshot, combined_text))
        if not findings:
            findings.append(
                AIFinding(
                    category="general",
                    severity="info",
                    title="Prompt interpreted as general project assistance",
                    evidence="The prompt did not match a specific troubleshooting category.",
                    recommendation="Ask for a target such as setup, runtime, security, launcher, compatibility, or configuration.",
                )
            )
        return self._dedupe_findings(findings)

    def _diagnostic_findings(self, snapshot: dict[str, Any] | None, history: list[dict[str, Any]], combined_text: str) -> list[AIFinding]:
        findings: list[AIFinding] = []
        if snapshot is None:
            findings.append(
                AIFinding(
                    category="diagnostics",
                    severity="medium",
                    title="No latest hardware snapshot is available",
                    evidence="The assistant could not find a recent snapshot in SQLite.",
                    recommendation="Run the scan command first so the assistant can inspect current inventory, health, and benchmarks.",
                )
            )
        else:
            inventory = snapshot.get("inventory", {})
            applications = inventory.get("applications", {})
            if not inventory:
                findings.append(
                    AIFinding(
                        category="diagnostics",
                        severity="high",
                        title="Inventory data is missing",
                        evidence="The snapshot exists, but it does not contain inventory data.",
                        recommendation="Run a new scan and verify the hardware collectors can access procfs/sysfs and runtime tools.",
                    )
                )
            if not applications.get("desktop_entries"):
                findings.append(
                    AIFinding(
                        category="applications",
                        severity="medium",
                        title="No desktop application catalog was collected",
                        evidence="The latest inventory has no desktop entry list.",
                        recommendation="Check the applications collector and ensure desktop files are available on the host.",
                    )
                )
        if any(entry.get("kind") == "security_policy" for entry in history):
            findings.append(
                AIFinding(
                    category="diagnostics",
                    severity="low",
                    title="Security policy history exists",
                    evidence="The project has already recorded unified security runs in history.",
                    recommendation="Use the security command with a prompt when you want policy review or containment guidance.",
                )
            )
        if "timeout" in combined_text or "dry_run" in combined_text:
            findings.append(
                AIFinding(
                    category="runtime",
                    severity="info",
                    title="Many actions default to dry-run mode",
                    evidence="Several controllers and policies are designed to avoid live system changes unless explicitly enabled.",
                    recommendation="Confirm whether you want advisory output or actual application before launching control commands.",
                )
            )
        return findings

    def _configuration_findings(self, snapshot: dict[str, Any] | None, combined_text: str) -> list[AIFinding]:
        findings: list[AIFinding] = []
        if "hwdiscover daemon" not in combined_text:
            findings.append(
                AIFinding(
                    category="configuration",
                    severity="medium",
                    title="Daemon startup path should be confirmed",
                    evidence="Project documentation includes CLI and API entry points, but production startup should still be explicit.",
                    recommendation="Use the daemon command with API binding and a persistent database path for live operation.",
                )
            )
        if snapshot is not None:
            fingerprint = snapshot.get("fingerprint")
            if not fingerprint:
                findings.append(
                    AIFinding(
                        category="configuration",
                        severity="medium",
                        title="Snapshot fingerprint is missing",
                        evidence="A valid fingerprint is normally used to detect hardware and state change.",
                        recommendation="Verify discovery is writing complete snapshots and that database persistence is working.",
                    )
                )
        if "0.0.0.0" not in combined_text and "api" in combined_text:
            findings.append(
                AIFinding(
                    category="configuration",
                    severity="info",
                    title="API bind address should be chosen intentionally",
                    evidence="The project exposes a local HTTP API for control and monitoring.",
                    recommendation="Use localhost for local-only use or 0.0.0.0 with firewall protection if you want phone access.",
                )
            )
        return findings

    def _security_findings(self, snapshot: dict[str, Any] | None, history: list[dict[str, Any]], combined_text: str) -> list[AIFinding]:
        findings: list[AIFinding] = []
        if "security" not in combined_text:
            findings.append(
                AIFinding(
                    category="security",
                    severity="low",
                    title="Security guidance exists but should be reviewed against the live host",
                    evidence="The project includes unified security policy generation.",
                    recommendation="Run the security assistant with a prompt that names the host, runtime, and target app type.",
                )
            )
        if snapshot is not None:
            health = snapshot.get("health", {})
            max_temp = health.get("max_temperature_c")
            if isinstance(max_temp, (int, float)) and max_temp >= 85:
                findings.append(
                    AIFinding(
                        category="security",
                        severity="high",
                        title="Thermal stress may affect policy enforcement",
                        evidence=f"Current snapshot reports {max_temp}C max temperature.",
                        recommendation="Reduce load, review cooling, and keep security and resource policies conservative until temperatures stabilize.",
                    )
                )
        if history and len([entry for entry in history if entry.get("kind") == "security_policy"]) == 0:
            findings.append(
                AIFinding(
                    category="security",
                    severity="info",
                    title="No recorded security policy runs yet",
                    evidence="The history table does not show unified security runs.",
                    recommendation="Generate a security policy once so the assistant can learn from previous decisions.",
                )
            )
        return findings

    def _application_findings(self, snapshot: dict[str, Any] | None, combined_text: str) -> list[AIFinding]:
        findings: list[AIFinding] = []
        if snapshot is not None:
            apps = snapshot.get("inventory", {}).get("applications", {})
            runtimes = apps.get("runtimes", {})
            if not self._runtime_available(runtimes, "wine", "proton"):
                findings.append(
                    AIFinding(
                        category="compatibility",
                        severity="medium",
                        title="Windows runtime support is not detected",
                        evidence="No Wine/Proton runtime was detected in the latest inventory.",
                        recommendation="Install and configure a Windows compatibility runtime before trying to launch Windows apps.",
                    )
                )
            if not self._runtime_available(runtimes, "waydroid", "anbox"):
                findings.append(
                    AIFinding(
                        category="compatibility",
                        severity="medium",
                        title="Android runtime support is not detected",
                        evidence="No Waydroid or Anbox runtime was detected in the latest inventory.",
                        recommendation="Install an Android container runtime before enabling Android app support.",
                    )
                )
        if "launcher" in combined_text:
            findings.append(
                AIFinding(
                    category="launcher",
                    severity="low",
                    title="Launcher policy support is already in the project",
                    evidence="The repository includes a universal launcher policy generator.",
                    recommendation="Use prompt-based launcher queries to find application placement, defaults, and app-to-goal mappings.",
                )
            )
        return findings

    def _compose_answer(
        self,
        prompt: str,
        goal: str,
        mode: str,
        findings: list[AIFinding],
        files: dict[str, str],
        snapshot: dict[str, Any] | None,
    ) -> str:
        lines = [f"Prompt: {prompt}", f"Goal: {goal}", f"Mode: {mode}", ""]
        if findings:
            lines.append("Findings:")
            for finding in findings[:6]:
                lines.append(f"- [{finding.severity}] {finding.title}")
                lines.append(f"  Evidence: {finding.evidence}")
                lines.append(f"  Recommendation: {finding.recommendation}")
        else:
            lines.append("No findings were generated.")
        if snapshot is not None:
            inventory = snapshot.get("inventory", {})
            system = snapshot.get("system", {})
            lines.extend(
                [
                    "",
                    "Live context:",
                    f"- Host: {system.get('hostname') or 'unknown'}",
                    f"- Platform: {system.get('platform') or 'unknown'}",
                    f"- Applications collected: {inventory.get('applications', {}).get('desktop_entry_count', 0)}",
                    f"- Latest fingerprint: {snapshot.get('fingerprint') or 'missing'}",
                ]
            )
        if files:
            lines.append("")
            lines.append(f"Reviewed files: {', '.join(list(files.keys())[:5])}")
        return "\n".join(lines).rstrip() + "\n"

    def _dedupe_findings(self, findings: list[AIFinding]) -> list[AIFinding]:
        seen: set[tuple[str, str, str]] = set()
        unique: list[AIFinding] = []
        for finding in findings:
            key = (finding.category, finding.severity, finding.title)
            if key in seen:
                continue
            seen.add(key)
            unique.append(finding)
        return unique

    def _runtime_available(self, runtimes: dict[str, Any], *keys: str) -> bool:
        for key in keys:
            value = runtimes.get(key)
            if isinstance(value, dict):
                if bool(value.get("available")):
                    return True
            elif bool(value):
                return True
        return False

    def _should_escalate(self, prompt: str, findings: list[AIFinding]) -> bool:
        if any(token in prompt for token in ("external", "openrouter", "llm", "deep analysis", "not enough", "unclear", "uncertain")):
            return True
        if not findings:
            return True
        meaningful = [item for item in findings if item.severity in {"high", "medium"}]
        return len(meaningful) == 0

    def _ask_openrouter(
        self,
        prompt: str,
        goal: str,
        mode: str,
        local_answer: str,
        findings: list[AIFinding],
        snapshot: dict[str, Any] | None,
        history: list[dict[str, Any]],
        files: dict[str, str],
        model: str | None,
    ) -> dict[str, Any]:
        api_key = os.environ.get("OPENROUTER_API_KEY", "").strip()
        if not api_key:
            return {"ok": False, "error": "OPENROUTER_API_KEY is not set", "model": None, "answer": ""}

        selected_model = model or os.environ.get("OPENROUTER_MODEL", "openai/gpt-4o-mini")
        summary = {
            "goal": goal,
            "mode": mode,
            "local_answer": local_answer,
            "findings": [finding.to_dict() for finding in findings[:8]],
            "snapshot_available": snapshot is not None,
            "history_samples": len(history),
            "files_reviewed": list(files.keys())[:8],
        }
        user_prompt = (
            "You are an infrastructure troubleshooting assistant. Improve the local analysis answer with actionable steps. "
            "Prefer concrete checks, commands, and config fixes.\n\n"
            f"User prompt: {prompt}\n\n"
            f"Local analysis summary:\n{json.dumps(summary, indent=2, ensure_ascii=True)}"
        )

        payload = {
            "model": selected_model,
            "messages": [
                {"role": "system", "content": "You are a precise systems engineer. Keep guidance safe, practical, and concise."},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.2,
        }
        body = json.dumps(payload).encode("utf-8")
        req = urllib_request.Request(
            "https://openrouter.ai/api/v1/chat/completions",
            data=body,
            method="POST",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "HTTP-Referer": "https://local.hwdiscover",
                "X-Title": "hwdiscover-ai-assistant",
            },
        )
        try:
            with urllib_request.urlopen(req, timeout=25) as response:
                raw = response.read().decode("utf-8", errors="replace")
        except urllib_error.HTTPError as exc:
            try:
                raw = exc.read().decode("utf-8", errors="replace")
            except OSError:
                raw = ""
            return {"ok": False, "error": f"OpenRouter HTTP error: {exc.code} {raw[:280]}", "model": selected_model, "answer": ""}
        except (urllib_error.URLError, OSError) as exc:
            return {"ok": False, "error": f"OpenRouter request failed: {exc}", "model": selected_model, "answer": ""}

        try:
            data = json.loads(raw)
            answer = data.get("choices", [{}])[0].get("message", {}).get("content", "").strip()
        except (ValueError, IndexError, TypeError):
            return {"ok": False, "error": "OpenRouter returned an invalid response", "model": selected_model, "answer": ""}
        if not answer:
            return {"ok": False, "error": "OpenRouter returned an empty completion", "model": selected_model, "answer": ""}
        return {"ok": True, "error": None, "model": selected_model, "answer": answer}


def ask_project_ai(
    database: HardwareDatabase | None,
    prompt: str,
    goal: str = "general",
    mode: str = "balanced",
    include_files: list[str] | None = None,
    use_external: bool = True,
    external_model: str | None = None,
    project_root: str | Path | None = None,
) -> dict[str, Any]:
    assistant = ProjectAIAssistant(database, project_root=project_root)
    return assistant.ask(
        prompt=prompt,
        goal=goal,
        mode=mode,
        include_files=include_files,
        use_external=use_external,
        external_model=external_model,
    ).to_dict()
