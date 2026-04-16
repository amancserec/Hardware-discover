from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass(slots=True)
class SecurityKey:
    name: str
    kind: str
    storage: str
    rotation_days: int
    backed_by_hardware: bool
    recovery_role: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "kind": self.kind,
            "storage": self.storage,
            "rotation_days": self.rotation_days,
            "backed_by_hardware": self.backed_by_hardware,
            "recovery_role": self.recovery_role,
        }


@dataclass(slots=True)
class SecureBootAction:
    name: str
    description: str
    enabled: bool
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "enabled": self.enabled,
            "details": self.details,
        }


@dataclass(slots=True)
class SecureBootPolicy:
    architecture: str
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    firmware: dict[str, Any] = field(default_factory=dict)
    cpu_security: dict[str, Any] = field(default_factory=dict)
    enforcement_level: str = "balanced"
    measured_boot: bool = False
    runtime_integrity: bool = False
    early_boot_detection: bool = False
    hardware_mitigation: list[str] = field(default_factory=list)
    actions: list[SecureBootAction] = field(default_factory=list)
    keys: list[SecurityKey] = field(default_factory=list)
    certificate_plan: dict[str, Any] = field(default_factory=dict)
    recovery: dict[str, Any] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "architecture": self.architecture,
            "created_at": self.created_at,
            "firmware": self.firmware,
            "cpu_security": self.cpu_security,
            "enforcement_level": self.enforcement_level,
            "measured_boot": self.measured_boot,
            "runtime_integrity": self.runtime_integrity,
            "early_boot_detection": self.early_boot_detection,
            "hardware_mitigation": self.hardware_mitigation,
            "actions": [action.to_dict() for action in self.actions],
            "keys": [key.to_dict() for key in self.keys],
            "certificate_plan": self.certificate_plan,
            "recovery": self.recovery,
            "warnings": self.warnings,
            "metadata": self.metadata,
        }

    def to_text(self) -> str:
        lines = [
            f"# Secure boot policy for {self.architecture}",
            f"# enforcement={self.enforcement_level}",
            f"# measured_boot={'enabled' if self.measured_boot else 'disabled'}",
            f"# runtime_integrity={'enabled' if self.runtime_integrity else 'disabled'}",
            f"# early_boot_detection={'enabled' if self.early_boot_detection else 'disabled'}",
            "",
            "[Hardware mitigations]",
        ]
        lines.extend(f"- {item}" for item in self.hardware_mitigation)
        lines.append("")
        lines.append("[Actions]")
        for action in self.actions:
            lines.append(f"- {action.name}: {'enabled' if action.enabled else 'disabled'}")
            lines.append(f"  {action.description}")
        lines.append("")
        lines.append("[Keys]")
        for key in self.keys:
            lines.append(
                f"- {key.name}: kind={key.kind}, storage={key.storage}, rotation={key.rotation_days}d, hardware_backed={key.backed_by_hardware}"
            )
        lines.append("")
        lines.append("[Recovery]")
        for key, value in self.recovery.items():
            lines.append(f"- {key}: {value}")
        if self.warnings:
            lines.append("")
            lines.append("[Warnings]")
            lines.extend(f"- {warning}" for warning in self.warnings)
        return "\n".join(lines).rstrip() + "\n"


