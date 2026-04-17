# hwdiscover

`hwdiscover` is a Linux hardware discovery daemon and API for inventorying, profiling, and monitoring system components.

The repository now also includes a native C implementation for a lower-overhead scan and SQLite persistence path in `c-core/`.

It now also includes an AI-assisted optimization engine that selects workload-aware policies, validates safety limits, and records learning history for future tuning.
It also includes a hardware-aware kernel configuration generator that can read scan snapshots and emit optimized `.config` files with conservative fallbacks.
It now includes a dynamic systemd resource control engine that scales CPU, memory, I/O, and GPU budgets from detected hardware and runtime thermal/power state.
It now includes a hardware-aware bootloader configuration system that generates architecture-specific boot entries with firmware and security integration.
It now includes a hardware-enhanced secure boot policy system with adaptive key management and measured-boot logic.
It now includes a hardware-optimized CPU tuning system that adapts frequency scaling, core parking, vectorization, and NUMA placement to specific hardware.
It now includes an intelligent input device control system that profiles keyboards, controllers, touchscreens, drawing tablets, and VR/AR inputs.
It now includes a hardware-accelerated time management system that selects high-precision timer sources, adapts scheduling to system performance and battery state, and uses hardware cues for focus sessions.
It now includes a hardware-optimized network stack that tunes NIC offloads, queues, interrupt moderation, QoS, and fallback transport selection.
It now includes a hardware-aware memory management system that tunes swappiness, huge pages, page cache behavior, NUMA locality, compression, and ECC-aware monitoring.
It now includes a universal application compatibility layer that classifies Linux, Windows, Android, and web apps, then applies goal-aware runtime and resource policy.
It now includes a unified cross-platform resource management system that allocates CPU, memory, I/O, and GPU budgets across Linux, Windows, Android, and web workloads.
It now includes a universal application launcher that unifies discovery, search, launch optimization, and goal-driven recommendations across Linux, Windows, Android, and web apps.
It now includes a unified security system for mixed application environments with consistent policies, isolation, malware protection, and privacy-first defaults.
It now includes a prompt-driven AI assistant that can inspect project context, snapshots, and policy history to find problems or configuration issues.

## Mixed Application Runtime Stack

```text
User Applications
    |
    +--> Linux Native Apps (Direct)
    +--> Windows Apps (Wine/Proton Layer)
    +--> Android Apps (Waydroid Container)
    +--> Web Apps (Browser Containers)
    |
    v
Universal Application Manager
    |
    v
Goal Enforcement Layer
    |
    v
Resource Allocation System
    |
    v
Hardware Abstraction Layer
    |
    v
Linux Kernel with Enhanced Virtualization
```

## Key Integration Points

- Unified Filesystem Access
- Shared GPU Acceleration
- Consistent Network Stack
- Uniform Input Handling
- Cross-Platform Notifications
- Shared Clipboard/Data
- Unified Window Management
- Consistent Security Policies
- Application Support Matrix

## Application Support Matrix

### Windows Application Support

#### Platinum (Fully Supported)

- Office applications
- Productivity tools
- Development environments
- Creative software

#### Gold (Mostly Supported)

- Games (DirectX 9-11)
- Business applications
- Utilities
- Media players

#### Silver (Basic Support)

- Antivirus software
- Hardware utilities
- Legacy applications
- Niche software

#### Bronze (Limited Support)

- DRM-protected content
- Anti-cheat games
- Specialized hardware control
- Extreme legacy apps

### Android Application Support

#### Native (Seamless Integration)

- Productivity apps
- Communication tools
- Media consumption
- Utilities

#### Contained (Isolated but Functional)

- Games
- Social media
- Shopping apps
- Location-based services

#### Limited (Basic Functionality)

- Banking apps
- DRM content
- Hardware-dependent apps
- Security-sensitive apps

## Implementation Timeline

### Phase 6: Cross-Platform Foundation (Week 8-9)

- Day 36-38: Universal compatibility layer
- Day 39-41: Windows application integration
- Day 42-44: Android application support

### Phase 7: Unified Experience (Week 10-11)

- Day 45-47: Universal application management
- Day 48-50: Cross-platform resource control
- Day 51-53: Unified security system

