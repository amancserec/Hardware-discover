from __future__ import annotations

import configparser
import json
import os
import platform
import re
import socket
import subprocess
from pathlib import Path
from typing import Any

from .utils import command_exists, human_mb, read_lines, read_text, run_command

KNOWN_CPU_EXTENSIONS = {
    "aes": "AES-NI",
    "avx": "AVX",
    "avx2": "AVX2",
    "avx512f": "AVX-512F",
    "bmi1": "BMI1",
    "bmi2": "BMI2",
    "fma": "FMA",
    "sse4_1": "SSE4.1",
    "sse4_2": "SSE4.2",
    "sha_ni": "SHA-NI",
    "xsave": "XSAVE",
    "xsaveopt": "XSAVEOPT",
    "hypervisor": "Hypervisor",
    "vmx": "VT-x",
    "svm": "AMD-V",
}


def _unique(values: list[str]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for value in values:
        if value not in seen:
            seen.add(value)
            ordered.append(value)
    return ordered


def _parse_cpuinfo() -> list[dict[str, str]]:
    processors: list[dict[str, str]] = []
    current: dict[str, str] = {}
    for line in read_text("/proc/cpuinfo").splitlines():
        if not line.strip():
            if current:
                processors.append(current)
                current = {}
            continue
        if ":" not in line:
            continue
        key, value = [part.strip() for part in line.split(":", 1)]
        current[key] = value
    if current:
        processors.append(current)
    return processors


def collect_cpu() -> dict[str, Any]:
    processors = _parse_cpuinfo()
    flags = _unique(sorted(processors[0].get("flags", "").split())) if processors else []
    logical_cores = len(processors) or os.cpu_count() or 0
    physical_ids = {
        (entry.get("physical id", "0"), entry.get("core id", entry.get("processor", str(index))))
        for index, entry in enumerate(processors)
    }
    mhz_values = [entry.get("cpu MHz") for entry in processors if entry.get("cpu MHz")]
    frequencies = [float(value) for value in mhz_values if value and value.replace(".", "", 1).isdigit()]
    extension_names = [label for flag, label in KNOWN_CPU_EXTENSIONS.items() if flag in flags]
    security_features = {
        "sgx": "sgx" in flags,
        "sev": any(flag in flags for flag in ("sev", "sev_es", "sev_snp")),
        "smep": "smep" in flags,
        "smap": "smap" in flags,
        "ibt": "ibt" in flags,
        "shstk": "user_shstk" in flags or "shstk" in flags,
        "aes_acceleration": "aes" in flags,
        "arm_crypto": any(flag in flags for flag in ("aes", "pmull", "sha1", "sha2")),
    }
    topology = _collect_cpu_topology(processors)
    performance_states = _collect_cpu_performance_states()
    cache_hierarchy = _collect_cpu_cache_hierarchy()
    return {
        "architecture": platform.machine(),
        "vendor": processors[0].get("vendor_id") if processors else platform.processor(),
        "model": processors[0].get("model name") if processors else platform.processor(),
        "logical_cores": logical_cores,
        "physical_core_groups": len(physical_ids) if physical_ids else logical_cores,
        "sockets": len({entry.get("physical id", "0") for entry in processors}) if processors else 1,
        "frequencies_mhz": {
            "min": round(min(frequencies), 2) if frequencies else None,
            "max": round(max(frequencies), 2) if frequencies else None,
            "avg": round(sum(frequencies) / len(frequencies), 2) if frequencies else None,
        },
        "cache_line_bytes": 64,
        "flags": flags,
        "extensions": extension_names,
        "security_features": security_features,
        "performance_states": performance_states,
        "topology": topology,
        "cache_hierarchy": cache_hierarchy,
        "features": {
            "virtualization": any(flag in flags for flag in ("vmx", "svm")),
            "avx": "avx" in flags,
            "aes_ni": "aes" in flags,
            "smt": logical_cores > len(physical_ids) if physical_ids else False,
        },
    }


def _gpu_from_lspci() -> list[dict[str, Any]]:
    output = run_command("lspci", "-nn")
    entries: list[dict[str, Any]] = []
    for line in output.splitlines():
        lower = line.lower()
        if any(tag in lower for tag in ("vga compatible controller", "3d controller", "display controller")):
            entries.append({"pci": line.strip()})
    return entries


def _gpu_from_sysfs() -> list[dict[str, Any]]:
    root = Path("/sys/class/drm")
    entries: list[dict[str, Any]] = []
    if not root.exists():
        return entries
    for card in sorted(root.glob("card[0-9]*")):
        device = card / "device"
        if not device.exists():
            continue
        entry = {
            "card": card.name,
            "vendor": read_text(device / "vendor"),
            "device": read_text(device / "device"),
            "driver": read_text(device / "driver/module/version"),
            "connected_outputs": [],
        }
        for connector in card.parent.glob(f"{card.name}-*"):
            status = read_text(connector / "status")
            entry["connected_outputs"].append({"name": connector.name, "status": status})
        entries.append(entry)
    return entries


def _gpu_from_nvidia() -> list[dict[str, Any]]:
    if not command_exists("nvidia-smi"):
        return []
    output = run_command(
        "nvidia-smi",
        "--query-gpu=name,driver_version,memory.total,clocks.gr,clocks.mem,pci.bus_id",
        "--format=csv,noheader,nounits",
    )
    entries: list[dict[str, Any]] = []
    for line in output.splitlines():
        parts = [part.strip() for part in line.split(",")]
        if len(parts) >= 6:
            entries.append(
                {
                    "name": parts[0],
                    "driver": parts[1],
                    "memory_total_mb": parts[2],
                    "graphics_clock_mhz": parts[3],
                    "memory_clock_mhz": parts[4],
                    "bus_id": parts[5],
                }
            )
    return entries


def collect_gpu() -> dict[str, Any]:
    entries = _gpu_from_nvidia() or _gpu_from_sysfs() or _gpu_from_lspci()
    return {
        "adapters": entries,
        "model_count": len(entries),
        "display_outputs": [item for entry in entries for item in entry.get("connected_outputs", [])],
        "compute_backend": "nvidia-smi" if _gpu_from_nvidia() else ("drm/sysfs" if _gpu_from_sysfs() else "pci-only"),
    }


def collect_memory() -> dict[str, Any]:
    meminfo = {
        key: value
        for key, value in (
            (line.split(":", 1)[0], line.split(":", 1)[1].strip())
            for line in read_lines("/proc/meminfo")
            if ":" in line
        )
    }
    nodes: list[dict[str, Any]] = []
    for node_dir in sorted(Path("/sys/devices/system/node").glob("node[0-9]*")):
        nodes.append(
            {
                "node": node_dir.name,
                "cpus": read_text(node_dir / "cpulist"),
                "meminfo": read_text(node_dir / "meminfo"),
            }
        )
    dmi_output = run_command("dmidecode", "-t", "memory")
    speeds = sorted({match.group(1) for match in re.finditer(r"Speed:\s+([0-9]+)\s+MT/s", dmi_output)})
    channels = sorted({match.group(1) for match in re.finditer(r"Channel(?:s)?(?:\s+Locator)?:\s+(.+)$", dmi_output, re.MULTILINE)})
    ecc_type = _detect_ecc_type(dmi_output)
    memory_temperature = _detect_memory_temperature()
    return {
        "total_mb": human_mb(int(meminfo.get("MemTotal", "0 kB").split()[0]) * 1024 if meminfo.get("MemTotal") else 0),
        "available_mb": human_mb(int(meminfo.get("MemAvailable", "0 kB").split()[0]) * 1024 if meminfo.get("MemAvailable") else 0),
        "swap_total_mb": human_mb(int(meminfo.get("SwapTotal", "0 kB").split()[0]) * 1024 if meminfo.get("SwapTotal") else 0),
        "swap_free_mb": human_mb(int(meminfo.get("SwapFree", "0 kB").split()[0]) * 1024 if meminfo.get("SwapFree") else 0),
        "channels": channels,
        "speeds_mt_s": speeds,
        "ecc": ecc_type,
        "memory_temperature_c": memory_temperature,
        "numa_nodes": nodes,
        "raw": meminfo,
    }


def collect_storage() -> dict[str, Any]:
    lsblk_json = run_command("lsblk", "-J", "-O")
    lsblk_data = json.loads(lsblk_json) if lsblk_json else {"blockdevices": []}
    raid = read_text("/proc/mdstat")
    nvme_entries: list[dict[str, Any]] = []
    for controller in sorted(Path("/sys/class/nvme").glob("nvme*")):
        nvme_entries.append(
            {
                "controller": controller.name,
                "model": read_text(controller / "model"),
                "serial": read_text(controller / "serial"),
                "firmware": read_text(controller / "firmware_rev"),
                "queues": read_text(controller / "queue_count"),
            }
        )
    return {
        "blockdevices": lsblk_data.get("blockdevices", []),
        "raid": raid,
        "nvme": nvme_entries,
        "controllers": [device.get("tran") for device in lsblk_data.get("blockdevices", []) if device.get("tran")],
        "scheduler_hint": "none" if nvme_entries else "mq-deadline",
    }


def collect_network() -> dict[str, Any]:
    interfaces: list[dict[str, Any]] = []
    net_root = Path("/sys/class/net")
    if net_root.exists():
        for iface in sorted(net_root.iterdir()):
            if not iface.exists():
                continue
            name = iface.name
            device = iface / "device"
            interfaces.append(
                {
                    "name": name,
                    "mac": read_text(iface / "address"),
                    "state": read_text(iface / "operstate"),
                    "speed_mbps": read_text(iface / "speed"),
                    "mtu": read_text(iface / "mtu"),
                    "wireless": (iface / "wireless").exists(),
                    "carrier": read_text(iface / "carrier"),
                    "type": read_text(iface / "type"),
                    "driver": read_text(device / "driver/module/drivers"),
                    "queue_count": _count_network_queues(iface),
                    "channels": _network_channels(name),
                    "coalescing": _network_coalescing(name),
                    "offloads": _network_offloads(name),
                    "rdma_capable": (device / "infiniband").exists() or name.startswith("ib"),
                    "mobile_hint": any(name.lower().startswith(prefix) for prefix in ("wwan", "rmnet", "cell", "lte", "5g", "4g")),
                }
            )
    else:
        interfaces = _collect_network_interfaces_fallback()
    bluetooth = [item.name for item in Path("/sys/class/bluetooth").glob("*") if item.exists()] if Path("/sys/class/bluetooth").exists() else []
    wireless_summary = read_text("/proc/net/wireless")
    rdma_devices = [item.name for item in Path("/sys/class/infiniband").glob("*") if item.exists()] if Path("/sys/class/infiniband").exists() else []
    mobile_interfaces = [item["name"] for item in interfaces if _is_mobile_interface(item["name"], item)]
    return {
        "interfaces": interfaces,
        "bluetooth_adapters": bluetooth,
        "wireless_summary": wireless_summary,
        "rdma_devices": rdma_devices,
        "mobile_interfaces": mobile_interfaces,
        "loopback_present": any(item["name"] == "lo" for item in interfaces),
        "active_interfaces": [item["name"] for item in interfaces if item.get("state") == "up"],
        "preferred_software_fallback": "tcp_cubic",
    }


def _collect_network_interfaces_fallback() -> list[dict[str, Any]]:
    interfaces: list[dict[str, Any]] = []
    for _, name in socket.if_nameindex():
        lowered = name.lower()
        interfaces.append(
            {
                "name": name,
                "mac": "",
                "state": "unknown",
                "speed_mbps": "",
                "mtu": "",
                "wireless": any(token in lowered for token in ("wi-fi", "wifi", "wlan", "wireless")),
                "carrier": "",
                "type": "",
                "driver": "",
                "queue_count": {"rx": 0, "tx": 0, "combined": 0},
                "channels": {"combined": None, "rx": None, "tx": None, "other": None},
                "coalescing": {},
                "offloads": {},
                "rdma_capable": False,
                "mobile_hint": any(token in lowered for token in ("wwan", "rmnet", "cell", "lte", "5g", "4g")),
            }
        )
    return interfaces


def _count_network_queues(iface: Path) -> dict[str, int]:
    queues_root = iface / "queues"
    if not queues_root.exists():
        return {"rx": 0, "tx": 0, "combined": 0}
    rx = len(list(queues_root.glob("rx-*")))
    tx = len(list(queues_root.glob("tx-*")))
    return {"rx": rx, "tx": tx, "combined": min(rx, tx) if rx and tx else max(rx, tx)}


def _network_offloads(interface: str) -> dict[str, Any]:
    output = run_command("ethtool", "-k", interface)
    features: dict[str, Any] = {}
    if not output:
        return features
    for line in output.splitlines():
        if ":" not in line:
            continue
        key, value = [part.strip() for part in line.split(":", 1)]
        if value in {"on", "off", "fixed"}:
            features[key] = value
    return features


def _network_channels(interface: str) -> dict[str, Any]:
    output = run_command("ethtool", "-l", interface)
    parsed: dict[str, Any] = {"combined": None, "rx": None, "tx": None, "other": None}
    if not output:
        return parsed
    for line in output.splitlines():
        stripped = line.strip()
        if not stripped or ":" not in stripped:
            continue
        key, value = [part.strip() for part in stripped.split(":", 1)]
        if key in parsed:
            try:
                parsed[key] = int(value)
            except ValueError:
                parsed[key] = value
    return parsed


def _network_coalescing(interface: str) -> dict[str, Any]:
    output = run_command("ethtool", "-c", interface)
    parsed: dict[str, Any] = {}
    if not output:
        return parsed
    for line in output.splitlines():
        stripped = line.strip()
        if not stripped or ":" not in stripped:
            continue
        key, value = [part.strip() for part in stripped.split(":", 1)]
        if key.lower().startswith("rx-") or key.lower().startswith("tx-") or key.lower() in {"adaptive-rx", "adaptive-tx"}:
            parsed[key] = value
    return parsed


def _is_mobile_interface(name: str, interface: dict[str, Any]) -> bool:
    lower = name.lower()
    return bool(interface.get("mobile_hint")) or any(token in lower for token in ("wwan", "rmnet", "cell", "lte", "5g", "4g"))


def collect_peripherals() -> dict[str, Any]:
    input_devices: list[dict[str, Any]] = []
    for device in sorted(Path("/sys/class/input").glob("input*")):
        input_devices.append(
            {
                "name": device.name,
                "device_name": read_text(device / "device/name"),
                "phys": read_text(device / "device/phys"),
                "uniq": read_text(device / "device/uniq"),
                "event_nodes": [item.name for item in (device / "device").glob("event*")],
                "capabilities": _read_input_capabilities(device),
            }
        )
    sound_cards = read_text("/proc/asound/cards")
    usb_devices: list[dict[str, Any]] = []
    for device in sorted(Path("/sys/bus/usb/devices").glob("*")):
        product = read_text(device / "product")
        manufacturer = read_text(device / "manufacturer")
        if product or manufacturer:
            usb_devices.append(
                {
                    "path": device.name,
                    "manufacturer": manufacturer,
                    "product": product,
                    "vendor": read_text(device / "idVendor"),
                    "product_id": read_text(device / "idProduct"),
                }
            )
    displays: list[dict[str, Any]] = []
    drm_root = Path("/sys/class/drm")
    if drm_root.exists():
        for connector in drm_root.glob("card*-*"):
            displays.append(
                {
                    "connector": connector.name,
                    "status": read_text(connector / "status"),
                    "modes": read_text(connector / "modes"),
                }
            )
    return {
        "input_devices": input_devices,
        "input_profiles": _parse_proc_input_devices(),
        "audio_cards": sound_cards,
        "usb_devices": usb_devices,
        "displays": displays,
    }


def _read_input_capabilities(device: Path) -> dict[str, Any]:
    capabilities_root = device / "device" / "capabilities"
    result: dict[str, Any] = {}
    if not capabilities_root.exists():
        return result
    for item in capabilities_root.iterdir():
        result[item.name] = read_text(item)
    return result


def _parse_proc_input_devices() -> list[dict[str, Any]]:
    path = Path("/proc/bus/input/devices")
    if not path.exists():
        return []
    devices: list[dict[str, Any]] = []
    current: dict[str, Any] = {}
    for line in read_text(path).splitlines():
        if not line.strip():
            if current:
                devices.append(current)
                current = {}
            continue
        prefix, _, value = line.partition(":")
        value = value.strip()
        if prefix == "I":
            current["identity"] = value
        elif prefix == "N":
            current["name"] = value.replace('Name=', '').strip('"')
        elif prefix == "P":
            current["phys"] = value.replace('Phys=', '').strip()
        elif prefix == "S":
            current["sysfs"] = value.replace('Sysfs=', '').strip()
        elif prefix == "U":
            current["uniq"] = value.replace('Uniq=', '').strip()
        elif prefix == "H":
            current["handlers"] = value.replace('Handlers=', '').split()
        elif prefix == "B":
            current.setdefault("bitmaps", []).append(value.replace('=', ':'))
    if current:
        devices.append(current)
    for device in devices:
        handlers = device.get("handlers", [])
        name = str(device.get("name") or "").lower()
        bitmaps = " ".join(device.get("bitmaps", []))
        device["device_type"] = _classify_input_device(name, handlers, bitmaps)
        device["hardware_disable_capable"] = any(handler.startswith("event") or handler.startswith("js") for handler in handlers)
    return devices


def _classify_input_device(name: str, handlers: list[str], bitmaps: str) -> str:
    haystack = f"{name} {' '.join(handlers)} {bitmaps}".lower()
    if any(token in haystack for token in ("keyboard", "kbd")):
        return "keyboard"
    if any(token in haystack for token in ("mouse", "trackpad", "touchpad", "pointer")):
        return "pointer"
    if any(token in haystack for token in ("touchscreen", "multitouch", "touch")):
        return "touchscreen"
    if any(token in haystack for token in ("joystick", "gamepad", "xbox", "dualshock", "controller")):
        return "game_controller"
    if any(token in haystack for token in ("tablet", "wacom", "huion", "xp-pen", "pen")):
        return "drawing_tablet"
    if any(token in haystack for token in ("vr", "hmd", "vive", "oculus", "quest", "motion", "tracking")):
        return "vr_ar_input"
    if any(token in haystack for token in ("scanner", "barcode", "rfid")):
        return "specialized"
    return "unknown"


def collect_sensors() -> dict[str, Any]:
    thermal_zones: list[dict[str, Any]] = []
    thermal_root = Path("/sys/class/thermal")
    if thermal_root.exists():
        for zone in sorted(thermal_root.glob("thermal_zone*")):
            thermal_zones.append(
                {
                    "name": read_text(zone / "type"),
                    "temp_c": _read_temperature(zone / "temp"),
                    "policy": read_text(zone / "policy"),
                }
            )
    hwmon_sensors: list[dict[str, Any]] = []
    hwmon_root = Path("/sys/class/hwmon")
    if hwmon_root.exists():
        for sensor in sorted(hwmon_root.glob("hwmon*")):
            hwmon_sensors.append(
                {
                    "name": read_text(sensor / "name"),
                    "temp_inputs": _read_hwmon_values(sensor, "temp", "input"),
                    "fan_inputs": _read_hwmon_values(sensor, "fan", "input"),
                    "power_inputs": _read_hwmon_values(sensor, "power", "input"),
                }
            )
    power_supplies: list[dict[str, Any]] = []
    ps_root = Path("/sys/class/power_supply")
    if ps_root.exists():
        for supply in sorted(ps_root.iterdir()):
            if supply.is_dir():
                power_supplies.append(
                    {
                        "name": supply.name,
                        "type": read_text(supply / "type"),
                        "status": read_text(supply / "status"),
                        "capacity": read_text(supply / "capacity"),
                        "online": read_text(supply / "online"),
                    }
                )
    return {
        "thermal_zones": thermal_zones,
        "hwmon": hwmon_sensors,
        "power_supplies": power_supplies,
    }


def collect_firmware() -> dict[str, Any]:
    efi_root = Path("/sys/firmware/efi")
    efi_vars = efi_root / "efivars"
    secure_boot_state = _read_secure_boot_state(efi_vars)
    tpm_root = Path("/sys/class/tpm")
    tpm_devices = [item.name for item in tpm_root.glob("tpm*")] if tpm_root.exists() else []
    bios_vendor = read_text("/sys/class/dmi/id/bios_vendor")
    bios_version = read_text("/sys/class/dmi/id/bios_version")
    board_name = read_text("/sys/class/dmi/id/board_name")
    return {
        "mode": "uefi" if efi_root.exists() else "bios",
        "secure_boot": secure_boot_state,
        "tpm_present": bool(tpm_devices),
        "tpm_devices": tpm_devices,
        "secure_elements": tpm_devices,
        "bios_vendor": bios_vendor,
        "bios_version": bios_version,
        "board_name": board_name,
    }


def _collect_cpu_performance_states() -> dict[str, Any]:
    policies_root = Path("/sys/devices/system/cpu/cpufreq")
    policies: list[dict[str, Any]] = []
    if policies_root.exists():
        for policy in sorted(policies_root.glob("policy*")):
            policies.append(
                {
                    "policy": policy.name,
                    "cpuinfo_max_freq": read_text(policy / "cpuinfo_max_freq"),
                    "cpuinfo_min_freq": read_text(policy / "cpuinfo_min_freq"),
                    "scaling_cur_freq": read_text(policy / "scaling_cur_freq"),
                    "scaling_governor": read_text(policy / "scaling_governor"),
                    "energy_performance_preference": read_text(policy / "energy_performance_preference"),
                    "related_cpus": read_text(policy / "related_cpus"),
                }
            )
    boost_path = policies_root / "boost"
    current_governors = [entry.get("scaling_governor") for entry in policies if entry.get("scaling_governor")]
    return {
        "available": bool(policies),
        "boost_enabled": read_text(boost_path) if boost_path.exists() else "",
        "current_governors": _unique([str(value) for value in current_governors if value]),
        "policies": policies,
    }


def _collect_cpu_topology(processors: list[dict[str, str]]) -> dict[str, Any]:
    topology_root = Path("/sys/devices/system/cpu")
    policies_root = topology_root / "cpufreq"
    packages: dict[str, list[int]] = {}
    clusters: dict[str, list[int]] = {}
    core_groups: list[dict[str, Any]] = []
    for index, entry in enumerate(processors):
        cpu_id = entry.get("processor", str(index))
        cpu_dir = topology_root / f"cpu{cpu_id}" / "topology"
        if not cpu_dir.exists():
            continue
        package_id = read_text(cpu_dir / "physical_package_id") or entry.get("physical id", "0")
        core_id = read_text(cpu_dir / "core_id") or entry.get("core id", cpu_id)
        die_id = read_text(cpu_dir / "die_id") or package_id
        thread_siblings = read_text(cpu_dir / "thread_siblings_list")
        core_siblings = read_text(cpu_dir / "core_siblings_list")
        capacity = read_text(topology_root / f"cpu{cpu_id}" / "cpu_capacity")
        core_groups.append(
            {
                "cpu": int(cpu_id) if str(cpu_id).isdigit() else cpu_id,
                "package_id": package_id,
                "core_id": core_id,
                "die_id": die_id,
                "thread_siblings": thread_siblings,
                "core_siblings": core_siblings,
                "capacity": capacity,
                "policy": read_text(policies_root / f"policy{cpu_id}" / "scaling_governor") if (policies_root / f"policy{cpu_id}").exists() else "",
            }
        )
        packages.setdefault(str(package_id), []).append(int(cpu_id) if str(cpu_id).isdigit() else index)
        clusters.setdefault(str(die_id), []).append(int(cpu_id) if str(cpu_id).isdigit() else index)
    capacities = [entry.get("capacity") for entry in core_groups if entry.get("capacity")]
    return {
        "packages": packages,
        "dies": clusters,
        "core_groups": core_groups,
        "capacities": capacities,
        "policy_count": len(list(policies_root.glob("policy*"))) if policies_root.exists() else 0,
        "big_little_hint": _detect_big_little_hint(core_groups),
    }


def _detect_ecc_type(dmi_output: str) -> dict[str, Any]:
    correction_match = re.search(r"Error Correction Type:\s+(.+)$", dmi_output, re.MULTILINE)
    configured_speed = re.search(r"Configured Memory Speed:\s+([0-9]+)\s+MT/s", dmi_output)
    types: list[str] = []
    if correction_match:
        types.append(correction_match.group(1).strip())
    lower_output = dmi_output.lower()
    ecc_present = any(token in lower_output for token in ("ecc", "parity")) and not any(token in lower_output for token in ("non-ecc", "non ecc"))
    return {
        "present": ecc_present,
        "type": types[0] if types else ("unknown" if ecc_present else "none"),
        "configured_speed_mt_s": configured_speed.group(1) if configured_speed else None,
    }


def _detect_memory_temperature() -> float | None:
    hwmon_root = Path("/sys/class/hwmon")
    if not hwmon_root.exists():
        return None
    candidates: list[float] = []
    for sensor in hwmon_root.glob("hwmon*"):
        name = read_text(sensor / "name").lower()
        if not any(token in name for token in ("dimm", "dram", "mem", "memory")):
            continue
        for file in sensor.glob("temp*_input"):
            value = _read_temperature(file)
            if value is not None:
                candidates.append(value)
    if not candidates:
        return None
    return round(max(candidates), 2)


def _detect_big_little_hint(core_groups: list[dict[str, Any]]) -> dict[str, Any]:
    capacities = [str(item.get("capacity") or "") for item in core_groups if item.get("capacity")]
    numeric_capacities = sorted({int(value) for value in capacities if value.isdigit()})
    return {
        "supported": len(numeric_capacities) > 1,
        "capacity_levels": numeric_capacities,
        "heterogeneous": len(numeric_capacities) > 1,
    }


def _collect_cpu_cache_hierarchy() -> dict[str, Any]:
    cache_root = Path("/sys/devices/system/cpu/cpu0/cache")
    levels: list[dict[str, Any]] = []
    if cache_root.exists():
        for index_dir in sorted(cache_root.glob("index*")):
            levels.append(
                {
                    "index": index_dir.name,
                    "level": read_text(index_dir / "level"),
                    "type": read_text(index_dir / "type"),
                    "size": read_text(index_dir / "size"),
                    "coherency_line_size": read_text(index_dir / "coherency_line_size"),
                    "shared_cpu_list": read_text(index_dir / "shared_cpu_list"),
                    "shared_cpu_map": read_text(index_dir / "shared_cpu_map"),
                    "ways_of_associativity": read_text(index_dir / "ways_of_associativity"),
                    "policy": read_text(index_dir / "allocation_policy"),
                }
            )
    return {
        "levels": levels,
        "l1_count": sum(1 for level in levels if str(level.get("level")) == "1"),
        "l2_count": sum(1 for level in levels if str(level.get("level")) == "2"),
        "l3_count": sum(1 for level in levels if str(level.get("level")) == "3"),
        "largest_level": max((str(level.get("level") or "0") for level in levels), default="0"),
    }


def collect_timers() -> dict[str, Any]:
    clocksource_root = Path("/sys/devices/system/clocksource/clocksource0")
    clockevent_root = Path("/sys/devices/system/clockevents/clockevent0")
    available_clocksource = read_text(clocksource_root / "available_clocksource")
    current_clocksource = read_text(clocksource_root / "current_clocksource")
    current_event_device = read_text(clockevent_root / "current_device")
    available = available_clocksource.split() if available_clocksource else []
    preferred_fallbacks = [
        source
        for source in ("tsc", "arch_sys_counter", "hpet", "acpi_pm", "riscv_timer", "jiffies")
        if source in available or source == current_clocksource
    ]
    if current_clocksource and current_clocksource not in preferred_fallbacks:
        preferred_fallbacks.insert(0, current_clocksource)
    return {
        "clocksource": {
            "current": current_clocksource,
            "available": available,
            "clockevent": current_event_device,
            "hpet_device_present": Path("/dev/hpet").exists(),
            "rtc_present": Path("/dev/rtc").exists(),
        },
        "fallback_chain": _unique(preferred_fallbacks),
        "architecture_hint": platform.machine(),
        "high_precision_available": any(source in available for source in ("tsc", "hpet", "arch_sys_counter", "riscv_timer")),
    }


def collect_applications() -> dict[str, Any]:
    desktop_entries = _collect_desktop_entries()
    runtimes = _collect_application_runtimes()
    package_managers = _collect_package_managers()
    return {
        "desktop_entries": desktop_entries,
        "desktop_entry_count": len(desktop_entries),
        "runtimes": runtimes,
        "package_managers": package_managers,
        "shortcut_support": {
            "xdg_desktop_menu": command_exists("xdg-desktop-menu"),
            "xdg_desktop_icon": command_exists("xdg-desktop-icon"),
            "desktop_file_install": command_exists("desktop-file-install"),
        },
        "container_support": {
            "bubblewrap": command_exists("bwrap"),
            "flatpak": command_exists("flatpak"),
            "podman": command_exists("podman"),
            "docker": command_exists("docker"),
        },
        "android_support": {
            "binderfs": Path("/dev/binderfs").exists() or Path("/dev/binder").exists(),
            "ashmem": Path("/dev/ashmem").exists(),
            "kvm": Path("/dev/kvm").exists(),
            "wayland_socket": bool(os.environ.get("WAYLAND_DISPLAY")),
            "x11_socket": bool(os.environ.get("DISPLAY")),
            "clipboard_bridge": command_exists("wl-copy") or command_exists("xclip"),
            "notification_bridge": command_exists("notify-send") or command_exists("dunstify"),
            "input_bridge": Path("/dev/uinput").exists(),
        },
    }


def _collect_desktop_entries() -> list[dict[str, Any]]:
    search_dirs = [
        Path("/usr/share/applications"),
        Path("/usr/local/share/applications"),
        Path.home() / ".local/share/applications",
    ]
    entries: list[dict[str, Any]] = []
    for base_dir in search_dirs:
        if not base_dir.exists():
            continue
        for desktop_file in sorted(base_dir.glob("*.desktop")):
            parser = configparser.ConfigParser(interpolation=None)
            parser.optionxform = str
            try:
                parser.read(desktop_file, encoding="utf-8")
            except (OSError, configparser.Error):
                continue
            if not parser.has_section("Desktop Entry"):
                continue
            entry = parser["Desktop Entry"]
            if entry.get("Hidden", "false").lower() in {"1", "true", "yes"}:
                continue
            name = entry.get("Name", desktop_file.stem).strip()
            exec_line = _strip_desktop_exec_placeholders(entry.get("Exec", "").strip())
            entries.append(
                {
                    "id": desktop_file.stem,
                    "path": str(desktop_file),
                    "name": name,
                    "exec": exec_line,
                    "icon": entry.get("Icon", "").strip(),
                    "type": entry.get("Type", "Application").strip(),
                    "categories": [value for value in entry.get("Categories", "").split(";") if value],
                    "keywords": [value for value in entry.get("Keywords", "").replace(";", " ").split() if value],
                    "terminal": entry.get("Terminal", "false").lower() in {"1", "true", "yes"},
                    "no_display": entry.get("NoDisplay", "false").lower() in {"1", "true", "yes"},
                    "startup_wm_class": entry.get("StartupWMClass", "").strip(),
                }
            )
    return entries


def _collect_application_runtimes() -> dict[str, Any]:
    return {
        "wine": {"available": command_exists("wine"), "version": run_command("wine", "--version")},
        "proton": {"available": command_exists("proton") or command_exists("steam-runtime"), "version": run_command("proton", "--version")},
        "waydroid": {"available": command_exists("waydroid"), "version": run_command("waydroid", "--version")},
        "anbox": {"available": command_exists("anbox"), "version": run_command("anbox", "version")},
        "flatpak": {"available": command_exists("flatpak"), "version": run_command("flatpak", "--version")},
        "snap": {"available": command_exists("snap"), "version": run_command("snap", "--version")},
    }


def _collect_package_managers() -> dict[str, Any]:
    return {
        "apt": command_exists("apt"),
        "dnf": command_exists("dnf"),
        "pacman": command_exists("pacman"),
        "zypper": command_exists("zypper"),
        "apk": command_exists("apk"),
        "xbps": command_exists("xbps-install"),
        "flatpak": command_exists("flatpak"),
        "snap": command_exists("snap"),
    }


def _strip_desktop_exec_placeholders(value: str) -> str:
    return re.sub(r"%[fFuUdDnNickvm]", "", value).strip()


def _read_secure_boot_state(efivars_path: Path) -> bool:
    if not efivars_path.exists():
        return False
    for candidate in efivars_path.glob("SecureBoot-*"):
        try:
            raw = candidate.read_bytes()
        except OSError:
            continue
        if len(raw) >= 5:
            return raw[4] == 1
    return False


def _read_temperature(path: Path) -> float | None:
    raw = read_text(path)
    if not raw:
        return None
    try:
        value = float(raw)
    except ValueError:
        return None
    if value > 1000:
        value /= 1000.0
    return round(value, 2)


def _read_hwmon_values(sensor: Path, prefix: str, suffix: str) -> dict[str, Any]:
    values: dict[str, Any] = {}
    for file in sensor.glob(f"{prefix}[0-9]*_{suffix}"):
        values[file.stem] = read_text(file)
    return values


def collect_health() -> dict[str, Any]:
    pressures = {
        resource: read_text(f"/proc/pressure/{resource}")
        for resource in ("cpu", "io", "memory")
        if Path(f"/proc/pressure/{resource}").exists()
    }
    try:
        load_average = os.getloadavg()
    except (AttributeError, OSError):
        load_average = (0.0, 0.0, 0.0)
    temperatures = [zone["temp_c"] for zone in collect_sensors().get("thermal_zones", []) if zone.get("temp_c") is not None]
    max_temp = max(temperatures) if temperatures else None
    return {
        "load_average": [round(value, 2) for value in load_average],
        "pressure": pressures,
        "max_temperature_c": max_temp,
        "uptime_seconds": _uptime_seconds(),
    }


def _uptime_seconds() -> float | None:
    uptime = read_text("/proc/uptime")
    if not uptime:
        return None
    try:
        return round(float(uptime.split()[0]), 2)
    except (IndexError, ValueError):
        return None


def collect_inventory() -> dict[str, Any]:
    return {
        "system": {
            "hostname": platform.node(),
            "kernel": platform.release(),
            "architecture": platform.machine(),
            "distribution": read_text("/etc/os-release"),
        },
        "cpu": collect_cpu(),
        "gpu": collect_gpu(),
        "memory": collect_memory(),
        "storage": collect_storage(),
        "network": collect_network(),
        "applications": collect_applications(),
        "peripherals": collect_peripherals(),
        "sensors": collect_sensors(),
        "timers": collect_timers(),
        "firmware": collect_firmware(),
    }
