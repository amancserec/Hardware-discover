# hwdiscover kernel module

This directory contains a minimal Linux kernel module used as an optional integration point for the hardware discovery system.

It exposes `/proc/hwdiscover` with basic kernel-facing metadata such as the running kernel release and CPU counts.

## Build

Requires Linux kernel headers matching the running kernel.

```bash
make
```

## Notes

- The main discovery, profiling, database, and API functionality live in userspace.
- The kernel module is intentionally small to keep the build surface minimal.