### Phase 8: Optimization (Week 12-13)

- Day 54-56: Performance optimization
- Day 57-59: User experience refinement
- Day 60-62: Compatibility testing

## Key Features of Universal Support

- Seamless Experience: Users should not need to care which platform an app originates from.
- Consistent Enforcement: Goal policies should apply identically across all app types.
- Performance Optimization: Each app type should receive platform-appropriate optimization.
- Security Unity: A consistent security model should apply across all runtime layers.
- Management Simplicity: A single interface should manage all applications.

## Testing Strategy

- Compatibility Testing: Test top 100 apps from each platform.
- Performance Benchmarking: Compare behavior with native performance baselines.
- Security Validation: Perform penetration testing across compatibility and enforcement layers.
- User Experience Testing: Validate real-world usage scenarios.
- Regression Testing: Ensure updates do not break compatibility or policy behavior.

## AI Assistant

- Prompt-driven troubleshooting: Ask natural-language questions about problems, configuration, runtime behavior, or deployment setup.
- Project-aware context: The assistant can inspect the latest snapshot, policy history, and key project files such as the README, pyproject, service, API, CLI, and policy modules.
- Practical outputs: Responses include findings, evidence, and recommendations instead of generic chat-only replies.
- Access points: Use `hwdiscover ai` or the `/api/v1/ai-assistant` and `/api/v1/ai-control` endpoints for programmatic access.
- Local-first with OpenRouter fallback: local analysis runs first; when confidence is low, the assistant can escalate to OpenRouter if `OPENROUTER_API_KEY` is set.
- Secret handling: provide the API key via environment variable only. Do not hardcode secrets in source files.

## What it does

- Detects CPU, GPU, memory, storage, network, peripherals, and sensor data.
- Collects real-time health signals from thermal, power, and kernel pressure sources.
- Runs lightweight quantitative benchmarks for CPU, memory, storage, and loopback networking.
- Persists hardware snapshots, baselines, optimization profiles, and history in SQLite.
- Generates optimization plans for gaming, productivity, compute, and battery workloads.
- Applies safety checks for thermal, power, and instability risk before tuning.
- Generates kernel `.config` files from detected hardware and scan snapshots.
- Builds and applies systemd cgroup resource policies proportional to hardware capabilities.
- Rebalances resource allocations on thermal, power, and hardware-change events.
- Generates adaptive bootloader entries for performance, power-saving, compatibility, and emergency modes.
- Generates secure boot policies with TPM-backed measured boot, runtime integrity, and recovery planning.
- Generates CPU optimization policies with architecture-specific tuning, performance state management, and adaptive learning.
- Generates adaptive input control policies with device-specific blocking and learning.
- Generates adaptive time management policies with multi-timer fallback, battery-aware scheduling, and hardware-backed cues.
- Generates hardware-optimized network stack policies with NIC tuning, QoS, and accelerated processing support.
- Generates memory management policies with huge-page sizing, swappiness tuning, NUMA balancing, compression, and failure-prevention hints.
- Generates universal application compatibility policies with Linux-native, Wine/Proton, Waydroid/Anbox, and unified web-container support.
- Generates unified cross-platform resource policies with goal-aware prioritization, QoS tiers, bottleneck detection, and automated optimization suggestions.
- Generates universal launcher policies with cross-platform indexing, categorized browsing, fast-start preloading, and productivity recommendations.
- Generates unified security policies with cross-platform permissions, sandbox controls, malware defense, and privacy auditing.
- Exports machine-readable output as JSON or YAML.
- Supports prompt-driven AI troubleshooting for problems, configuration review, and project guidance.
- Exposes a local HTTP API for integration.

## Layout

