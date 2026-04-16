from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class BootEntry:
    title: str
    kernel: str
    initrd: str
    options: str
    profile: str

    def to_grub_stanza(self) -> str:
        return "\n".join(
            [
                f"menuentry '{self.title}' {{",
                f"    linux {self.kernel} {self.options}",
                f"    initrd {self.initrd}",
                "}",
            ]
        )

    def to_systemd_boot_stanza(self) -> str:
        return "\n".join(
            [
                f"title   {self.title}",
                f"linux   {self.kernel}",
                f"initrd  {self.initrd}",
                f"options {self.options}",
            ]
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "kernel": self.kernel,
            "initrd": self.initrd,
            "options": self.options,
            "profile": self.profile,
        }


@dataclass(slots=True)
class BootloaderConfigResult:
    architecture: str
    firmware: dict[str, Any]
    entries: list[BootEntry] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "architecture": self.architecture,
            "firmware": self.firmware,
            "warnings": self.warnings,
            "entries": [entry.to_dict() for entry in self.entries],
            "metadata": self.metadata,
            "grub_cfg": self.to_grub_cfg(),
            "systemd_boot_entries": self.to_systemd_boot_entries(),
        }

    def to_grub_cfg(self) -> str:
        lines = [
            "# Generated hardware-aware GRUB configuration",
            f"# architecture: {self.architecture}",
            f"# firmware_mode: {self.firmware.get('mode', 'unknown')}",
            "",
            "set default=0",
            "set timeout=3",
            "",
        ]
        for entry in self.entries:
            lines.append(entry.to_grub_stanza())
            lines.append("")
        if self.warnings:
            lines.append("# Warnings")
            for warning in self.warnings:
                lines.append(f"# - {warning}")
        return "\n".join(lines).rstrip() + "\n"

    def to_systemd_boot_entries(self) -> dict[str, str]:
        result: dict[str, str] = {}
        for index, entry in enumerate(self.entries):
            slug = entry.profile.replace(" ", "-")
            result[f"{index:02d}-hwdiscover-{slug}.conf"] = entry.to_systemd_boot_stanza() + "\n"
        return result


