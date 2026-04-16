from __future__ import annotations

import os
import socket
import tempfile
import threading
import time
from pathlib import Path
from typing import Any

from .utils import command_exists, run_command


def benchmark_cpu(duration_seconds: float = 0.75) -> dict[str, Any]:
    end_time = time.perf_counter() + duration_seconds
    iterations = 0
    checksum = 1
    while time.perf_counter() < end_time:
        checksum = (checksum * 1664525 + 1013904223) & 0xFFFFFFFF
        checksum ^= (checksum >> 7)
        iterations += 1
    elapsed = max(duration_seconds, 1e-9)
    return {
        "component": "cpu",
        "benchmark": "integer_mix",
        "duration_seconds": round(duration_seconds, 3),
        "iterations": iterations,
        "ops_per_second": round(iterations / elapsed, 2),
        "checksum": checksum,
    }


def benchmark_memory(block_size_mb: int = 16, passes: int = 8) -> dict[str, Any]:
    block_size = block_size_mb * 1024 * 1024
    source = bytearray(os.urandom(block_size))
    target = bytearray(block_size)
    start = time.perf_counter()
    for _ in range(passes):
        target[:] = source
    elapsed = max(time.perf_counter() - start, 1e-9)
    bytes_copied = block_size * passes
    return {
        "component": "memory",
        "benchmark": "copy_bandwidth",
        "block_size_mb": block_size_mb,
        "passes": passes,
        "bytes_copied": bytes_copied,
        "bandwidth_mb_s": round((bytes_copied / (1024 * 1024)) / elapsed, 2),
    }


def benchmark_storage(block_size_mb: int = 8) -> dict[str, Any]:
    chunk = b"\0" * (1024 * 1024)
    total_bytes = block_size_mb * 1024 * 1024
    with tempfile.TemporaryDirectory() as temp_dir:
        file_path = Path(temp_dir) / "storage-benchmark.bin"
        start = time.perf_counter()
        with file_path.open("wb") as handle:
            written = 0
            while written < total_bytes:
                handle.write(chunk)
                written += len(chunk)
            handle.flush()
            os.fsync(handle.fileno())
        write_elapsed = max(time.perf_counter() - start, 1e-9)

        start = time.perf_counter()
        with file_path.open("rb") as handle:
            while handle.read(1024 * 1024):
                pass
        read_elapsed = max(time.perf_counter() - start, 1e-9)
    return {
        "component": "storage",
        "benchmark": "sequential_io",
        "size_mb": block_size_mb,
        "write_mb_s": round(block_size_mb / write_elapsed, 2),
        "read_mb_s": round(block_size_mb / read_elapsed, 2),
    }


def benchmark_network(payload_mb: int = 8) -> dict[str, Any]:
    chunk_size = 64 * 1024
    payload = b"x" * chunk_size
    total_bytes = payload_mb * 1024 * 1024

    def echo_worker(left: socket.socket, right: socket.socket) -> None:
        del right
        try:
            while True:
                data = left.recv(65536)
                if not data:
                    break
                left.sendall(data)
        finally:
            left.close()

    first, second = socket.socketpair()
    first.settimeout(5.0)
    second.settimeout(5.0)
    worker = threading.Thread(target=echo_worker, args=(first, second), daemon=True)
    worker.start()
    start = time.perf_counter()
    transferred = 0
    timed_out = False
    try:
        while transferred < total_bytes:
            remaining = total_bytes - transferred
            current = payload if remaining >= chunk_size else payload[:remaining]
            second.sendall(current)
            received = 0
            while received < len(current):
                chunk = second.recv(len(current) - received)
                if not chunk:
                    break
                received += len(chunk)
            transferred += received
    except TimeoutError:
        timed_out = True
    finally:
        try:
            second.shutdown(socket.SHUT_WR)
        except OSError:
            pass
        second.close()
        worker.join(timeout=2.0)
    elapsed = max(time.perf_counter() - start, 1e-9)
    result = {
        "component": "network",
        "benchmark": "loopback_echo",
        "payload_mb": payload_mb,
        "throughput_mb_s": round((transferred / (1024 * 1024)) / elapsed, 2),
    }
    if timed_out:
        result["note"] = "Network benchmark timed out; partial throughput reported."
    return result


def profile_gpu() -> dict[str, Any]:
    if command_exists("nvidia-smi"):
        output = run_command(
            "nvidia-smi",
            "--query-gpu=name,memory.total,clocks.gr,clocks.mem,temperature.gpu,utilization.gpu",
            "--format=csv,noheader,nounits",
        )
        devices = [line.strip() for line in output.splitlines() if line.strip()]
        return {
            "component": "gpu",
            "benchmark": "vendor_probe",
            "backend": "nvidia-smi",
            "devices": devices,
            "score": len(devices) * 100.0,
        }
    if command_exists("clinfo"):
        output = run_command("clinfo")
        lines = [line for line in output.splitlines() if line.strip()]
        return {
            "component": "gpu",
            "benchmark": "opencl_probe",
            "backend": "clinfo",
            "lines": len(lines),
            "score": float(len(lines)),
        }
    return {
        "component": "gpu",
        "benchmark": "feature_probe",
        "backend": "sysfs/pci",
        "score": 0.0,
        "note": "No vendor compute backend present; discovery only.",
    }


def run_all_benchmarks(inventory: dict[str, Any]) -> dict[str, Any]:
    def _run_safe(component: str, runner: Any) -> dict[str, Any]:
        try:
            return runner()
        except Exception as exc:  # pragma: no cover - defensive runtime guard
            return {
                "component": component,
                "benchmark": "failed",
                "error": f"{type(exc).__name__}: {exc}",
            }

    storage = inventory.get("storage", {})
    gpu = inventory.get("gpu", {})
    network = inventory.get("network", {})
    skip_network = os.environ.get("HWDISCOVER_SKIP_NETWORK_BENCHMARK", "").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }
    benchmarks = {
        "cpu": _run_safe("cpu", benchmark_cpu),
        "memory": _run_safe("memory", benchmark_memory),
        "storage": _run_safe("storage", benchmark_storage),
        "network": {
            "component": "network",
            "benchmark": "loopback_echo",
            "skipped": True,
            "note": "Network benchmark skipped by HWDISCOVER_SKIP_NETWORK_BENCHMARK.",
        }
        if skip_network
        else _run_safe("network", benchmark_network),
        "gpu": _run_safe("gpu", profile_gpu),
    }
    if storage.get("scheduler_hint"):
        benchmarks["storage"]["scheduler_hint"] = storage["scheduler_hint"]
    if gpu.get("compute_backend"):
        benchmarks["gpu"]["detected_backend"] = gpu["compute_backend"]
    if network.get("loopback_present") is False:
        benchmarks["network"]["note"] = "Loopback interface missing or unavailable."
    return benchmarks