- `c-core/` contains the native C rewrite baseline (`scan` + `export`) with SQLite-backed snapshot persistence.
- `src/hwdiscover/collectors.py` discovers hardware from sysfs, procfs, and common Linux tools.
- `src/hwdiscover/benchmarks.py` runs component benchmarks.
- `src/hwdiscover/database.py` stores snapshots and baselines.
- `src/hwdiscover/optimizer.py` builds workload-aware tuning plans with safety controls.
- `src/hwdiscover/control.py` exposes a control facade for programmatic application.
- `src/hwdiscover/kernel_config.py` and `src/hwdiscover/kernel_config_service.py` generate optimized Linux kernel configs.
- `src/hwdiscover/config_cli.py` provides a dedicated config generator entry point.
- `src/hwdiscover/resource_control.py` provides dynamic systemd resource policy generation and application.
- `src/hwdiscover/bootloader_config.py` and `src/hwdiscover/bootloader_config_service.py` generate hardware-aware bootloader entries.
- `src/hwdiscover/secure_boot.py` and `src/hwdiscover/secure_boot_service.py` generate adaptive secure boot policies.
- `src/hwdiscover/secureboot_cli.py` provides a dedicated secure boot policy entry point.
- `src/hwdiscover/cpu_optimization.py` and `src/hwdiscover/cpu_optimization_service.py` generate hardware-optimized CPU policies.
- `src/hwdiscover/cpuopt_cli.py` provides a dedicated CPU optimization entry point.
- `src/hwdiscover/input_control.py` and `src/hwdiscover/input_control_service.py` generate adaptive input device policies.
- `src/hwdiscover/inputcontrol_cli.py` provides a dedicated input control entry point.
- `src/hwdiscover/network_stack.py` and `src/hwdiscover/network_stack_service.py` generate hardware-optimized network stack policies.
- `src/hwdiscover/networkstack_cli.py` provides a dedicated network stack entry point.
- `src/hwdiscover/time_management.py` and `src/hwdiscover/time_management_service.py` generate adaptive time management policies.
- `src/hwdiscover/timecontrol_cli.py` provides a dedicated time management entry point.
- `src/hwdiscover/memory_management.py` and `src/hwdiscover/memory_management_service.py` generate hardware-aware memory policies.
- `src/hwdiscover/memoryopt_cli.py` provides a dedicated memory management entry point.
- `src/hwdiscover/application_compatibility.py` and `src/hwdiscover/application_compatibility_service.py` generate universal application compatibility policies.
- `src/hwdiscover/appcompat_cli.py` provides a dedicated application compatibility entry point.
- `src/hwdiscover/unified_resource_management.py` and `src/hwdiscover/unified_resource_management_service.py` generate unified mixed-platform resource policies.
- `src/hwdiscover/unifiedresource_cli.py` provides a dedicated unified resource management entry point.
- `src/hwdiscover/universal_launcher.py` and `src/hwdiscover/universal_launcher_service.py` generate universal cross-platform launcher policies.
- `src/hwdiscover/universallauncher_cli.py` provides a dedicated universal launcher entry point.
- `src/hwdiscover/unified_security.py` and `src/hwdiscover/unified_security_service.py` generate unified mixed-platform security policies.
- `src/hwdiscover/security_cli.py` provides a dedicated unified security entry point.
- `src/hwdiscover/ai_assistant.py` and `src/hwdiscover/ai_cli.py` provide the prompt-driven AI assistant.
- `src/hwdiscover/api.py` serves inventory and monitoring data.
- `src/hwdiscover/cli.py` provides the command-line entry point.
- `kmod/hwdiscover_kmod.c` is a minimal kernel module hook for Linux builds that want a kernel-side anchor.
- `systemd/` includes service and path units for continuous and event-driven resource rebalancing.

## Usage

