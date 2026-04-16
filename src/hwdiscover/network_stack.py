from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import math
import shlex
import subprocess
from typing import Any

from .database import HardwareDatabase
from .utils import command_exists, run_command


@dataclass(slots=True)
class NetworkInterfaceProfile:
    interface_name: str
    connection_type: str
    driver: str = ""
    state: str = "unknown"
    mac_address: str = ""
    link_speed_mbps: float = 0.0
    queue_count: int = 0
    wireless: bool = False
    mobile: bool = False
    rdma_capable: bool = False
    crypto_acceleration: bool = False
    offloads: dict[str, Any] = field(default_factory=dict)
    channels: dict[str, Any] = field(default_factory=dict)
    coalescing: dict[str, Any] = field(default_factory=dict)
    latency_class: str = "balanced"
    bandwidth_budget_mbps: float = 0.0
    interrupt_moderation_usecs: int = 0
    buffer_target_kb: int = 0
    protocol_preference: list[str] = field(default_factory=list)
    fallback_strategy: str = "software"
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "interface_name": self.interface_name,
            "connection_type": self.connection_type,
            "driver": self.driver,
            "state": self.state,
            "mac_address": self.mac_address,
            "link_speed_mbps": self.link_speed_mbps,
            "queue_count": self.queue_count,
            "wireless": self.wireless,
            "mobile": self.mobile,
            "rdma_capable": self.rdma_capable,
            "crypto_acceleration": self.crypto_acceleration,
            "offloads": self.offloads,
            "channels": self.channels,
            "coalescing": self.coalescing,
            "latency_class": self.latency_class,
            "bandwidth_budget_mbps": self.bandwidth_budget_mbps,
            "interrupt_moderation_usecs": self.interrupt_moderation_usecs,
            "buffer_target_kb": self.buffer_target_kb,
            "protocol_preference": self.protocol_preference,
            "fallback_strategy": self.fallback_strategy,
            "notes": self.notes,
        }


@dataclass(slots=True)
class NetworkAction:
    name: str
    target_interface: str
    strategy: str
    description: str
    command: str | None = None
    applied: bool = False
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "target_interface": self.target_interface,
            "strategy": self.strategy,
            "description": self.description,
            "command": self.command,
            "applied": self.applied,
            "details": self.details,
        }


@dataclass(slots=True)
class NetworkPolicy:
    mode: str
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    policy_name: str = "hardware-optimized-network-stack"
    primary_interface: dict[str, Any] = field(default_factory=dict)
    interface_profiles: list[NetworkInterfaceProfile] = field(default_factory=list)
    acceleration: dict[str, Any] = field(default_factory=dict)
    qos: dict[str, Any] = field(default_factory=dict)
    resource_allocation: dict[str, Any] = field(default_factory=dict)
    fallback: dict[str, Any] = field(default_factory=dict)
    learning: dict[str, Any] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    adaptation: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "created_at": self.created_at,
            "policy_name": self.policy_name,
            "primary_interface": self.primary_interface,
            "interface_profiles": [profile.to_dict() for profile in self.interface_profiles],
            "acceleration": self.acceleration,
            "qos": self.qos,
            "resource_allocation": self.resource_allocation,
            "fallback": self.fallback,
            "learning": self.learning,
            "warnings": self.warnings,
            "adaptation": self.adaptation,
            "text": self.to_text(),
        }

    def to_text(self) -> str:
        lines = [
            f"# Network policy: {self.policy_name}",
            f"# mode={self.mode}",
            "",
            "[Primary interface]",
        ]
        for key, value in self.primary_interface.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Interface profiles]")
        for profile in self.interface_profiles:
            lines.append(
                f"- {profile.interface_name} ({profile.connection_type}): speed={profile.link_speed_mbps} Mbps, queues={profile.queue_count}, latency={profile.latency_class}"
            )
        lines.append("")
        lines.append("[Acceleration]")
        for key, value in self.acceleration.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[QoS]")
        for key, value in self.qos.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Resource allocation]")
        for key, value in self.resource_allocation.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Fallback]")
        for key, value in self.fallback.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Learning]")
        for key, value in self.learning.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        lines.append("[Adaptation]")
        for key, value in self.adaptation.items():
            lines.append(f"- {key}: {value}")
        if self.warnings:
            lines.append("")
            lines.append("[Warnings]")
            lines.extend(f"- {warning}" for warning in self.warnings)
        return "\n".join(lines).rstrip() + "\n"