class SecureBootPolicyGenerator:
    def __init__(self, snapshot: dict[str, Any]) -> None:
        self.snapshot = snapshot
        self.inventory = snapshot.get("inventory", {})
        self.cpu = self.inventory.get("cpu", {})
        self.memory = self.inventory.get("memory", {})
        self.storage = self.inventory.get("storage", {})
        self.network = self.inventory.get("network", {})
        self.sensors = self.inventory.get("sensors", {})
        self.firmware = self.inventory.get("firmware", {})

    def generate(self) -> SecureBootPolicy:
        architecture = self._architecture()
        cpu_security = self.cpu.get("security_features", {})
        measured_boot = bool(self.firmware.get("secure_boot") or self.firmware.get("tpm_present"))
        runtime_integrity = self._runtime_integrity_enabled(cpu_security, measured_boot)
        early_boot_detection = bool(self.firmware.get("secure_boot") or self.firmware.get("tpm_present"))
        enforcement_level = self._enforcement_level(cpu_security, measured_boot)
        actions = self._actions(architecture, cpu_security, measured_boot, runtime_integrity, early_boot_detection)
        keys = self._keys(measured_boot)
        certificate_plan = self._certificate_plan(keys, enforcement_level)
        recovery = self._recovery_plan(architecture)
        mitigation = self._mitigations(cpu_security, measured_boot)
        warnings = self._warnings(architecture, cpu_security, measured_boot)
        metadata = {
            "cpu_vendor": self.cpu.get("vendor"),
            "cpu_model": self.cpu.get("model"),
            "memory_mb": self._memory_mb(),
            "storage_hint": self.storage.get("scheduler_hint"),
            "firmware_mode": self.firmware.get("mode"),
            "secure_boot": self.firmware.get("secure_boot"),
            "tpm_present": self.firmware.get("tpm_present"),
            "security_features": cpu_security,
        }
        return SecureBootPolicy(
            architecture=architecture,
            firmware=self.firmware,
            cpu_security=cpu_security,
            enforcement_level=enforcement_level,
            measured_boot=measured_boot,
            runtime_integrity=runtime_integrity,
            early_boot_detection=early_boot_detection,
            hardware_mitigation=mitigation,
            actions=actions,
            keys=keys,
            certificate_plan=certificate_plan,
            recovery=recovery,
            warnings=warnings,
            metadata=metadata,
        )

    def _architecture(self) -> str:
        machine = str(self.snapshot.get("system", {}).get("architecture") or self.snapshot.get("system", {}).get("machine") or "x86_64").lower()
        if machine in {"aarch64", "arm64", "armv8", "armv8l"}:
            return "arm64"
        if machine.startswith("arm"):
            return "arm"
        if machine == "riscv64":
            return "riscv64"
        return "x86_64"

    def _enforcement_level(self, cpu_security: dict[str, Any], measured_boot: bool) -> str:
        score = 0
        if measured_boot:
            score += 2
        if cpu_security.get("sgx") or cpu_security.get("sev"):
            score += 2
        if cpu_security.get("smep") and cpu_security.get("smap"):
            score += 1
        if cpu_security.get("ibt") or cpu_security.get("shstk"):
            score += 1
        if self.firmware.get("secure_boot"):
            score += 2
        if self.firmware.get("tpm_present"):
            score += 1
        if score >= 6:
            return "strong"
        if score >= 3:
            return "balanced"
        return "compatibility"

    def _runtime_integrity_enabled(self, cpu_security: dict[str, Any], measured_boot: bool) -> bool:
        return bool(measured_boot and (cpu_security.get("smep") or cpu_security.get("smap") or cpu_security.get("ibt") or cpu_security.get("shstk")))

    def _actions(
        self,
        architecture: str,
        cpu_security: dict[str, Any],
        measured_boot: bool,
        runtime_integrity: bool,
        early_boot_detection: bool,
    ) -> list[SecureBootAction]:
        actions: list[SecureBootAction] = []
        actions.append(
            SecureBootAction(
                name="firmware-validation",
                description="Validate boot firmware signatures and PCR measurements before handing off to the OS.",
                enabled=measured_boot,
                details={"mode": self.firmware.get("mode"), "secure_boot": self.firmware.get("secure_boot")},
            )
        )
        actions.append(
            SecureBootAction(
                name="early-boot-malware-detection",
                description="Compare boot measurements against a baseline and flag unexpected firmware or kernel changes.",
                enabled=early_boot_detection,
                details={"tpm_present": self.firmware.get("tpm_present")},
            )
        )
        actions.append(
            SecureBootAction(
                name="runtime-integrity-monitoring",
                description="Enable runtime integrity checks for kernel text, modules, and critical security policies.",
                enabled=runtime_integrity,
                details={"cpu_security": cpu_security},
            )
        )
        actions.append(
            SecureBootAction(
                name="hardware-backed-key-storage",
                description="Store signing and recovery keys in TPM, secure element, or HSM when present.",
                enabled=bool(self.firmware.get("tpm_present")),
                details={"hardware_backed": bool(self.firmware.get("tpm_present"))},
            )
        )
        actions.append(
            SecureBootAction(
                name="hardware-encryption-acceleration",
                description="Prefer hardware AES or ARM crypto acceleration for boot-time verification and disk unlock paths.",
                enabled=bool(self.cpu.get("security_features", {}).get("aes_acceleration") or self.cpu.get("security_features", {}).get("arm_crypto")),
                details={"architecture": architecture},
            )
        )
        return actions

    def _keys(self, measured_boot: bool) -> list[SecurityKey]:
        hardware_backed = bool(self.firmware.get("tpm_present"))
        rotation_days = 30 if hardware_backed else 14
        if not measured_boot:
            rotation_days = 7
        return [
            SecurityKey(
                name="platform-signing",
                kind="rsa-3072",
                storage="tpm-sealed" if hardware_backed else "software-keystore",
                rotation_days=rotation_days,
                backed_by_hardware=hardware_backed,
                recovery_role="revocation",
            ),
            SecurityKey(
                name="boot-operator",
                kind="ed25519",
                storage="secure-element" if hardware_backed else "software-keystore",
                rotation_days=max(7, rotation_days // 2),
                backed_by_hardware=hardware_backed,
                recovery_role="emergency-unlock",
            ),
            SecurityKey(
                name="recovery",
                kind="p256",
                storage="offline-backup",
                rotation_days=365,
                backed_by_hardware=False,
                recovery_role="break-glass",
            ),
        ]

    def _certificate_plan(self, keys: list[SecurityKey], enforcement_level: str) -> dict[str, Any]:
        hardware_backed = any(key.backed_by_hardware for key in keys)
        rotation = min(key.rotation_days for key in keys if key.rotation_days > 0)
        return {
            "issuer": "hwdiscover-local-ca",
            "chain": ["platform-signing", "boot-operator", "recovery"],
            "renewal_days": rotation,
            "auto_generate": True,
            "hardware_backed": hardware_backed,
            "enforcement_level": enforcement_level,
            "certificate_transparency": hardware_backed,
        }

    def _recovery_plan(self, architecture: str) -> dict[str, Any]:
        return {
            "fallback_kernel": "/vmlinuz-linux-rescue",
            "fallback_initrd": "/initramfs-linux-rescue.img",
            "recovery_mode": "signed-rescue" if self.firmware.get("secure_boot") else "compatibility-rescue",
            "break_glass_entry": "hwdiscover-emergency",
            "architecture": architecture,
            "offline_recovery": True,
        }

    def _mitigations(self, cpu_security: dict[str, Any], measured_boot: bool) -> list[str]:
        mitigations: list[str] = []
        if cpu_security.get("smep"):
            mitigations.append("SMEP")
        if cpu_security.get("smap"):
            mitigations.append("SMAP")
        if cpu_security.get("ibt"):
            mitigations.append("Intel CET IBT")
        if cpu_security.get("shstk"):
            mitigations.append("Shadow Stack")
        if cpu_security.get("sgx"):
            mitigations.append("SGX enclave validation")
        if cpu_security.get("sev"):
            mitigations.append("SEV memory encryption")
        if measured_boot:
            mitigations.append("TPM PCR sealing")
        if self.firmware.get("secure_boot"):
            mitigations.append("Secure Boot signature enforcement")
        return mitigations

    def _warnings(self, architecture: str, cpu_security: dict[str, Any], measured_boot: bool) -> list[str]:
        warnings: list[str] = []
        if not measured_boot:
            warnings.append("Measured boot is unavailable; policy degrades to compatibility mode.")
        if architecture == "riscv64":
            warnings.append("RISC-V secure boot support depends heavily on board firmware and may be partial.")
        if not cpu_security.get("aes_acceleration") and not cpu_security.get("arm_crypto"):
            warnings.append("Hardware encryption acceleration was not detected; verification may be slower.")
        if not self.firmware.get("tpm_present"):
            warnings.append("No TPM or secure element was detected; hardware-backed key storage is limited.")
        return warnings

    def _memory_mb(self) -> int:
        try:
            return int(float(self.memory.get("total_mb") or 0.0))
        except (TypeError, ValueError):
            return 0


def secure_boot_policy_to_json(policy: SecureBootPolicy) -> str:
    import json

    return json.dumps(policy.to_dict(), indent=2, sort_keys=True)
