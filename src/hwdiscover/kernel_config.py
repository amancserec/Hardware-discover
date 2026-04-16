from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class ConfigLine:
    key: str
    value: str | bool
    comment: str | None = None
    enabled: bool = True


@dataclass(slots=True)
class KernelConfigResult:
    architecture: str
    lines: list[str] = field(default_factory=list)
    comments: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_text(self) -> str:
        output: list[str] = []
        for comment in self.comments:
            output.append(f"# {comment}")
        if self.comments:
            output.append("")
        output.extend(self.lines)
        if self.warnings:
            output.append("")
            output.append("# Safety warnings")
            for warning in self.warnings:
                output.append(f"# - {warning}")
        return "\n".join(output).rstrip() + "\n"

    def to_dict(self) -> dict[str, Any]:
        return {
            "architecture": self.architecture,
            "lines": self.lines,
            "comments": self.comments,
            "warnings": self.warnings,
            "metadata": self.metadata,
            "text": self.to_text(),
        }


class KernelConfigGenerator:
    def __init__(self, snapshot: dict[str, Any]) -> None:
        self.snapshot = snapshot
        self.inventory = snapshot.get("inventory", {})
        self.cpu = self.inventory.get("cpu", {})
        self.gpu = self.inventory.get("gpu", {})
        self.memory = self.inventory.get("memory", {})
        self.storage = self.inventory.get("storage", {})
        self.network = self.inventory.get("network", {})
        self.peripherals = self.inventory.get("peripherals", {})
        self.sensors = self.inventory.get("sensors", {})

    def generate(self) -> KernelConfigResult:
        architecture = self._detect_architecture()
        result = KernelConfigResult(
            architecture=architecture,
            comments=self._build_comments(architecture),
            metadata=self._build_metadata(architecture),
        )
        result.lines.extend(self._base_lines())
        result.lines.extend(self._architecture_lines(architecture))
        result.lines.extend(self._cpu_lines(architecture))
        result.lines.extend(self._memory_lines())
        result.lines.extend(self._storage_lines())
        result.lines.extend(self._network_lines())
        result.lines.extend(self._graphics_lines())
        result.lines.extend(self._filesystem_lines())
        result.lines.extend(self._virtualization_container_lines(architecture))
        result.lines.extend(self._compatibility_lines(architecture))
        result.lines.extend(self._mixed_workload_performance_lines())
        result.lines.extend(self._peripheral_lines())
        result.lines.extend(self._power_lines())
        result.lines.extend(self._safety_lines())
        result.lines.extend(self._fallback_lines())
        result.lines = self._dedupe(result.lines)
        result.warnings.extend(self._warnings(architecture))
        return result

    def _detect_architecture(self) -> str:
        machine = str(self.snapshot.get("system", {}).get("architecture") or self.snapshot.get("system", {}).get("machine") or "x86_64").lower()
        if machine in {"aarch64", "arm64", "armv8", "armv8l"}:
            return "arm64"
        if machine.startswith("arm"):
            return "arm"
        if machine in {"riscv64"}:
            return "riscv64"
        return "x86_64"

    def _build_comments(self, architecture: str) -> list[str]:
        workload = self._workload_hint()
        comments = [
            f"Generated from hardware scan snapshot for {architecture}",
            f"Workload hint: {workload}",
            "Safety-first configuration with conservative fallbacks for unknown hardware",
            "Dependencies are included only when the detected hardware or kernel feature set suggests they are needed",
        ]
        if self.cpu.get("extensions"):
            comments.append("CPU extensions were used to select architecture-specific optimizations")
        return comments

    def _build_metadata(self, architecture: str) -> dict[str, Any]:
        return {
            "architecture": architecture,
            "cpu": self.cpu,
            "gpu": self.gpu,
            "memory": self.memory,
            "storage": self.storage,
            "network": self.network,
            "applications": self.inventory.get("applications", {}),
            "detected_workload": self._workload_hint(),
        }

    def _base_lines(self) -> list[str]:
        return [
            "CONFIG_EXPERT=y",
            "CONFIG_MODULES=y",
            "CONFIG_SYSFS=y",
            "CONFIG_PROC_FS=y",
            "CONFIG_TMPFS=y",
            "CONFIG_DEVTMPFS=y",
            "CONFIG_DEVTMPFS_MOUNT=y",
            "CONFIG_FHANDLE=y",
            "CONFIG_EPOLL=y",
            "CONFIG_SIGNALFD=y",
            "CONFIG_TIMERFD=y",
            "CONFIG_EVENTFD=y",
            "CONFIG_UNIX=y",
            "CONFIG_PRINTK=y",
            "CONFIG_BUG=y",
            "CONFIG_MAGIC_SYSRQ=y",
            "CONFIG_PANIC_ON_OOPS=y",
            "CONFIG_HOTPLUG_CPU=y",
            "CONFIG_HOTPLUG_PCI=y",
            "CONFIG_PCI_MSI=y",
            "CONFIG_ACPI=y",
            "CONFIG_ACPI_AC=y",
            "CONFIG_ACPI_BATTERY=y",
        ]

    def _architecture_lines(self, architecture: str) -> list[str]:
        lines = ["CONFIG_SMP=y", "CONFIG_PREEMPT=y", "# CONFIG_PREEMPT_VOLUNTARY is not set"]
        if architecture == "x86_64":
            lines.extend(
                [
                    "CONFIG_64BIT=y",
                    "CONFIG_X86_64=y",
                    "CONFIG_X86=y",
                    "CONFIG_X86_LOCAL_APIC=y",
                    "CONFIG_X86_IO_APIC=y",
                    "CONFIG_X86_MSR=y",
                    "CONFIG_X86_CPUID=y",
                    "CONFIG_GENERIC_CPU=y",
                    "CONFIG_X86_TSC=y",
                    "CONFIG_X86_FEATURE_NAMES=y",
                    "CONFIG_X86_INTEL_LPSS=y",
                    "CONFIG_X86_AMD_PLATFORM_DEVICE=y",
                    "CONFIG_MICROCODE=y",
                    "CONFIG_MICROCODE_INTEL=y" if self._vendor_is_intel() else "# CONFIG_MICROCODE_INTEL is not set",
                    "CONFIG_MICROCODE_AMD=y" if self._vendor_is_amd() else "# CONFIG_MICROCODE_AMD is not set",
                    "CONFIG_X86_MCE=y",
                    "CONFIG_X86_MCE_INTEL=y" if self._vendor_is_intel() else "# CONFIG_X86_MCE_INTEL is not set",
                    "CONFIG_X86_MCE_AMD=y" if self._vendor_is_amd() else "# CONFIG_X86_MCE_AMD is not set",
                ]
            )
        elif architecture == "arm64":
            lines.extend(
                [
                    "CONFIG_64BIT=y",
                    "CONFIG_ARM64=y",
                    "CONFIG_ARM64_ACPI_PARKING_PROTOCOL=y",
                    "CONFIG_ARM64_ERRATUM_858921=y",
                    "CONFIG_ARM64_ERRATUM_1024718=y",
                    "CONFIG_ARM64_ERRATUM_1742098=y",
                ]
            )
        elif architecture == "arm":
            lines.extend(["CONFIG_ARM=y", "CONFIG_CPU_V7=y", "CONFIG_AEABI=y"])
        elif architecture == "riscv64":
            lines.extend(["CONFIG_64BIT=y", "CONFIG_RISCV=y"])
        lines.extend(self._scheduler_lines(architecture))
        lines.extend(self._power_management_lines(architecture))
        return lines

    def _cpu_lines(self, architecture: str) -> list[str]:
        flags = set(self.cpu.get("flags", []))
        lines: list[str] = []
        if architecture == "x86_64":
            if {"avx512f", "avx2", "avx"} & flags:
                lines.append("CONFIG_X86_X2APIC=y")
            if "aes" in flags:
                lines.append("CONFIG_CRYPTO_AES_NI_INTEL=y")
            if "sha_ni" in flags:
                lines.append("CONFIG_CRYPTO_SHA256_SSSE3=y")
            if "vmx" in flags or "svm" in flags:
                lines.append("CONFIG_VIRTIO=y")
                lines.append("CONFIG_KVM_GUEST=y")
            lines.extend([
                "CONFIG_X86_MSR=y",
                "CONFIG_X86_CPUID=y",
                "CONFIG_X86_CMOV=y",
            ])
        elif architecture == "arm64":
            lines.extend([
                "CONFIG_ARM64_VHE=y",
                "CONFIG_ARM64_PTR_AUTH=y",
                "CONFIG_ARM64_BTI=y",
            ])
        lines.extend([
            "CONFIG_HZ_1000=y" if self._high_frequency_timer_ok() else "CONFIG_HZ_250=y",
            "CONFIG_HZ=1000" if self._high_frequency_timer_ok() else "CONFIG_HZ=250",
            "CONFIG_NO_HZ_COMMON=y",
            "CONFIG_NO_HZ_IDLE=y",
            "CONFIG_NO_HZ_FULL=y",
            "CONFIG_HIGH_RES_TIMERS=y",
            "CONFIG_CONTEXT_TRACKING=y",
            "CONFIG_CONTEXT_TRACKING_USER=y",
            "CONFIG_TASK_DELAY_ACCT=y",
            "CONFIG_TASKSTATS=y",
            "CONFIG_IRQ_TIME_ACCOUNTING=y",
        ])
        return lines

    def _scheduler_lines(self, architecture: str) -> list[str]:
        lines = ["CONFIG_CGROUPS=y", "CONFIG_CGROUP_SCHED=y", "CONFIG_CGROUP_CPUACCT=y", "CONFIG_FAIR_GROUP_SCHED=y", "CONFIG_RT_GROUP_SCHED=y"]
        if architecture == "arm64":
            lines.append("CONFIG_UCLAMP_TASK=y")
        return lines

    def _power_management_lines(self, architecture: str) -> list[str]:
        mobile = self._looks_mobile()
        lines = ["CONFIG_PM=y", "CONFIG_PM_SLEEP=y", "CONFIG_PM_AUTOSLEEP=y", "CONFIG_PM_WAKELOCKS=y", "CONFIG_PM_RUNTIME=y"]
        if mobile:
            lines.extend(["CONFIG_CPU_FREQ=y", "CONFIG_CPU_FREQ_GOV_SCHEDUTIL=y", "CONFIG_CPU_FREQ_DEFAULT_GOV_SCHEDUTIL=y"])
        else:
            lines.extend(["CONFIG_CPU_FREQ=y", "CONFIG_CPU_FREQ_GOV_PERFORMANCE=y", "CONFIG_CPU_FREQ_DEFAULT_GOV_SCHEDUTIL=y"])
        if architecture == "x86_64":
            lines.extend(["CONFIG_X86_INTEL_PSTATE=y" if self._vendor_is_intel() else "# CONFIG_X86_INTEL_PSTATE is not set", "CONFIG_X86_AMD_PSTATE=y" if self._vendor_is_amd() else "# CONFIG_X86_AMD_PSTATE is not set"])
        return lines

    def _memory_lines(self) -> list[str]:
        total_mb = self._memory_total_mb()
        lines = ["CONFIG_TRANSPARENT_HUGEPAGE=y", "CONFIG_HUGETLBFS=y", "CONFIG_MEMCG=y", "CONFIG_MEMCG_SWAP=y", "CONFIG_ZSWAP=y", "CONFIG_ZRAM=y"]
        if total_mb >= 32768:
            lines.extend(["CONFIG_NUMA=y", "CONFIG_NODES_SHIFT=4", "CONFIG_TRANSPARENT_HUGEPAGE_ALWAYS=y"])
        elif total_mb >= 16384:
            lines.extend(["CONFIG_NUMA=y", "CONFIG_NODES_SHIFT=3"])
        else:
            lines.extend(["# CONFIG_NUMA is not set", "CONFIG_NODES_SHIFT=2"])
        lines.extend(["CONFIG_COMPACTION=y", "CONFIG_CMA=y", "CONFIG_KSM=y", "CONFIG_REFCOUNT_FULL=y"])
        return lines

    def _storage_lines(self) -> list[str]:
        lines = ["CONFIG_BLOCK=y", "CONFIG_BLK_DEV=y", "CONFIG_BLK_MQ_PCI=y", "CONFIG_SCSI=y", "CONFIG_ATA=y", "CONFIG_MD=y", "CONFIG_BLK_DEV_DM=y"]
        storage_kinds = self._storage_kinds()
        if "nvme" in storage_kinds:
            lines.extend(["CONFIG_NVME_CORE=y", "CONFIG_BLK_DEV_NVME=y", "CONFIG_NVME_MULTIPATH=y"])
        if "sata" in storage_kinds:
            lines.extend(["CONFIG_SATA_AHCI=y", "CONFIG_ATA_SFF=y", "CONFIG_ATA_PIIX=y"])
        if "raid" in storage_kinds:
            lines.extend(["CONFIG_MD_RAID0=y", "CONFIG_MD_RAID1=y", "CONFIG_MD_RAID10=y"])
        lines.append("CONFIG_IOSCHED_BFQ=y")
        return lines

    def _network_lines(self) -> list[str]:
        adapters = self.network.get("interfaces", [])
        wireless = any(item.get("wireless") for item in adapters)
        lines = ["CONFIG_NET=y", "CONFIG_INET=y", "CONFIG_IPV6=y", "CONFIG_TCP_CONG_BBR=y", "CONFIG_NET_SCH_FQ=y", "CONFIG_NET_CLS_CGROUP=y"]
        if wireless:
            lines.extend(["CONFIG_CFG80211=y", "CONFIG_MAC80211=y", "CONFIG_RFKILL=y"])
        if any(item.get("name") == "lo" for item in adapters):
            lines.append("CONFIG_NETFILTER=y")
        if any(item.get("speed_mbps") not in {None, "", "unknown"} for item in adapters):
            lines.append("CONFIG_NET_RX_BUSY_POLL=y")
        return lines

    def _graphics_lines(self) -> list[str]:
        gpu_entries = self.gpu.get("adapters", [])
        if not gpu_entries:
            return ["# CONFIG_DRM is not set", "# CONFIG_FB is not set", "# CONFIG_SOUND is not set", "# CONFIG_SND is not set"]
        lines = ["CONFIG_DRM=y", "CONFIG_FB=y"]
        if any("nvidia" in str(entry).lower() for entry in gpu_entries):
            lines.append("CONFIG_DRM_I915=y" if self._vendor_is_intel() else "# CONFIG_DRM_I915 is not set")
        if any("intel" in str(entry).lower() for entry in gpu_entries):
            lines.append("CONFIG_DRM_I915=y")
        if any("amd" in str(entry).lower() for entry in gpu_entries):
            lines.append("CONFIG_DRM_AMDGPU=y")
        if any("nvidia" in str(entry).lower() for entry in gpu_entries):
            lines.append("CONFIG_DRM_NOUVEAU=y")
        lines.extend(["CONFIG_DRM_SIMPLEDRM=y", "CONFIG_FRAMEBUFFER_CONSOLE=y", "CONFIG_SOUND=y", "CONFIG_SND=y", "CONFIG_SND_HDA_INTEL=y"])
        return lines

    def _filesystem_lines(self) -> list[str]:
        drives = self._drive_kinds()
        lines = ["CONFIG_EXT4_FS=y", "CONFIG_TMPFS=y", "CONFIG_FUSE_FS=y", "CONFIG_OVERLAY_FS=y"]
        if "exfat" in drives:
            lines.append("CONFIG_EXFAT_FS=y")
        else:
            lines.append("# CONFIG_EXFAT_FS is not set")
        if "ntfs" in drives:
            lines.append("CONFIG_NTFS3_FS=y")
        else:
            lines.append("# CONFIG_NTFS3_FS is not set")
        if "btrfs" in drives:
            lines.append("CONFIG_BTRFS_FS=y")
        else:
            lines.append("# CONFIG_BTRFS_FS is not set")
        if "xfs" in drives:
            lines.append("CONFIG_XFS_FS=y")
        lines.extend(
            [
                "CONFIG_CIFS=y",
                "CONFIG_NFS_FS=y",
                "CONFIG_9P_FS=y",
                "CONFIG_9P_FSCACHE=y",
            ]
        )
        return lines

    def _virtualization_container_lines(self, architecture: str) -> list[str]:
        apps = self.inventory.get("applications", {}) or {}
        container_support = apps.get("container_support", {}) or {}
        runtimes = apps.get("runtimes", {}) or {}
        lines = [
            "CONFIG_VIRTUALIZATION=y",
            "CONFIG_KVM=y",
            "CONFIG_KVM_ASYNC_PF=y",
            "CONFIG_KVM_VFIO=y",
            "CONFIG_VHOST_NET=y",
            "CONFIG_VHOST_VSOCK=y",
            "CONFIG_VHOST=y",
            "CONFIG_VHOST_IOTLB=y",
            "CONFIG_VIRTIO=y",
            "CONFIG_VIRTIO_PCI=y",
            "CONFIG_VIRTIO_NET=y",
            "CONFIG_VIRTIO_BLK=y",
            "CONFIG_VIRTIO_CONSOLE=y",
            "CONFIG_VIRTIO_FS=y",
            "CONFIG_TUN=y",
            "CONFIG_TAP=y",
            "CONFIG_MACVLAN=y",
            "CONFIG_VXLAN=y",
            "CONFIG_BRIDGE=y",
            "CONFIG_BRIDGE_NETFILTER=y",
            "CONFIG_NETFILTER_XT_MATCH_CGROUP=y",
            "CONFIG_CGROUPS=y",
            "CONFIG_CGROUP_PIDS=y",
            "CONFIG_CGROUP_FREEZER=y",
            "CONFIG_CGROUP_DEVICE=y",
            "CONFIG_CGROUP_BPF=y",
            "CONFIG_CGROUP_NET_PRIO=y",
            "CONFIG_CGROUP_NET_CLASSID=y",
            "CONFIG_CGROUP_PERF=y",
            "CONFIG_CGROUP_MISC=y",
            "CONFIG_BLK_CGROUP=y",
            "CONFIG_CFS_BANDWIDTH=y",
            "CONFIG_NAMESPACES=y",
            "CONFIG_UTS_NS=y",
            "CONFIG_IPC_NS=y",
            "CONFIG_USER_NS=y",
            "CONFIG_PID_NS=y",
            "CONFIG_NET_NS=y",
            "CONFIG_TIME_NS=y",
            "CONFIG_CHECKPOINT_RESTORE=y",
            "CONFIG_BPF_SYSCALL=y",
            "CONFIG_BPF_JIT=y",
            "CONFIG_BPF_JIT_DEFAULT_ON=y",
            "CONFIG_SECCOMP=y",
            "CONFIG_SECCOMP_FILTER=y",
            "CONFIG_MEMFD_CREATE=y",
            "CONFIG_DMABUF_HEAPS=y",
        ]
        if architecture == "x86_64":
            lines.extend(
                [
                    "CONFIG_KVM_INTEL=y" if self._vendor_is_intel() else "# CONFIG_KVM_INTEL is not set",
                    "CONFIG_KVM_AMD=y" if self._vendor_is_amd() else "# CONFIG_KVM_AMD is not set",
                ]
            )
        if architecture in {"arm64", "arm"}:
            lines.append("CONFIG_KVM_ARM_HOST=y")
        if container_support.get("docker") or container_support.get("podman") or container_support.get("flatpak"):
            lines.extend(
                [
                    "CONFIG_NF_NAT=y",
                    "CONFIG_NF_CONNTRACK=y",
                    "CONFIG_NFTABLES=y",
                    "CONFIG_NFT_CT=y",
                    "CONFIG_IP_NF_IPTABLES=y",
                    "CONFIG_IP_NF_NAT=y",
                    "CONFIG_VETH=y",
                ]
            )
        if runtimes.get("wine", {}).get("available") or runtimes.get("proton", {}).get("available"):
            lines.extend(["CONFIG_KVM_GUEST=y", "CONFIG_HYPERVISOR_GUEST=y"])
        return lines

    def _compatibility_lines(self, architecture: str) -> list[str]:
        apps = self.inventory.get("applications", {}) or {}
        runtimes = apps.get("runtimes", {}) or {}
        lines = [
            "CONFIG_BINFMT_ELF=y",
            "CONFIG_BINFMT_SCRIPT=y",
            "CONFIG_BINFMT_MISC=y",
            "CONFIG_COMPAT=y",
            "CONFIG_UEVENT_HELPER=y",
            "CONFIG_FW_LOADER_USER_HELPER=y",
            "CONFIG_ATA_OVER_ETH=y",
            "CONFIG_USBIP_CORE=y",
            "CONFIG_USBIP_VHCI_HCD=y",
            "CONFIG_USBIP_HOST=y",
        ]
        if architecture == "x86_64":
            lines.extend(
                [
                    "CONFIG_IA32_EMULATION=y",
                    "CONFIG_X86_X32_ABI=y",
                ]
            )
        if runtimes.get("waydroid", {}).get("available") or runtimes.get("anbox", {}).get("available"):
            lines.extend(
                [
                    "CONFIG_ANDROID=y",
                    "CONFIG_ANDROID_BINDER_IPC=y",
                    "CONFIG_ANDROID_BINDERFS=y",
                    "CONFIG_ASHMEM=y",
                    "CONFIG_PSI=y",
                    "CONFIG_F2FS_FS=y",
                ]
            )
        lines.extend(
            [
                "CONFIG_NTFS3_FS=y",
                "CONFIG_EXFAT_FS=y",
                "CONFIG_UDF_FS=y",
                "CONFIG_ISO9660_FS=y",
                "CONFIG_JOLIET=y",
                "CONFIG_VFAT_FS=y",
            ]
        )
        return lines

    def _mixed_workload_performance_lines(self) -> list[str]:
        return [
            "CONFIG_KSM=y",
            "CONFIG_ZSWAP=y",
            "CONFIG_ZRAM=y",
            "CONFIG_UCLAMP_TASK=y",
            "CONFIG_SCHED_CORE=y",
            "CONFIG_SCHED_AUTOGROUP=y",
            "CONFIG_BLK_WBT=y",
            "CONFIG_BFQ_GROUP_IOSCHED=y",
            "CONFIG_IOSCHED_BFQ=y",
            "CONFIG_BLK_DEV_THROTTLING=y",
            "CONFIG_PSI=y",
            "CONFIG_PSI_DEFAULT_DISABLED=n",
            "CONFIG_CGROUP_HUGETLB=y",
            "CONFIG_NET_SCH_INGRESS=y",
            "CONFIG_NET_SCH_HTB=y",
            "CONFIG_NET_SCH_FQ_CODEL=y",
            "CONFIG_NET_SCH_CAKE=y",
            "CONFIG_NET_ACT_POLICE=y",
            "CONFIG_NET_CLS_ACT=y",
            "CONFIG_NET_CLS_BPF=y",
            "CONFIG_BQL=y",
        ]

    def _peripheral_lines(self) -> list[str]:
        lines = ["CONFIG_INPUT=y", "CONFIG_INPUT_EVDEV=y", "CONFIG_HID=y", "CONFIG_USB_HID=y", "CONFIG_USB_SUPPORT=y", "CONFIG_USB_XHCI_HCD=y", "CONFIG_USB_EHCI_HCD=y"]
        if self._has_bluetooth():
            lines.extend(["CONFIG_BT=y", "CONFIG_BT_HCIBTUSB=y"])
        if self._has_audio():
            lines.extend(["CONFIG_SOUND=y", "CONFIG_SND=y", "CONFIG_SND_HDA_INTEL=y"])
        else:
            lines.extend(["# CONFIG_SOUND is not set", "# CONFIG_SND is not set"])
        return lines

    def _power_lines(self) -> list[str]:
        lines = ["CONFIG_ACPI=y", "CONFIG_ACPI_BUTTON=y", "CONFIG_THERMAL=y", "CONFIG_THERMAL_GOV_POWER_ALLOCATOR=y", "CONFIG_CPU_THERMAL=y"]
        if self._looks_mobile():
            lines.extend(["CONFIG_SUSPEND=y", "CONFIG_HIBERNATION=y", "# CONFIG_PM_DEBUG is not set", "CONFIG_PM_SLEEP_SMP=y"])
        else:
            lines.extend(["CONFIG_SUSPEND=y", "CONFIG_HIBERNATION=y"])
        return lines

    def _safety_lines(self) -> list[str]:
        return [
            "CONFIG_SECURITY=y",
            "CONFIG_SECURITY_APPARMOR=y",
            "CONFIG_SECURITY_YAMA=y",
            "CONFIG_STACKPROTECTOR_STRONG=y",
            "# CONFIG_GCC_PLUGIN_RANDSTRUCT is not set",
            "CONFIG_HARDENED_USERCOPY=y",
            "CONFIG_FORTIFY_SOURCE=y",
            "CONFIG_PAGE_TABLE_ISOLATION=y",
            "CONFIG_RANDOMIZE_BASE=y",
            "CONFIG_REFCOUNT_FULL=y",
            "CONFIG_VMAP_STACK=y",
        ]

    def _fallback_lines(self) -> list[str]:
        return [
            "# Fallback support for unknown hardware and future devices",
            "CONFIG_PCI=y",
            "CONFIG_PNP=y",
            "CONFIG_ACPI_PCI_SLOT=y",
            "CONFIG_HOTPLUG_PCI_PCIE=y",
            "CONFIG_EFI=y",
            "CONFIG_EFI_STUB=y",
            "CONFIG_USB_COMMON=y",
            "CONFIG_FW_LOADER=y",
            "# CONFIG_MODULE_FORCE_LOAD is not set",
        ]

    def _warnings(self, architecture: str) -> list[str]:
        warnings: list[str] = []
        if architecture == "x86_64" and not self.cpu.get("flags"):
            warnings.append("CPU flags were not detected; conservative x86_64 defaults were used.")
        if architecture == "arm64" and not self.cpu:
            warnings.append("ARM64 was inferred from the scan metadata; verify the target board support package.")
        if not self.gpu.get("adapters"):
            warnings.append("No GPU was detected; graphical subsystems are kept minimal.")
        if self._memory_total_mb() < 4096:
            warnings.append("Low-memory profile selected; some throughput-oriented settings were left conservative.")
        return warnings

    def _storage_kinds(self) -> set[str]:
        kinds: set[str] = set()
        for entry in self.storage.get("blockdevices", []):
            tran = str(entry.get("tran") or "").lower()
            fstype = str(entry.get("fstype") or "").lower()
            name = str(entry.get("name") or "").lower()
            if "nvme" in name or tran == "nvme":
                kinds.add("nvme")
            if tran in {"sata", "ata"}:
                kinds.add("sata")
            if fstype:
                kinds.add(fstype)
            if "raid" in str(entry).lower():
                kinds.add("raid")
        return kinds

    def _drive_kinds(self) -> set[str]:
        kinds = self._storage_kinds()
        if not kinds:
            return {"ext4"}
        return kinds

    def _has_audio(self) -> bool:
        return bool(self.peripherals.get("audio_cards")) or any("snd" in str(entry).lower() for entry in self.peripherals.get("usb_devices", []))

    def _has_bluetooth(self) -> bool:
        return bool(self.network.get("bluetooth_adapters"))

    def _looks_mobile(self) -> bool:
        return bool(self.sensors.get("power_supplies")) or any(str(s.get("type", "")).lower() == "battery" for s in self.sensors.get("power_supplies", []))

    def _vendor_is_intel(self) -> bool:
        vendor = str(self.cpu.get("vendor", "")).lower()
        model = str(self.cpu.get("model", "")).lower()
        return "intel" in vendor or "intel" in model

    def _vendor_is_amd(self) -> bool:
        vendor = str(self.cpu.get("vendor", "")).lower()
        model = str(self.cpu.get("model", "")).lower()
        return "amd" in vendor or "ryzen" in model or "epyc" in model

    def _high_frequency_timer_ok(self) -> bool:
        logical = int(self.cpu.get("logical_cores") or 0)
        return logical >= 4

    def _memory_total_mb(self) -> int:
        total = self.memory.get("total_mb")
        try:
            return int(float(total))
        except (TypeError, ValueError):
            return 0

    def _workload_hint(self) -> str:
        if self.gpu.get("adapters") and self._memory_total_mb() >= 16384:
            return "compute or graphics capable"
        if self._looks_mobile():
            return "mobile battery-sensitive"
        return "balanced desktop"

    @staticmethod
    def _dedupe(lines: list[str]) -> list[str]:
        seen: set[str] = set()
        deduped: list[str] = []
        for line in lines:
            if line not in seen:
                seen.add(line)
                deduped.append(line)
        return deduped