```bash
hwdiscover scan --format json
hwdiscover scan --format yaml
hwdiscover platform-profile --format json
hwdiscover optimize --workload gaming --format json
hwdiscover kconfig --format text --output .config
hwdiscover-config --input scan.json --format json
hwdiscover resource-control --workload compute --format json
hwdiscover resource-control --workload productivity --apply --no-dry-run
hwdiscover resource-daemon --interval 10 --workload productivity
hwdiscover bootconfig --format text --grub-output grub.cfg
hwdiscover bootconfig --systemd-boot-dir loader/entries --format json
hwdiscover secureboot --format text --output secure-boot.txt
hwdiscover-secureboot --input scan.json --format json
hwdiscover cpuopt --mode performance --format text --output cpu-policy.txt
hwdiscover-cpuopt --input scan.json --mode compute --format json
hwdiscover inputcontrol --mode focus --format text --output input-policy.txt
hwdiscover-inputcontrol --input scan.json --format json
hwdiscover networkstack --mode balanced --format text --output network-policy.txt
hwdiscover-networkstack --input scan.json --mode throughput --format json
hwdiscover timecontrol --mode focus --format text --output time-policy.txt
hwdiscover-timecontrol --input scan.json --mode battery --format json
hwdiscover memoryopt --mode balanced --format text --output memory-policy.txt
hwdiscover-memoryopt --input scan.json --mode compute --format json
hwdiscover appcompat --goal productivity --mode balanced --format text --output appcompat-policy.txt
hwdiscover-appcompat --input scan.json --goal gaming --mode performance --format json
hwdiscover unified-resource --goal productivity --mode balanced --format text --output unified-resource-policy.txt
hwdiscover-unifiedresource --input scan.json --goal focus --mode performance --format json
hwdiscover unified-resource-daemon --interval 10 --goal productivity --mode balanced
hwdiscover launcher --goal productivity --mode balanced --query code --format text --output launcher-policy.txt
hwdiscover-universallauncher --input scan.json --goal focus --query android --platform android --format json
hwdiscover launcher-daemon --interval 10 --goal productivity --mode balanced
hwdiscover security --goal productivity --mode balanced --format text --output security-policy.txt
hwdiscover-security --input scan.json --goal focus --mode balanced --format json
hwdiscover security-daemon --interval 10 --goal productivity --mode balanced
hwdiscover ai --prompt "find problems in this project" --goal general --mode balanced --format text
hwdiscover ai --prompt "deep diagnosis" --external-model openai/gpt-4o-mini --format json
hwdiscover ai --prompt "local only analysis" --no-external --format text
hwdiscover-ai --prompt "check configuration for running on my phone" --include-files README.md pyproject.toml --format json
hwdiscover self-heal --run "hwdiscover daemon --interval 10 --api 127.0.0.1:8765" --external-model openai/gpt-4o-mini --autofix-apply --format json
hwdiscover daemon --interval 10 --api 127.0.0.1:8765
hwdiscover export --output inventory.json
```

### Native C Core (Fast Path)

Build with GCC:

```bash
cd c-core
mkdir -p build
gcc -std=c11 -Wall -Wextra -Wpedantic -Iinclude src/main.c src/collectors.c src/database.c src/snapshot.c src/policies.c src/api_server.c -lsqlite3 -lws2_32 -o build/hwdiscover-c
```

Run representative commands:

```bash
./build/hwdiscover-c scan --db ../hwdiscover.sqlite3
./build/hwdiscover-c export --db ../hwdiscover.sqlite3
./build/hwdiscover-c cpuopt --mode performance --format json
./build/hwdiscover-c unified-resource --goal productivity --mode balanced --format json
./build/hwdiscover-c ai --goal general --mode balanced --format text
./build/hwdiscover-c serve --host 127.0.0.1 --port 8765 --db ../hwdiscover.sqlite3
```

API examples:

```text
GET  /api/v1/health
GET  /api/v1/inventory
POST /api/v1/rescan
GET  /api/v1/cpu-policy?mode=performance
GET  /api/v1/unified-resource-policy?goal=focus&mode=performance
GET  /api/v1/ai-assistant?goal=general&mode=balanced&prompt=diagnose
```

Notes:

- Linux: reads from `/proc` and kernel syscalls for hardware inventory.
- Windows: uses Win32 APIs for host, CPU, memory, architecture, and socket serving.
- The C CLI now covers full command routing, native policy scoring fields, and a native HTTP API surface for key endpoints.
- CMake now builds installable alias executables matching script-style command names.
- Deep parity work still remains for long-running daemon behavior, full endpoint equivalence, and advanced algorithmic internals from each Python policy engine.

OpenRouter setup example:

```bash
export OPENROUTER_API_KEY="<your-openrouter-api-key>"
export OPENROUTER_MODEL="openai/gpt-4o-mini"
```



## Combined Automation

Run both project automations in one command:

```powershell
.\run-all.bat
```

This runs the Hardware Discovery one-time workflow first, then builds the attached `automaton-main` project.

Optional runtime/service flags:

