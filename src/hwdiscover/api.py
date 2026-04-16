from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse
from typing import Any

from .utils import to_yaml


class HardwareAPIServer(ThreadingHTTPServer):
    def __init__(self, server_address: tuple[str, int], service: Any) -> None:
        super().__init__(server_address, HardwareAPIHandler)
        self.service = service


class HardwareAPIHandler(BaseHTTPRequestHandler):
    server: HardwareAPIServer

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        query = parse_qs(parsed.query)
        fmt = (query.get("format", ["json"])[0] or "json").lower()
        snapshot = self.server.service.latest_snapshot or self.server.service.discover()

        if parsed.path == "/api/v1/inventory":
            self._write_response(snapshot.get("inventory", {}), fmt)
            return
        if parsed.path == "/api/v1/health":
            self._write_response(snapshot.get("health", {}), fmt)
            return
        if parsed.path == "/api/v1/baselines":
            self._write_response(self.server.service.database.latest_baselines(), fmt)
            return
        if parsed.path == "/api/v1/status":
            self._write_response(
                {
                    "fingerprint": snapshot.get("fingerprint"),
                    "collected_at": snapshot.get("collected_at"),
                    "alerts": snapshot.get("alerts", []),
                },
                fmt,
            )
            return
        if parsed.path == "/api/v1/learning":
            self._write_response(self.server.service.database.history(limit=50), fmt)
            return
        if parsed.path == "/api/v1/platform-profile":
            self._write_response(self.server.service.platform_profile(), fmt)
            return
        if parsed.path == "/api/v1/ai-assistant":
            prompt = query.get("prompt", [""])[0]
            goal = query.get("goal", ["general"])[0]
            mode = query.get("mode", ["balanced"])[0]
            include_files = [item for item in query.get("file", []) if item]
            external = (query.get("external", ["true"])[0] or "true").lower() in {"1", "true", "yes", "on"}
            external_model = (query.get("model", [""])[0] or "").strip() or None
            autofix = (query.get("autofix", ["false"])[0] or "false").lower() in {"1", "true", "yes", "on"}
            autofix_apply = (query.get("autofix_apply", ["false"])[0] or "false").lower() in {"1", "true", "yes", "on"}
            payload = self.server.service.ask_ai_assistant(
                prompt=prompt,
                goal=goal,
                mode=mode,
                include_files=include_files or None,
                use_external=external,
                external_model=external_model,
                autofix=autofix,
                autofix_apply=autofix_apply,
            )
            self._write_response(payload, fmt)
            return
        if parsed.path == "/api/v1/kernel-config":
            payload = self.server.service.generate_kernel_config()
            if fmt == "yaml":
                self._write_response(payload, fmt)
                return
            if fmt == "json":
                self._write_response(payload, fmt)
                return
            self._write_text_response(payload["text"])
            return
        if parsed.path == "/api/v1/cpu-policy":
            mode = query.get("mode", ["performance"])[0]
            payload = self.server.service.generate_cpu_optimization_policy(mode=mode, apply=False, dry_run=True)
            self._write_response(payload, fmt)
            return
        if parsed.path == "/api/v1/memory-policy":
            mode = query.get("mode", ["balanced"])[0]
            payload = self.server.service.generate_memory_management_policy(mode=mode, apply=False, dry_run=True)
            self._write_response(payload, fmt)
            return
        if parsed.path == "/api/v1/application-policy":
            goal = query.get("goal", ["productivity"])[0]
            mode = query.get("mode", ["balanced"])[0]
            payload = self.server.service.generate_application_compatibility_policy(goal=goal, mode=mode, apply=False, dry_run=True)
            self._write_response(payload, fmt)
            return
        if parsed.path == "/api/v1/unified-resource-policy":
            goal = query.get("goal", ["productivity"])[0]
            mode = query.get("mode", ["balanced"])[0]
            payload = self.server.service.generate_unified_resource_policy(goal=goal, mode=mode, apply=False, dry_run=True)
            self._write_response(payload, fmt)
            return
        if parsed.path == "/api/v1/launcher-policy":
            goal = query.get("goal", ["productivity"])[0]
            mode = query.get("mode", ["balanced"])[0]
            search = query.get("query", [""])[0]
            category = query.get("category", [""])[0]
            platform = query.get("platform", [""])[0]
            try:
                limit = int(query.get("limit", ["30"])[0] or "30")
            except ValueError:
                limit = 30
            payload = self.server.service.generate_universal_launcher_policy(
                goal=goal,
                mode=mode,
                query=search,
                category=category,
                platform=platform,
                limit=limit,
                apply=False,
                dry_run=True,
            )
            self._write_response(payload, fmt)
            return
        if parsed.path == "/api/v1/security-policy":
            goal = query.get("goal", ["productivity"])[0]
            mode = query.get("mode", ["balanced"])[0]
            payload = self.server.service.generate_unified_security_policy(goal=goal, mode=mode, apply=False, dry_run=True)
            self._write_response(payload, fmt)
            return
        if parsed.path == "/api/v1/resource-policy":
            workload = query.get("workload", ["productivity"])[0]
            payload = self.server.service.resource_rebalance(workload=workload, apply=False, dry_run=True)
            self._write_response(payload, fmt)
            return
        if parsed.path == "/api/v1/boot-config":
            payload = self.server.service.generate_bootloader_config()
            if fmt == "yaml":
                self._write_response(payload, fmt)
                return
            if fmt == "json":
                self._write_response(payload, fmt)
                return
            self._write_text_response(payload["grub_cfg"])
            return
        if parsed.path == "/api/v1/secure-boot":
            payload = self.server.service.generate_secure_boot_policy()
            if fmt == "yaml":
                self._write_response(payload, fmt)
                return
            if fmt == "json":
                self._write_response(payload, fmt)
                return
            self._write_text_response(payload["text"])
            return
        if parsed.path == "/api/v1/input-policy":
            mode = query.get("mode", ["focus"])[0]
            payload = self.server.service.generate_input_control_policy(mode=mode, apply=False, dry_run=True)
            self._write_response(payload, fmt)
            return
        if parsed.path == "/api/v1/network-policy":
            mode = query.get("mode", ["balanced"])[0]
            payload = self.server.service.generate_network_stack_policy(mode=mode, apply=False, dry_run=True)
            self._write_response(payload, fmt)
            return
        if parsed.path == "/api/v1/time-policy":
            mode = query.get("mode", ["focus"])[0]
            payload = self.server.service.generate_time_policy(mode=mode, apply=False, dry_run=True)
            self._write_response(payload, fmt)
            return
        self.send_error(404, "Unknown endpoint")

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        query = parse_qs(parsed.query)
        fmt = (query.get("format", ["json"])[0] or "json").lower()
        if parsed.path == "/api/v1/rescan":
            payload = self.server.service.rescan()
            self._write_response(payload, fmt)
            return
        if parsed.path == "/api/v1/optimize":
            workload = query.get("workload", ["productivity"])[0]
            apply = (query.get("apply", ["false"])[0] or "false").lower() in {"1", "true", "yes", "on"}
            payload = self.server.service.optimize(workload=workload, apply=apply)
            self._write_response(payload, fmt)
            return
        if parsed.path == "/api/v1/cpu-control":
            mode = query.get("mode", ["performance"])[0]
            apply = (query.get("apply", ["false"])[0] or "false").lower() in {"1", "true", "yes", "on"}
            dry_run = (query.get("dry_run", ["true"])[0] or "true").lower() in {"1", "true", "yes", "on"}
            payload = self.server.service.generate_cpu_optimization_policy(mode=mode, apply=apply, dry_run=dry_run)
            self._write_response(payload, fmt)
            return
        if parsed.path == "/api/v1/memory-control":
            mode = query.get("mode", ["balanced"])[0]
            apply = (query.get("apply", ["false"])[0] or "false").lower() in {"1", "true", "yes", "on"}
            dry_run = (query.get("dry_run", ["true"])[0] or "true").lower() in {"1", "true", "yes", "on"}
            payload = self.server.service.generate_memory_management_policy(mode=mode, apply=apply, dry_run=dry_run)
            self._write_response(payload, fmt)
            return
        if parsed.path == "/api/v1/application-control":
            goal = query.get("goal", ["productivity"])[0]
            mode = query.get("mode", ["balanced"])[0]
            apply = (query.get("apply", ["false"])[0] or "false").lower() in {"1", "true", "yes", "on"}
            dry_run = (query.get("dry_run", ["true"])[0] or "true").lower() in {"1", "true", "yes", "on"}
            payload = self.server.service.generate_application_compatibility_policy(goal=goal, mode=mode, apply=apply, dry_run=dry_run)
            self._write_response(payload, fmt)
            return
        if parsed.path == "/api/v1/unified-resource-control":
            goal = query.get("goal", ["productivity"])[0]
            mode = query.get("mode", ["balanced"])[0]
            apply = (query.get("apply", ["false"])[0] or "false").lower() in {"1", "true", "yes", "on"}
            dry_run = (query.get("dry_run", ["true"])[0] or "true").lower() in {"1", "true", "yes", "on"}
            payload = self.server.service.generate_unified_resource_policy(goal=goal, mode=mode, apply=apply, dry_run=dry_run)
            self._write_response(payload, fmt)
            return
        if parsed.path == "/api/v1/launcher-control":
            goal = query.get("goal", ["productivity"])[0]
            mode = query.get("mode", ["balanced"])[0]
            search = query.get("query", [""])[0]
            category = query.get("category", [""])[0]
            platform = query.get("platform", [""])[0]
            try:
                limit = int(query.get("limit", ["30"])[0] or "30")
            except ValueError:
                limit = 30
            apply = (query.get("apply", ["false"])[0] or "false").lower() in {"1", "true", "yes", "on"}
            dry_run = (query.get("dry_run", ["true"])[0] or "true").lower() in {"1", "true", "yes", "on"}
            payload = self.server.service.generate_universal_launcher_policy(
                goal=goal,
                mode=mode,
                query=search,
                category=category,
                platform=platform,
                limit=limit,
                apply=apply,
                dry_run=dry_run,
            )
            self._write_response(payload, fmt)
            return
        if parsed.path == "/api/v1/security-control":
            goal = query.get("goal", ["productivity"])[0]
            mode = query.get("mode", ["balanced"])[0]
            apply = (query.get("apply", ["false"])[0] or "false").lower() in {"1", "true", "yes", "on"}
            dry_run = (query.get("dry_run", ["true"])[0] or "true").lower() in {"1", "true", "yes", "on"}
            payload = self.server.service.generate_unified_security_policy(goal=goal, mode=mode, apply=apply, dry_run=dry_run)
            self._write_response(payload, fmt)
            return
        if parsed.path == "/api/v1/ai-control":
            prompt = query.get("prompt", [""])[0]
            goal = query.get("goal", ["general"])[0]
            mode = query.get("mode", ["balanced"])[0]
            include_files = [item for item in query.get("file", []) if item]
            external = (query.get("external", ["true"])[0] or "true").lower() in {"1", "true", "yes", "on"}
            external_model = (query.get("model", [""])[0] or "").strip() or None
            autofix = (query.get("autofix", ["false"])[0] or "false").lower() in {"1", "true", "yes", "on"}
            autofix_apply = (query.get("autofix_apply", ["false"])[0] or "false").lower() in {"1", "true", "yes", "on"}
            payload = self.server.service.ask_ai_assistant(
                prompt=prompt,
                goal=goal,
                mode=mode,
                include_files=include_files or None,
                use_external=external,
                external_model=external_model,
                autofix=autofix,
                autofix_apply=autofix_apply,
            )
            self._write_response(payload, fmt)
            return
        if parsed.path == "/api/v1/resource-rebalance":
            workload = query.get("workload", ["productivity"])[0]
            apply = (query.get("apply", ["false"])[0] or "false").lower() in {"1", "true", "yes", "on"}
            dry_run = (query.get("dry_run", ["true"])[0] or "true").lower() in {"1", "true", "yes", "on"}
            payload = self.server.service.resource_rebalance(workload=workload, apply=apply, dry_run=dry_run)
            self._write_response(payload, fmt)
            return
        if parsed.path == "/api/v1/input-control":
            mode = query.get("mode", ["focus"])[0]
            apply = (query.get("apply", ["false"])[0] or "false").lower() in {"1", "true", "yes", "on"}
            dry_run = (query.get("dry_run", ["true"])[0] or "true").lower() in {"1", "true", "yes", "on"}
            payload = self.server.service.generate_input_control_policy(mode=mode, apply=apply, dry_run=dry_run)
            self._write_response(payload, fmt)
            return
        if parsed.path == "/api/v1/network-control":
            mode = query.get("mode", ["balanced"])[0]
            apply = (query.get("apply", ["false"])[0] or "false").lower() in {"1", "true", "yes", "on"}
            dry_run = (query.get("dry_run", ["true"])[0] or "true").lower() in {"1", "true", "yes", "on"}
            payload = self.server.service.generate_network_stack_policy(mode=mode, apply=apply, dry_run=dry_run)
            self._write_response(payload, fmt)
            return
        if parsed.path == "/api/v1/time-control":
            mode = query.get("mode", ["focus"])[0]
            apply = (query.get("apply", ["false"])[0] or "false").lower() in {"1", "true", "yes", "on"}
            dry_run = (query.get("dry_run", ["true"])[0] or "true").lower() in {"1", "true", "yes", "on"}
            payload = self.server.service.generate_time_policy(mode=mode, apply=apply, dry_run=dry_run)
            self._write_response(payload, fmt)
            return
        self.send_error(404, "Unknown endpoint")

    def log_message(self, format: str, *args: object) -> None:  # noqa: A003
        return

    def _write_response(self, payload: dict[str, Any], fmt: str) -> None:
        if fmt == "yaml":
            body = to_yaml(payload).encode("utf-8")
            content_type = "application/yaml; charset=utf-8"
        else:
            body = json.dumps(payload, indent=2, sort_keys=True).encode("utf-8")
            content_type = "application/json; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _write_text_response(self, body_text: str) -> None:
        body = body_text.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def start_server(server: HardwareAPIServer) -> None:
    server.serve_forever(poll_interval=0.5)