@dataclass(slots=True)
class NetworkDecision:
    policy: NetworkPolicy
    applied: bool
    dry_run: bool
    actions: list[NetworkAction] = field(default_factory=list)
    learning: dict[str, Any] = field(default_factory=dict)
    network_summary: dict[str, Any] = field(default_factory=dict)
    events: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "policy": self.policy.to_dict(),
            "applied": self.applied,
            "dry_run": self.dry_run,
            "actions": [action.to_dict() for action in self.actions],
            "learning": self.learning,
            "network_summary": self.network_summary,
            "events": self.events,
        }


class NetworkStackEngine:
    def __init__(self, database: HardwareDatabase | None, apply_changes: bool = False, dry_run: bool = True) -> None:
        self.database = database
        self.apply_changes = apply_changes
        self.dry_run = dry_run
        self._last_fingerprint: str | None = None

    @classmethod
    def generate_from_snapshot(cls, snapshot: dict[str, Any], mode: str = "balanced") -> NetworkDecision:
        engine = cls(database=None, apply_changes=False, dry_run=True)
        return engine.decide(snapshot, mode=mode)

    def decide(self, snapshot: dict[str, Any], mode: str = "balanced") -> NetworkDecision:
        inventory = snapshot.get("inventory", {})
        cpu = inventory.get("cpu", {})
        gpu = inventory.get("gpu", {})
        network = inventory.get("network", {})
        sensors = inventory.get("sensors", {})
        firmware = inventory.get("firmware", {})
        profiles = [self._profile_interface(iface, cpu, gpu, sensors, firmware, network, mode) for iface in network.get("interfaces", [])]
        primary = self._select_primary_interface(profiles, mode, network)
        policy = self._build_policy(mode, profiles, primary, inventory, network, cpu, gpu, sensors, firmware)
        network_summary = self._network_summary(profiles, primary, network)
        actions = self._build_actions(policy, profiles, primary, inventory, network)
        learning = policy.learning
        events = self._events(snapshot, primary, network)

        fingerprint = str(snapshot.get("fingerprint") or "")
        if self._last_fingerprint and fingerprint and fingerprint != self._last_fingerprint:
            events.append("hardware-change-detected")
            policy.warnings.append("Hardware fingerprint changed; network policy was re-evaluated.")
        if fingerprint:
            self._last_fingerprint = fingerprint

        applied = False
        if self.apply_changes:
            actions = self._apply_actions(actions)
            applied = any(action.applied for action in actions)

        decision = NetworkDecision(
            policy=policy,
            applied=applied,
            dry_run=self.dry_run,
            actions=actions,
            learning=learning,
            network_summary=network_summary,
            events=events,
        )
        self._persist(decision)
        return decision

    def _profile_interface(
        self,
        iface: dict[str, Any],
        cpu: dict[str, Any],
        gpu: dict[str, Any],
        sensors: dict[str, Any],
        firmware: dict[str, Any],
        network: dict[str, Any],
        mode: str,
    ) -> NetworkInterfaceProfile:
        name = str(iface.get("name") or "unknown")
        speed_mbps = self._as_float(iface.get("speed_mbps")) or 0.0
        queue_count = int((iface.get("queue_count") or {}).get("combined") or 0)
        wireless = bool(iface.get("wireless"))
        mobile = self._is_mobile(name, iface)
        rdma_capable = bool(iface.get("rdma_capable")) or self._has_rdma(network)
        crypto_acceleration = self._crypto_acceleration(cpu)
        connection_type = self._connection_type(name, iface, wireless, mobile)
        latency_class = self._latency_class(connection_type, speed_mbps, mode)
        offloads = dict(iface.get("offloads") or {})
        channels = dict(iface.get("channels") or {})
        coalescing = dict(iface.get("coalescing") or {})
        bandwidth_budget_mbps = self._bandwidth_budget(speed_mbps, connection_type, mode)
        interrupt_moderation_usecs = self._interrupt_moderation(speed_mbps, connection_type, mode, wireless, mobile)
        buffer_target_kb = self._buffer_target(speed_mbps, connection_type, mode, sensors)
        protocol_preference = self._protocol_preference(connection_type, crypto_acceleration, rdma_capable, gpu, firmware, mode)
        fallback_strategy = self._fallback_strategy(connection_type, wireless, mobile, rdma_capable)
        notes = self._notes(connection_type, wireless, mobile, rdma_capable, gpu, firmware, mode)
        return NetworkInterfaceProfile(
            interface_name=name,
            connection_type=connection_type,
            driver=str(iface.get("driver") or ""),
            state=str(iface.get("state") or "unknown"),
            mac_address=str(iface.get("mac") or ""),
            link_speed_mbps=speed_mbps,
            queue_count=queue_count,
            wireless=wireless,
            mobile=mobile,
            rdma_capable=rdma_capable,
            crypto_acceleration=crypto_acceleration,
            offloads=offloads,
            channels=channels,
            coalescing=coalescing,
            latency_class=latency_class,
            bandwidth_budget_mbps=bandwidth_budget_mbps,
            interrupt_moderation_usecs=interrupt_moderation_usecs,
            buffer_target_kb=buffer_target_kb,
            protocol_preference=protocol_preference,
            fallback_strategy=fallback_strategy,
            notes=notes,
        )

    def _build_policy(
        self,
        mode: str,
        profiles: list[NetworkInterfaceProfile],
        primary: NetworkInterfaceProfile,
        inventory: dict[str, Any],
        network: dict[str, Any],
        cpu: dict[str, Any],
        gpu: dict[str, Any],
        sensors: dict[str, Any],
        firmware: dict[str, Any],
    ) -> NetworkPolicy:
        battery = self._battery_summary(sensors)
        multi_monitor = len(inventory.get("peripherals", {}).get("displays", []) or [])
        acceleration = {
            "gpu_packet_processing": self._gpu_packet_processing(gpu, profiles, mode),
            "crypto_offload": self._crypto_acceleration(cpu),
            "tcp_ip_offload_engine": any(profile.offloads for profile in profiles),
            "rdma_support": any(profile.rdma_capable for profile in profiles) or bool(network.get("rdma_devices")),
        }
        qos = {
            "link_speed_mbps": primary.link_speed_mbps,
            "bandwidth_budget_mbps": primary.bandwidth_budget_mbps,
            "latency_class": primary.latency_class,
            "wireless_optimizations": primary.wireless,
            "mobile_data_conservation": primary.mobile or battery.get("on_battery", False),
            "priority": self._qos_priority(mode, primary, battery),
        }
        resource_allocation = {
            "buffer_target_kb": primary.buffer_target_kb,
            "connection_limit": self._connection_limit(primary, inventory, mode),
            "preferred_protocols": primary.protocol_preference,
            "interrupt_moderation_usecs": primary.interrupt_moderation_usecs,
            "queue_count": primary.queue_count,
            "multi_interface_weight": self._interface_weights(profiles),
        }
        fallback = {
            "software_path": network.get("preferred_software_fallback", "tcp_cubic"),
            "degraded_mode": primary.fallback_strategy,
            "limited_hardware": not any(profile.offloads for profile in profiles) or primary.link_speed_mbps <= 0,
        }
        warnings = self._warnings(profiles, primary, battery, firmware, network)
        adaptation = {
            "mode": mode,
            "wireless_count": sum(1 for profile in profiles if profile.wireless),
            "active_interfaces": network.get("active_interfaces", []),
            "rdma_devices": network.get("rdma_devices", []),
            "mobile_interfaces": network.get("mobile_interfaces", []),
            "display_count": multi_monitor,
            "power_source": battery.get("power_source", "unknown"),
        }
        return NetworkPolicy(
            mode=mode,
            primary_interface=primary.to_dict(),
            interface_profiles=profiles,
            acceleration=acceleration,
            qos=qos,
            resource_allocation=resource_allocation,
            fallback=fallback,
            learning=self._learning_summary(mode, profiles, primary),
            warnings=warnings,
            adaptation=adaptation,
        )

    def _build_actions(
        self,
        policy: NetworkPolicy,
        profiles: list[NetworkInterfaceProfile],
        primary: NetworkInterfaceProfile,
        inventory: dict[str, Any],
        network: dict[str, Any],
    ) -> list[NetworkAction]:
        actions: list[NetworkAction] = []
        if primary.interface_name and primary.offloads:
            offload_command = self._ethtool_offload_command(primary)
            if offload_command:
                actions.append(
                    NetworkAction(
                        name="enable_offloads",
                        target_interface=primary.interface_name,
                        strategy="hardware-offload",
                        description="Enable supported NIC offloads such as GRO, GSO, TSO, checksum, and VLAN acceleration.",
                        command=offload_command,
                        details={"offloads": primary.offloads},
                    )
                )
        if primary.queue_count > 1:
            queue_command = self._ethtool_queue_command(primary)
            if queue_command:
                actions.append(
                    NetworkAction(
                        name="resize_queues",
                        target_interface=primary.interface_name,
                        strategy="queue-sizing",
                        description="Resize combined queues to match hardware capacity and scheduling mode.",
                        command=queue_command,
                        details={"queue_count": primary.queue_count},
                    )
                )
        if primary.interrupt_moderation_usecs > 0:
            moderation_command = self._ethtool_moderation_command(primary)
            if moderation_command:
                actions.append(
                    NetworkAction(
                        name="tune_interrupt_moderation",
                        target_interface=primary.interface_name,
                        strategy="interrupt-moderation",
                        description="Adjust NIC interrupt coalescing to trade latency for throughput based on hardware.",
                        command=moderation_command,
                        details={"usecs": primary.interrupt_moderation_usecs},
                    )
                )
        if primary.wireless and command_exists("iw"):
            power_save = "on" if policy.qos.get("mobile_data_conservation") else "off"
            actions.append(
                NetworkAction(
                    name="wireless_power_management",
                    target_interface=primary.interface_name,
                    strategy="wireless-optimization",
                    description="Set Wi-Fi power save mode according to the current workload and power source.",
                    command=f"iw dev {primary.interface_name} set power_save {power_save}",
                    details={"power_save": power_save},
                )
            )
        if primary.rdma_capable:
            actions.append(
                NetworkAction(
                    name="rdma_priority_path",
                    target_interface=primary.interface_name,
                    strategy="rdma-adaptive-routing",
                    description="Prefer RDMA-capable paths for low-latency transfers and large buffer workloads.",
                    details={"rdma_devices": network.get("rdma_devices", [])},
                )
            )
        if policy.acceleration.get("gpu_packet_processing"):
            actions.append(
                NetworkAction(
                    name="gpu_packet_processing",
                    target_interface=primary.interface_name,
                    strategy="gpu-accelerated-packet-processing",
                    description="Use GPU-assisted packet inspection or bulk processing when a compatible accelerator is present.",
                    details={"gpu_candidates": policy.acceleration.get("gpu_packet_processing")},
                )
            )
        if not actions:
            actions.append(
                NetworkAction(
                    name="advisory_only",
                    target_interface=primary.interface_name or "system",
                    strategy="software-fallback",
                    description="No hardware tuning surface was exposed; retain software-managed networking only.",
                    details={"fallback": policy.fallback.get("software_path", "tcp_cubic")},
                )
            )
        return actions

    def _apply_actions(self, actions: list[NetworkAction]) -> list[NetworkAction]:
        for action in actions:
            if self.dry_run:
                action.applied = False
                action.details["result"] = "dry-run"
                continue
            if action.command and self._run_command(action.command):
                action.applied = True
                action.details["result"] = "command-executed"
                continue
            action.applied = False
            action.details["result"] = "unapplied"
        return actions

    def _persist(self, decision: NetworkDecision) -> None:
        if self.database is None:
            return
        payload = decision.to_dict()
        self.database.save_optimization_profile(f"network:{decision.policy.mode}", payload)
        self.database.append_history("network_policy", payload)

    def _learning_summary(self, mode: str, profiles: list[NetworkInterfaceProfile], primary: NetworkInterfaceProfile) -> dict[str, Any]:
        if self.database is None:
            return {
                "samples": 0,
                "primary_interface": primary.interface_name,
                "interface_count": len(profiles),
                "stability_bias": 0.7,
            }
        history = self.database.history(limit=120)
        related = [entry for entry in history if entry.get("kind") == "network_policy"]
        matching = [entry for entry in related if entry.get("payload", {}).get("policy", {}).get("mode") == mode]
        by_interface: dict[str, int] = {}
        for entry in matching:
            name = entry.get("payload", {}).get("policy", {}).get("primary_interface", {}).get("interface_name")
            if name:
                by_interface[name] = by_interface.get(name, 0) + 1
        return {
            "samples": len(matching),
            "primary_interface": primary.interface_name,
            "selection_counts": by_interface,
            "stability_bias": round(min(0.95, 0.6 + (max(by_interface.values()) / max(1, len(matching) * 2)) if by_interface else 0.7), 3),
        }

    def _network_summary(
        self,
        profiles: list[NetworkInterfaceProfile],
        primary: NetworkInterfaceProfile,
        network: dict[str, Any],
    ) -> dict[str, Any]:
        return {
            "interface_count": len(profiles),
            "active_interfaces": network.get("active_interfaces", []),
            "primary_interface": primary.interface_name,
            "rdma_devices": network.get("rdma_devices", []),
            "wireless_interfaces": [profile.interface_name for profile in profiles if profile.wireless],
            "mobile_interfaces": network.get("mobile_interfaces", []),
        }

    def _events(self, snapshot: dict[str, Any], primary: NetworkInterfaceProfile, network: dict[str, Any]) -> list[str]:
        events: list[str] = []
        if primary.wireless:
            events.append("wireless-optimized")
        if primary.mobile:
            events.append("mobile-data-conservation")
        if network.get("rdma_devices"):
            events.append("rdma-capable")
        if primary.link_speed_mbps >= 10000:
            events.append("high-bandwidth-link")
        return events

    def _warnings(
        self,
        profiles: list[NetworkInterfaceProfile],
        primary: NetworkInterfaceProfile,
        battery: dict[str, Any],
        firmware: dict[str, Any],
        network: dict[str, Any],
    ) -> list[str]:
        warnings: list[str] = []
        if not profiles:
            warnings.append("No network interfaces were detected; policy will remain advisory only.")
        if primary.connection_type == "wireless" and battery.get("on_battery"):
            warnings.append("Wireless and battery power are both active; conserve bandwidth and keep queue sizes modest.")
        if primary.connection_type == "mobile":
            warnings.append("Mobile data interfaces should prefer conservative buffers and reduced background sync.")
        if not any(profile.offloads for profile in profiles):
            warnings.append("NIC offload capabilities were not detected; software processing will carry the load.")
        if not network.get("rdma_devices"):
            warnings.append("No RDMA device was detected; low-latency transport will rely on TCP/IP tuning.")
        if firmware.get("mode") == "bios":
            warnings.append("Legacy firmware mode detected; keep network boot and offload settings conservative.")
        return warnings

    def _ethtool_offload_command(self, profile: NetworkInterfaceProfile) -> str | None:
        if not command_exists("ethtool"):
            return None
        requested = []
        for feature in ("gro", "gso", "tso", "sg", "rx", "tx", "rxvlan", "txvlan", "rxhash"):
            if feature in profile.offloads:
                state = profile.offloads.get(feature)
                if state == "on" or state == "off":
                    continue
                requested.append(f"{feature} on")
        if not requested:
            return None
        return f"ethtool -K {profile.interface_name} {' '.join(requested)}"

    def _ethtool_queue_command(self, profile: NetworkInterfaceProfile) -> str | None:
        if not command_exists("ethtool") or profile.queue_count <= 1:
            return None
        combined = max(1, min(profile.queue_count, self._queue_target(profile)))
        return f"ethtool -L {profile.interface_name} combined {combined}"

    def _ethtool_moderation_command(self, profile: NetworkInterfaceProfile) -> str | None:
        if not command_exists("ethtool"):
            return None
        usecs = max(0, profile.interrupt_moderation_usecs)
        return f"ethtool -C {profile.interface_name} rx-usecs {usecs} tx-usecs {usecs}"

    def _run_command(self, command: str) -> bool:
        argv = shlex.split(command)
        if not argv or not command_exists(argv[0]):
            return False
        try:
            completed = subprocess.run(argv, check=False, capture_output=True, text=True, timeout=15.0)
        except (OSError, subprocess.TimeoutExpired):
            return False
        return completed.returncode == 0

    def _select_primary_interface(
        self,
        profiles: list[NetworkInterfaceProfile],
        mode: str,
        network: dict[str, Any],
    ) -> NetworkInterfaceProfile:
        if not profiles:
            return NetworkInterfaceProfile(interface_name="lo", connection_type="loopback")
        best_profile = profiles[0]
        best_score = float("-inf")
        for profile in profiles:
            score = profile.link_speed_mbps / 100.0
            score += profile.queue_count * 2.5
            score += 10.0 if profile.state == "up" else 0.0
            score += 8.0 if profile.connection_type == "wired" else 0.0
            score += 4.0 if profile.connection_type == "rdma" else 0.0
            score -= 3.0 if profile.wireless else 0.0
            score -= 6.0 if profile.mobile else 0.0
            score -= profile.interrupt_moderation_usecs / 20.0
            if mode in {"latency", "gaming", "server"}:
                score += max(0.0, 40.0 - profile.interrupt_moderation_usecs / 2.0)
            if mode in {"battery", "mobile"}:
                score -= profile.link_speed_mbps / 5000.0 if profile.wireless else 0.0
            if mode in {"throughput", "compute"}:
                score += profile.bandwidth_budget_mbps / 100.0
            if mode in {"wifi", "battery"} and profile.wireless:
                score += 5.0
            if mode in {"mobile"} and profile.mobile:
                score += 10.0
            if profile.interface_name in network.get("active_interfaces", []):
                score += 4.0
            if score > best_score:
                best_score = score
                best_profile = profile
        return best_profile

    def _connection_type(self, name: str, iface: dict[str, Any], wireless: bool, mobile: bool) -> str:
        lower = name.lower()
        if lower == "lo":
            return "loopback"
        if mobile or any(token in lower for token in ("wwan", "rmnet", "cell", "lte", "5g", "4g")):
            return "mobile"
        if wireless:
            return "wireless"
        if str(iface.get("type") or "").strip() == "32":
            return "wireless"
        if str(iface.get("type") or "").strip() == "773":
            return "rdma"
        return "wired"

    def _latency_class(self, connection_type: str, speed_mbps: float, mode: str) -> str:
        if connection_type in {"loopback", "rdma"}:
            return "ultra-low"
        if mode in {"latency", "gaming", "server"}:
            return "low"
        if connection_type in {"wireless", "mobile"}:
            return "balanced"
        if speed_mbps >= 10000:
            return "low"
        return "balanced"

    def _bandwidth_budget(self, speed_mbps: float, connection_type: str, mode: str) -> float:
        if speed_mbps <= 0:
            speed_mbps = 1000.0 if connection_type == "wired" else 150.0
        multiplier = 0.85
        if mode in {"throughput", "compute"}:
            multiplier = 0.95
        elif mode in {"battery", "mobile"}:
            multiplier = 0.6
        elif connection_type in {"wireless", "mobile"}:
            multiplier = 0.7
        return round(speed_mbps * multiplier, 2)

    def _interrupt_moderation(self, speed_mbps: float, connection_type: str, mode: str, wireless: bool, mobile: bool) -> int:
        if connection_type in {"loopback", "rdma"}:
            return 0
        if mode in {"latency", "gaming", "server"}:
            return 8 if speed_mbps >= 1000 else 12
        if wireless or mobile:
            return 30 if mode in {"battery", "mobile"} else 20
        if speed_mbps >= 10000:
            return 16
        if speed_mbps >= 1000:
            return 24
        return 40

    def _buffer_target(self, speed_mbps: float, connection_type: str, mode: str, sensors: dict[str, Any]) -> int:
        base = 512
        if speed_mbps >= 10000:
            base = 2048
        elif speed_mbps >= 1000:
            base = 1024
        elif connection_type in {"wireless", "mobile"}:
            base = 384
        if mode in {"battery", "mobile"}:
            base = max(256, int(base * 0.8))
        if self._battery_summary(sensors).get("on_battery"):
            base = max(256, int(base * 0.85))
        return base

    def _protocol_preference(
        self,
        connection_type: str,
        crypto_acceleration: bool,
        rdma_capable: bool,
        gpu: dict[str, Any],
        firmware: dict[str, Any],
        mode: str,
    ) -> list[str]:
        protocols: list[str] = []
        if rdma_capable:
            protocols.append("rdma")
        if crypto_acceleration:
            protocols.extend(["tcp_bbr", "quic"])
        else:
            protocols.append("tcp_cubic")
        if connection_type in {"wireless", "mobile"}:
            protocols.insert(0, "quic")
        if mode in {"battery", "mobile"}:
            protocols.append("tcp_low_power")
        if gpu.get("adapters"):
            protocols.append("gpu-assisted-inspection")
        if firmware.get("secure_boot"):
            protocols.append("measured-control-plane")
        return self._unique(protocols)

    def _fallback_strategy(self, connection_type: str, wireless: bool, mobile: bool, rdma_capable: bool) -> str:
        if rdma_capable:
            return "rdma-first"
        if mobile:
            return "mobile-conservative"
        if wireless:
            return "wireless-conservative"
        if connection_type == "loopback":
            return "loopback-local"
        return "tcp-cubic"

    def _notes(
        self,
        connection_type: str,
        wireless: bool,
        mobile: bool,
        rdma_capable: bool,
        gpu: dict[str, Any],
        firmware: dict[str, Any],
        mode: str,
    ) -> list[str]:
        notes: list[str] = []
        if rdma_capable:
            notes.append("RDMA-capable hardware detected; use low-latency transport paths when available.")
        if wireless:
            notes.append("Wireless link detected; preserve airtime with moderate queue and interrupt settings.")
        if mobile:
            notes.append("Mobile network detected; favor aggressive data conservation and fewer background transfers.")
        if gpu.get("adapters"):
            notes.append("GPU-assisted packet processing is a candidate for bulk inspection workloads.")
        if firmware.get("mode") == "uefi":
            notes.append("UEFI firmware detected; boot-time network recovery options can use richer drivers.")
        if mode in {"battery", "mobile"}:
            notes.append("Power-sensitive mode selected; background sync and buffering should stay conservative.")
        if connection_type == "loopback":
            notes.append("Loopback traffic should use minimal offload overhead and local-fast-path tuning.")
        return notes

    def _qos_priority(self, mode: str, primary: NetworkInterfaceProfile, battery: dict[str, Any]) -> str:
        if mode in {"latency", "gaming", "server"} or primary.connection_type in {"rdma", "loopback"}:
            return "latency"
        if mode in {"battery", "mobile"} or battery.get("on_battery"):
            return "power-save"
        if primary.link_speed_mbps >= 10000:
            return "throughput"
        return "balanced"

    def _connection_limit(self, primary: NetworkInterfaceProfile, inventory: dict[str, Any], mode: str) -> int:
        cpu_cores = int(inventory.get("cpu", {}).get("logical_cores") or 0)
        base = max(128, cpu_cores * 256)
        if primary.link_speed_mbps >= 10000:
            base = max(base, 8192)
        elif primary.link_speed_mbps >= 1000:
            base = max(base, 4096)
        elif primary.wireless or primary.mobile:
            base = min(base, 2048)
        if mode in {"battery", "mobile"}:
            base = max(256, int(base * 0.75))
        return base

    def _interface_weights(self, profiles: list[NetworkInterfaceProfile]) -> dict[str, float]:
        weights: dict[str, float] = {}
        total = 0.0
        scores: dict[str, float] = {}
        for profile in profiles:
            score = max(1.0, profile.link_speed_mbps / 100.0) + profile.queue_count + (2.0 if profile.offloads else 0.0)
            if profile.mobile:
                score *= 0.6
            elif profile.wireless:
                score *= 0.8
            scores[profile.interface_name] = score
            total += score
        if total <= 0:
            return {profile.interface_name: 1.0 / max(1, len(profiles)) for profile in profiles}
        for name, score in scores.items():
            weights[name] = round(score / total, 4)
        return weights

    def _gpu_packet_processing(self, gpu: dict[str, Any], profiles: list[NetworkInterfaceProfile], mode: str) -> dict[str, Any]:
        adapters = gpu.get("adapters", []) or []
        high_throughput = any(profile.link_speed_mbps >= 10000 for profile in profiles)
        return {
            "supported": bool(adapters) and high_throughput,
            "adapters": [adapter.get("name") or adapter.get("pci") or adapter.get("bus_id") for adapter in adapters],
            "mode": mode,
            "notes": ["GPU packet processing is a candidate for bulk inspection or telemetry workloads."] if adapters and high_throughput else [],
        }

    def _crypto_acceleration(self, cpu: dict[str, Any]) -> bool:
        features = cpu.get("security_features", {}) or {}
        return bool(features.get("aes_acceleration") or features.get("arm_crypto"))

    def _battery_summary(self, sensors: dict[str, Any]) -> dict[str, Any]:
        power_supplies = sensors.get("power_supplies", []) or []
        battery_entries = [entry for entry in power_supplies if str(entry.get("type", "")).lower() == "battery"]
        ac_entries = [entry for entry in power_supplies if str(entry.get("type", "")).lower() in {"mains", "usb", "ups"}]
        battery = battery_entries[0] if battery_entries else {}
        on_battery = bool(battery_entries) and not any(str(entry.get("online", "")).strip() == "1" for entry in ac_entries)
        return {
            "present": bool(battery_entries),
            "on_battery": on_battery,
            "power_source": "battery" if on_battery else ("ac" if ac_entries else "unknown"),
        }

    def _queue_target(self, profile: NetworkInterfaceProfile) -> int:
        if profile.link_speed_mbps >= 10000:
            return max(4, profile.queue_count)
        if profile.link_speed_mbps >= 1000:
            return max(2, profile.queue_count)
        return max(1, min(profile.queue_count, 2))

    def _has_rdma(self, inventory_network: dict[str, Any]) -> bool:
        return bool(inventory_network.get("rdma_devices"))

    def _is_mobile(self, name: str, iface: dict[str, Any]) -> bool:
        lower = name.lower()
        return bool(iface.get("mobile_hint")) or any(token in lower for token in ("wwan", "rmnet", "cell", "lte", "5g", "4g"))

    def _as_float(self, value: Any) -> float | None:
        if value in {None, ""}:
            return None
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    def _unique(self, values: list[str]) -> list[str]:
        seen: set[str] = set()
        ordered: list[str] = []
        for value in values:
            if value and value not in seen:
                seen.add(value)
                ordered.append(value)
        return ordered


def generate_network_stack_policy(snapshot: dict[str, Any], mode: str = "balanced") -> dict[str, Any]:
    return NetworkStackEngine.generate_from_snapshot(snapshot, mode=mode).to_dict()