```powershell
.\run-all.bat -StartHardwareApi -StartAutomatonRuntime
```

Individual entrypoints remain available if you want only one side:

```powershell
.\start-once.bat
.\automaton-main.bat
```

Default attached project path:
`C:\Users\ASUS\Downloads\automaton-main\automaton-main`

## API
- `GET /api/v1/inventory`
- `GET /api/v1/health`
- `GET /api/v1/platform-profile`
- `GET /api/v1/baselines`
- `GET /api/v1/learning`
- `GET /api/v1/kernel-config`
- `GET /api/v1/resource-policy?workload=productivity`
- `GET /api/v1/boot-config`
- `GET /api/v1/secure-boot`
- `GET /api/v1/cpu-policy?mode=performance`
- `GET /api/v1/input-policy?mode=focus`
- `GET /api/v1/network-policy?mode=balanced`
- `GET /api/v1/time-policy?mode=focus`
- `GET /api/v1/memory-policy?mode=balanced`
- `GET /api/v1/application-policy?goal=productivity&mode=balanced`
- `GET /api/v1/unified-resource-policy?goal=productivity&mode=balanced`
- `GET /api/v1/launcher-policy?goal=productivity&mode=balanced&query=code&platform=linux_native&limit=30`
- `GET /api/v1/security-policy?goal=productivity&mode=balanced`
- `GET /api/v1/ai-assistant?prompt=find%20problems&goal=general&mode=balanced&external=true&model=openai/gpt-4o-mini`
- `POST /api/v1/rescan`
- `POST /api/v1/optimize?workload=productivity&apply=false`
- `POST /api/v1/resource-rebalance?workload=compute&apply=false&dry_run=true`
- `POST /api/v1/cpu-control?mode=performance&apply=false&dry_run=true`
- `POST /api/v1/input-control?mode=focus&apply=false&dry_run=true`
- `POST /api/v1/network-control?mode=balanced&apply=false&dry_run=true`
- `POST /api/v1/time-control?mode=focus&apply=false&dry_run=true`
- `POST /api/v1/memory-control?mode=balanced&apply=false&dry_run=true`
- `POST /api/v1/application-control?goal=productivity&mode=balanced&apply=false&dry_run=true`
- `POST /api/v1/unified-resource-control?goal=productivity&mode=balanced&apply=false&dry_run=true`
- `POST /api/v1/launcher-control?goal=productivity&mode=balanced&query=code&platform=linux_native&limit=30&apply=false&dry_run=true`
- `POST /api/v1/security-control?goal=productivity&mode=balanced&apply=false&dry_run=true`
- `POST /api/v1/ai-control?prompt=find%20problems&goal=general&mode=balanced&external=true&model=openai/gpt-4o-mini`

Query parameter `format=json|yaml` is supported for machine-readable responses.

The optimizer defaults to dry-run mode. Set `apply=true` only when you are prepared to let the controller touch available sysfs or vendor interfaces.

## Client Apps

- VS Code extension scaffold: `clients/vscode-hwdiscover/`
  - Commands: health check and platform profile against the hwdiscover API.
  - Build with `npm install` and `npm run compile`.
- Android + iOS app scaffold (Expo React Native): `clients/mobile-app/`
  - Includes API URL input and actions for health, platform profile, and AI diagnose.
  - Run with `npm install` and `npm run start`.

### Separate Downloads

- Windows download: [VS Code extension source](clients/vscode-hwdiscover/)
- Linux download: [hwdiscover source tree](src/hwdiscover/)
- Android download: [Mobile app source](clients/mobile-app/)
- iOS download: [Mobile app source](clients/mobile-app/)

## Kernel Configuration

- Virtualization and container support:
  Generated configs now include KVM host acceleration, VHOST/VIRTIO paths, namespace and cgroup coverage, and container networking primitives suitable for Docker/ContainerD-style runtimes.
  Overlay and virtual filesystem options are enabled for high-throughput container and compatibility workloads.
- Hardware virtualization features:
  IOMMU, VFIO, mediated virtualization, and virtual GPU paths are included for passthrough-friendly deployments.
  USBIP and network virtualization options are included for device and traffic virtualization.