class BootloaderConfigGenerator:
    def __init__(self, snapshot: dict[str, Any]) -> None:
        self.snapshot = snapshot
        self.inventory = snapshot.get("inventory", {})
        self.cpu = self.inventory.get("cpu", {})
        self.memory = self.inventory.get("memory", {})
        self.storage = self.inventory.get("storage", {})
        self.gpu = self.inventory.get("gpu", {})
        self.sensors = self.inventory.get("sensors", {})
        self.firmware = self.inventory.get("firmware", {})

    def generate(self) -> BootloaderConfigResult:
        arch = self._arch()
        firmware = self._firmware_capabilities()
        entries = [
            self._entry_for_profile("performance", arch, firmware),
            self._entry_for_profile("power-save", arch, firmware),
            self._entry_for_profile("compatibility", arch, firmware),
            self._entry_for_profile("emergency", arch, firmware),
        ]
        warnings = self._warnings(arch, firmware)
        metadata = {
            "cpu": {
                "vendor": self.cpu.get("vendor"),
                "model": self.cpu.get("model"),
                "logical_cores": self.cpu.get("logical_cores"),
                "flags": self.cpu.get("flags", []),
            },
            "memory_mb": self._memory_total_mb(),
            "storage_types": sorted(self._storage_types()),
            "gpu_present": bool(self.gpu.get("adapters")),
            "profiles": [entry.profile for entry in entries],
        }
        return BootloaderConfigResult(
            architecture=arch,
            firmware=firmware,
            entries=entries,
            warnings=warnings,
            metadata=metadata,
        )

    def _entry_for_profile(self, profile: str, arch: str, firmware: dict[str, Any]) -> BootEntry:
        options = self._base_options(arch)
        options.extend(self._microcode_options())
        options.extend(self._memory_options(profile))
        options.extend(self._storage_options())
        options.extend(self._graphics_options(profile))
        options.extend(self._security_options(firmware))
        options.extend(self._arch_specific_options(arch, profile))
        options.extend(self._profile_options(profile))
        options = self._dedupe(options)

        title = f"hwdiscover Linux ({profile})"
        if profile == "compatibility":
            kernel = "/vmlinuz-linux-lts"
            initrd = "/initramfs-linux-lts.img"
        elif profile == "emergency":
            kernel = "/vmlinuz-linux-rescue"
            initrd = "/initramfs-linux-rescue.img"
        else:
            kernel = "/vmlinuz-linux"
            initrd = "/initramfs-linux.img"

        return BootEntry(
            title=title,
            kernel=kernel,
            initrd=initrd,
            options=" ".join(options),
            profile=profile,
        )

    def _base_options(self, arch: str) -> list[str]:
        root_device = self._root_device()
        options = [
            f"root={root_device}",
            "rw",
            "quiet",
            "loglevel=3",
            "systemd.show_status=auto",
            "udev.log_priority=3",
        ]
        if self._memory_total_mb() >= 16384:
            options.append("transparent_hugepage=always")
        else:
            options.append("transparent_hugepage=madvise")
        if arch == "x86_64":
            options.append("mitigations=auto")
        return options

    def _microcode_options(self) -> list[str]:
        vendor = str(self.cpu.get("vendor") or "").lower()
        flags = set(self.cpu.get("flags", []))
        options: list[str] = []
        if "intel" in vendor:
            options.append("dis_ucode_ldr")
            options.append("intel_pstate=active")
            if "vmx" in flags:
                options.append("kvm-intel.nested=1")
        elif "amd" in vendor:
            options.append("amd_pstate=active")
            if "svm" in flags:
                options.append("kvm-amd.nested=1")
        return options

    def _memory_options(self, profile: str) -> list[str]:
        total = self._memory_total_mb()
        options: list[str] = []
        if total < 4096:
            options.extend(["zswap.enabled=1", "zswap.compressor=lz4", "vm.swappiness=120"])
        elif total < 16384:
            options.extend(["zswap.enabled=1", "vm.swappiness=60"])
        else:
            options.extend(["vm.swappiness=15", "page_alloc.shuffle=1"])
        if profile == "emergency":
            options.extend(["systemd.unit=emergency.target", "single"])
        return options

    def _storage_options(self) -> list[str]:
        types = self._storage_types()
        options: list[str] = []
        if "nvme" in types:
            options.extend(["nvme_core.default_ps_max_latency_us=5500", "scsi_mod.use_blk_mq=1"])
        if "sata" in types or "ata" in types:
            options.append("libata.force=noncq")
        if "raid" in types:
            options.append("rd.auto=1")
        if not types:
            options.append("rootwait")
        return options

    def _graphics_options(self, profile: str) -> list[str]:
        has_gpu = bool(self.gpu.get("adapters"))
        options: list[str] = []
        if has_gpu:
            options.extend(["drm.edid_firmware=edid/1920x1080.bin", "vt.global_cursor_default=0"])
            if profile == "performance":
                options.append("amdgpu.ppfeaturemask=0xffffffff")
            if profile == "power-save":
                options.append("amdgpu.dpm=1")
        else:
            options.extend(["nomodeset", "vga=normal"])
        if profile == "compatibility":
            options.append("nomodeset")
        return options

    def _security_options(self, firmware: dict[str, Any]) -> list[str]:
        options = ["lockdown=integrity", "lsm=landlock,lockdown,yama,integrity,apparmor,bpf"]
        if firmware.get("secure_boot"):
            options.append("module.sig_enforce=1")
        if firmware.get("tpm_present"):
            options.extend(["ima_policy=tcb", "evm=fix"])
        return options

    def _arch_specific_options(self, arch: str, profile: str) -> list[str]:
        if arch == "x86_64":
            options = ["no_timer_check", "intel_iommu=on" if self._intel() else "amd_iommu=on"]
            if profile == "performance":
                options.append("processor.max_cstate=1")
            if profile == "power-save":
                options.append("intel_idle.max_cstate=9" if self._intel() else "amd_pstate.shared_mem=1")
            return options
        if arch in {"arm64", "arm"}:
            options = ["cpufreq.default_governor=schedutil"]
            if profile == "performance":
                options.extend(["arm64.nopauth=0", "energy_model=1"])
            if profile == "power-save":
                options.extend(["cpuidle.off=0", "schedutil.rate_limit_us=10000"])
            options.append("big_little=enable")
            return options
        if arch == "riscv64":
            return ["riscv_isa_fallback=1", "clk_ignore_unused", "iommu.passthrough=0"]
        return ["acpi=force"]

    def _profile_options(self, profile: str) -> list[str]:
        if profile == "performance":
            return ["nowatchdog", "threadirqs", "preempt=full"]
        if profile == "power-save":
            return ["preempt=voluntary", "pcie_aspm=force", "usbcore.autosuspend=1"]
        if profile == "compatibility":
            return ["acpi_osi=!", "iommu=soft", "pci=nomsi", "systemd.unified_cgroup_hierarchy=1"]
        if profile == "emergency":
            return ["systemd.unit=emergency.target", "rd.break", "init=/bin/sh", "nomodeset", "noapic", "acpi=off"]
        return ["preempt=voluntary"]

    def _firmware_capabilities(self) -> dict[str, Any]:
        mode = str(self.firmware.get("mode") or "unknown").lower()
        secure_boot = bool(self.firmware.get("secure_boot"))
        tpm_present = bool(self.firmware.get("tpm_present"))
        return {
            "mode": mode,
            "secure_boot": secure_boot,
            "tpm_present": tpm_present,
            "boot_manager": "systemd-boot" if mode == "uefi" else "grub-pc",
            "supports_unified_kernel_image": mode == "uefi" and secure_boot,
        }

    def _warnings(self, arch: str, firmware: dict[str, Any]) -> list[str]:
        warnings: list[str] = []
        if firmware.get("mode") == "unknown":
            warnings.append("Firmware mode could not be detected; defaulting to conservative boot manager assumptions.")
        if not firmware.get("secure_boot"):
            warnings.append("Secure Boot was not detected; signature enforcement remains optional.")
        if self._memory_total_mb() < 4096:
            warnings.append("Low RAM detected; compatibility and emergency entries are strongly recommended.")
        if arch == "riscv64":
            warnings.append("RISC-V platform support is highly board-specific; verify device-tree and firmware path.")
        return warnings

    def _root_device(self) -> str:
        devices = self.storage.get("blockdevices", [])
        for device in devices:
            mountpoint = str(device.get("mountpoint") or "")
            if mountpoint == "/":
                return f"/dev/{device.get('name')}"
            children = device.get("children") or []
            for child in children:
                if str(child.get("mountpoint") or "") == "/":
                    return f"/dev/{child.get('name')}"
        if devices:
            return f"/dev/{devices[0].get('name')}"
        return "/dev/sda1"

    def _arch(self) -> str:
        machine = str(self.snapshot.get("system", {}).get("machine") or self.snapshot.get("system", {}).get("architecture") or "x86_64").lower()
        if machine in {"x86_64", "amd64"}:
            return "x86_64"
        if machine in {"aarch64", "arm64", "armv8", "armv8l"}:
            return "arm64"
        if machine.startswith("arm"):
            return "arm"
        if machine == "riscv64":
            return "riscv64"
        return "x86_64"

    def _storage_types(self) -> set[str]:
        result: set[str] = set()
        for device in self.storage.get("blockdevices", []):
            name = str(device.get("name") or "").lower()
            tran = str(device.get("tran") or "").lower()
            if "nvme" in name or tran == "nvme":
                result.add("nvme")
            if tran in {"sata", "ata"}:
                result.add("sata")
            if "raid" in str(device).lower():
                result.add("raid")
            if tran:
                result.add(tran)
        return result

    def _memory_total_mb(self) -> int:
        try:
            return int(float(self.memory.get("total_mb") or 0.0))
        except (TypeError, ValueError):
            return 0

    def _intel(self) -> bool:
        vendor = str(self.cpu.get("vendor") or "").lower()
        model = str(self.cpu.get("model") or "").lower()
        return "intel" in vendor or "intel" in model

    @staticmethod
    def _dedupe(items: list[str]) -> list[str]:
        seen: set[str] = set()
        ordered: list[str] = []
        for item in items:
            if item not in seen:
                seen.add(item)
                ordered.append(item)
        return ordered