- Cross-platform compatibility features:
  Multi-architecture binary support (including mixed x86 ABI compatibility where relevant), BINFMT handlers, and cross-platform filesystem support are enabled.
  Android-oriented binder and mobile compatibility options are enabled when Android runtimes are detected.
- Mixed-workload performance tuning:
  Memory deduplication and sharing features (KSM/ZSWAP/ZRAM), mixed scheduling controls, block I/O cgroup throttling, and network shaping/QoS scheduler options are included for concurrent native and cross-platform workloads.

## Bootloader Configuration

- Hardware-detected kernel parameters:
  CPU vendor and features influence microcode and virtualization boot flags.
  Memory sizing influences hugepage and swappiness boot behavior.
  Storage transport (NVMe/SATA/RAID) influences boot-time storage parameters.
  GPU presence influences graphics mode and fallback kernel arguments.
- Adaptive boot options:
  Multiple boot entries are generated: performance, power-save, compatibility, emergency.
  Compatibility and emergency entries provide conservative fallback recovery paths.
- Firmware integration:
  UEFI vs BIOS mode is detected from hardware scan firmware data.
  Secure Boot and TPM presence influence security and measured-boot options.
- Multi-architecture support:
  x86_64, arm64/arm, and riscv64 architectures get architecture-specific options.

Boot configuration output includes a generated `grub.cfg` text block and per-entry systemd-boot snippets.

## Secure Boot Policy

- Hardware security integration:
  TPM presence enables measured boot and hardware-backed key storage.
  Intel SGX and AMD SEV presence are detected from CPU flags and reflected in policy strength.
  Hardware encryption acceleration is used to bias verification and unlock paths.
  Secure element and TPM-backed storage are preferred when present.
- Adaptive security policies:
  Capable systems enable stronger enforcement and runtime integrity checks.
  Limited systems degrade gracefully to compatibility mode with explicit warnings.
  CPU- and firmware-specific mitigations are included when the hardware exposes them.
- Automated key management:
  The policy generates signing, operator, and recovery keys with rotation guidance.
  Hardware-backed keys use TPM or secure element storage when available.
  Recovery paths include offline and break-glass fallback roles.
- Comprehensive protection:
  Firmware validation, early-boot detection, and runtime integrity monitoring are all part of the generated report.

## CPU Optimization

- Architecture-specific tuning:
  Intel and AMD systems get distinct tuning profiles with the expected pstate driver, governor, and energy preference hints.
  ARM systems bias toward schedutil and heterogeneous-core awareness when big.LITTLE topology is detected.
  NUMA node selection is derived from the discovered topology and memory layout.
- Performance state management:
  The policy selects a governor, energy-performance preference, boost state, frequency bounds, and core parking plan from the current mode and thermal state.
  Dynamic frequency scaling is expressed through sysfs cpufreq policy writes where available.
- Hardware acceleration:
  Auto-vectorization bias is chosen from AVX, AVX2, AVX-512, SVE, RVV, or NEON/ASIMD support.
  Crypto acceleration and specialized instruction usage are surfaced as part of the CPU acceleration profile.
  Co-processor offloading hints are included for crypto, vector, and virtualization-heavy workloads.
- Adaptive learning:
  Historical CPU policies are summarized to predict stable governors, energy preferences, and parking strategies.
  Benchmark regression detection compares the current CPU benchmark against the saved baseline and flags drops in throughput.

## Input Device Control

- Automatic device profiling:
  Input devices are classified into keyboard, pointer, touchscreen, game controller, drawing tablet, VR/AR input, specialized, and unknown classes.
  Latency and distraction risk are estimated per device type and reused for learning.
- Adaptive control strategies:
  Keyboards can be placed into focus-shortcut blocking.
  Game controllers can be soft-blocked outside gaming modes.
  Touchscreens get gesture suppression, and drawing tablets preserve pen input while filtering distracting buttons.
  VR/AR inputs use immersive passthrough only when the mode allows it.
- Hardware-aware enforcement:
  Sysfs unbind is preferred when a device can be safely disabled at the hardware layer.
  XInput-based software fallback is used when hardware disablement is unavailable.
  Multi-device coordination groups devices by desk, immersive, or direct-manipulation class.
- Learning system:
  Prior policies are summarized from history and shared across similar device types.
  A stability bias is computed to keep enforcement conservative when the system lacks data.

## Network Stack

- Hardware-aware optimization:
  The stack profiles NIC offloads, queue depth, interrupt moderation, link speed, and driver hints per interface.
  It prefers hardware offload enablement and queue tuning when ethtool-style controls are available.
- Accelerated processing:
  The policy accounts for crypto acceleration, TCP/IP offload support, RDMA presence, and GPU-assisted packet-processing candidates.
  High-speed links and capable accelerators bias the policy toward lower-latency, higher-throughput paths.
- Adaptive QoS:
  Bandwidth budgets are derived from the detected link speed and adjusted for wireless and mobile interfaces.
  Latency, throughput, battery, and mobile modes shift interrupt moderation and queue sizing accordingly.
- Intelligent resource allocation:
  Buffer targets, connection limits, protocol preferences, and fallback strategies are adjusted from the active hardware profile.
  Limited systems fall back to software-managed TCP tuning and conservative buffering.

## Time Management

- Hardware timer integration:
  The policy selects from detected clocksource options such as TSC, HPET, ACPI PM, architected timers, or RISC-V timers.
  It builds a fallback chain so lower-precision sources are ready if the preferred timer is unavailable.
  Architecture-specific hints bias x86 toward TSC, arm64 toward architected timers, and riscv64 toward native timers.
- Accelerated enforcement:
  Focus sessions can pause media or other supported applications, lock the session through compositor or display-manager hooks, dim backlights, and play audio cues through the available sound stack.
  All enforcement remains best-effort and degrades cleanly when the host does not expose a compatible control surface.
- Adaptive scheduling:
  Session lengths and check intervals change with CPU performance state, load, thermal conditions, display count, and battery or AC power source.
  Battery-powered systems bias toward shorter focus windows and lower-overhead timer choices.
  Multi-monitor systems use tighter cue timing and broader visual feedback.
- Hardware feedback:
  Thermal zones, load average, PSI pressure, and power-supply state are turned into break recommendations.
  The policy explains when to shorten a session, plug in power, or reduce visual effects.

## Android Integration

- Waydroid/Anbox optimization:
  The compatibility policy auto-selects Waydroid when present and falls back to Anbox when needed.
  Runtime setup hints include `waydroid init` and session-manager startup guidance.
  Container density and filesystem cache policy are adapted for balanced vs performance modes.
  Binder and shared-memory readiness are checked through host capability probes.
- Unified application experience:
  Android apps are treated as desktop-window candidates with seamless-mode hints.
  Clipboard, notification, file-access, and input bridges are tracked in runtime capability state.
  Resource sharing includes Android-aware CPU pool, memory reuse, and shader-cache participation.
- Goal enforcement:
  Android apps are classified with the same category and distraction model used for Linux, Windows, and web apps.
  Per-app Android usage limits are generated from the active goal profile.
  Focus and study goals can enforce stricter launch behavior and notification suppression.
- Security and privacy:
  Android runtime policy includes container isolation, scoped permission defaults, and network restriction levels.
  Data sharing controls include clipboard direction limits and guarded shared-folder policy.
  Malware-prevention guidance includes APK signature checks, unknown-source blocking, and runtime permission audits.

## Dynamic Resource Control

- Hardware-proportional allocation:
  CPU quotas and weights are derived from core count and effective performance.
  Memory ceilings are scaled from detected RAM with safety reservation.
  I/O weights and bandwidth hints are tuned from storage/controller traits.
  GPU tokens are budgeted from detected adapter capability and count.
- Dynamic adjustment:
  Rebalance runs consider thermal and power penalties in real time.
  Hardware fingerprint changes trigger rebalance decisions for hotplug/failure cases.
- Adaptive learning:
  Policies and outcomes are persisted in history and reused to bias stability.
  Predicted behavior trends (improving/stable/degrading) are exposed in policy output.

## Unified Cross-Platform Resource Management

- Unified allocation model:
  CPU, memory, I/O, and GPU budgets are allocated in one policy across Linux, Windows, Android, and web workloads.
  Application compatibility metadata is reused to weight resource share by goal relevance and distraction risk.
- Goal-aware prioritization:
  Relevance scoring produces high, balanced, and background tiers.
  QoS classes enforce latency-critical, guaranteed, or best-effort behavior with dynamic reallocation triggers.
- Performance monitoring:
  The engine emits cross-platform metrics, pressure correlation, and bottleneck classifications.
  Suggested optimizations are generated automatically from detected pressure, saturation, and thermal signals.
- Single interface and enforcement:
  Use `hwdiscover unified-resource` or `/api/v1/unified-resource-*` endpoints for policy and control.
  Unified reporting is available as text, JSON, or YAML with history-backed learning persistence.

## Universal Application Launcher

- Application discovery:
  Linux native desktop entries are scanned and normalized into a unified catalog.
  Windows applications are detected from compatibility/runtime signals and indexed with Wine/Proton launch handlers.
  Android applications are discovered from runtime integration paths and indexed with Waydroid/Anbox launch handlers.
  Web applications are containerized behind unified web runtime metadata and browser launch surfaces.
- Unified interface:
  A single catalog schema presents name, category, platform, runtime, and launch command consistently.
  Cross-platform search works through shared token indexing and query filtering.
  Browsing is grouped by category and platform.
  Goal-based filtering prioritizes applications that align with focus, productivity, gaming, study, or creative goals.
- Launch optimization:
  Fast startup is supported via indexed launch handlers and prelaunch metadata.
  Frequently used applications are preloaded from usage history.
  Launch scheduling is adjusted for memory pressure and thermal state.
  Runtime dependencies are preloaded per platform profile.
- Goal integration:
  Applications are associated with goals through relevance modeling.
  Usage is tracked across Linux/Windows/Android/web in history.
  Productivity scoring combines relevance, distraction risk, and usage trends.
  Recommendations are generated from productivity score ranking.

## Unified Security System

- Consistent security policies:
  Uniform permission scopes are enforced as deny-by-default plus explicit grant across Linux/Windows/Android/web apps.
  Cross-application communication is brokered with route restrictions and clipboard gating.
  Data sharing defaults to workspace-scoped access with sensitive path protections.
  Network access is managed through category-aware allow lists and suspicious route blocking.
- Isolation mechanisms:
  Sandbox profiles are assigned per platform runtime (native namespaces, Wine/Proton jails, Android container jails, web isolation).
  IPC is restricted to brokered channels with shared-memory and socket controls.
  Filesystem access uses read-only system paths and goal-scoped writable workspaces.
  Hardware access is deny-by-default and elevated only on demand with auditing.
- Malware protection:
  Unified antivirus capability detection includes ClamAV, rkhunter, chkrootkit, and YARA.
  Behavior monitoring tracks spawn bursts, network anomalies, permission escalation, and write spikes.
  Threat detection marks high-risk applications and applies preventive restrictions.
  Automated containment plans include process freezing, network disablement, quarantine, and alerting.
- Privacy features:
  Cross-platform privacy controls include clipboard guards, notification redaction, and strict tracking protection.
  Encryption policy is unified for at-rest and in-transit data with keyring/hardware-backed secret storage preference.
  Permission auditing is continuous with retention and per-app entries.
  Privacy-focused defaults disable third-party sharing and prefer minimal-permission startup profiles.

## systemd Deployment

Systemd unit files are provided in `systemd/`:

- `hwdiscover-resource-control.service`
- `hwdiscover-resource-rebalance.service`
- `hwdiscover-resource-rebalance.path`

See `systemd/README.md` for installation and enablement steps.

## Kernel module note

The kernel module in `kmod/` is intentionally minimal. Hardware discovery and profiling are implemented in userspace because that is where broad device introspection, benchmarking, and persistence are practical. The module acts as an optional kernel-facing integration point and requires Linux kernel headers to build.




C packaging transition:
- Python script hwdiscover now launches the C binary when installed from Python packaging.
- Use hwdiscover-python if you need the legacy Python CLI explicitly.


OpenRouter AI integration (C):
- C ai command now supports OpenRouter when OPENROUTER_API_KEY is set in environment.
- Default model is google/gemma-4-31b-it:free and can be overridden with OPENROUTER_MODEL.
