#include "hwdiscover.h"

#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#ifdef _WIN32
#include <windows.h>
#else
#include <unistd.h>
#include <sys/utsname.h>
#endif

static int read_cpu_model(char *out, size_t out_size) {
#ifdef _WIN32
    const char *identifier = getenv("PROCESSOR_IDENTIFIER");
    if (identifier == NULL || identifier[0] == '\0') {
        return -1;
    }
    snprintf(out, out_size, "%s", identifier);
    return 0;
#else
    FILE *fp = fopen("/proc/cpuinfo", "r");
    if (fp == NULL) {
        return -1;
    }

    char line[512];
    while (fgets(line, sizeof(line), fp) != NULL) {
        if (strncmp(line, "model name", 10) == 0) {
            char *colon = strchr(line, ':');
            if (colon != NULL) {
                colon++;
                while (*colon == ' ' || *colon == '\t') {
                    colon++;
                }
                size_t len = strcspn(colon, "\r\n");
                if (len >= out_size) {
                    len = out_size - 1;
                }
                memcpy(out, colon, len);
                out[len] = '\0';
                fclose(fp);
                return 0;
            }
        }
    }

    fclose(fp);
    return -1;
#endif
}

static int read_meminfo(long *total_kb, long *available_kb) {
#ifdef _WIN32
    MEMORYSTATUSEX status;
    memset(&status, 0, sizeof(status));
    status.dwLength = sizeof(status);
    if (!GlobalMemoryStatusEx(&status)) {
        return -1;
    }

    *total_kb = (long)(status.ullTotalPhys / 1024ULL);
    *available_kb = (long)(status.ullAvailPhys / 1024ULL);
    return 0;
#else
    FILE *fp = fopen("/proc/meminfo", "r");
    if (fp == NULL) {
        return -1;
    }

    char line[256];
    int total_found = 0;
    int available_found = 0;

    while (fgets(line, sizeof(line), fp) != NULL) {
        if (sscanf(line, "MemTotal: %ld kB", total_kb) == 1) {
            total_found = 1;
        } else if (sscanf(line, "MemAvailable: %ld kB", available_kb) == 1) {
            available_found = 1;
        }

        if (total_found && available_found) {
            fclose(fp);
            return 0;
        }
    }

    fclose(fp);
    return -1;
#endif
}

int hw_collect_snapshot(hw_snapshot *out) {
    if (out == NULL) {
        return -1;
    }

    memset(out, 0, sizeof(*out));

#ifdef _WIN32
    SYSTEM_INFO system_info;
    GetSystemInfo(&system_info);

    const char *arch = "unknown";
    switch (system_info.wProcessorArchitecture) {
        case PROCESSOR_ARCHITECTURE_AMD64:
            arch = "x86_64";
            break;
        case PROCESSOR_ARCHITECTURE_INTEL:
            arch = "x86";
            break;
        case PROCESSOR_ARCHITECTURE_ARM:
            arch = "arm";
            break;
        case PROCESSOR_ARCHITECTURE_ARM64:
            arch = "arm64";
            break;
        default:
            break;
    }
    snprintf(out->architecture, sizeof(out->architecture), "%s", arch);
    snprintf(out->kernel, sizeof(out->kernel), "windows");

    DWORD hostname_size = (DWORD)sizeof(out->hostname);
    if (!GetComputerNameA(out->hostname, &hostname_size)) {
        snprintf(out->hostname, sizeof(out->hostname), "unknown");
    }

    out->logical_cores = (int)system_info.dwNumberOfProcessors;
#else
    struct utsname uname_info;
    if (uname(&uname_info) == 0) {
        snprintf(out->architecture, sizeof(out->architecture), "%s", uname_info.machine);
        snprintf(out->kernel, sizeof(out->kernel), "%s", uname_info.release);
    } else {
        snprintf(out->architecture, sizeof(out->architecture), "unknown");
        snprintf(out->kernel, sizeof(out->kernel), "unknown");
    }

    if (gethostname(out->hostname, sizeof(out->hostname)) != 0) {
        snprintf(out->hostname, sizeof(out->hostname), "unknown");
    }
    out->hostname[sizeof(out->hostname) - 1] = '\0';

    long cores = sysconf(_SC_NPROCESSORS_ONLN);
    out->logical_cores = cores > 0 ? (int)cores : 0;
#endif

    if (read_cpu_model(out->model, sizeof(out->model)) != 0) {
        snprintf(out->model, sizeof(out->model), "unknown");
    }

    if (read_meminfo(&out->mem_total_kb, &out->mem_available_kb) != 0) {
        out->mem_total_kb = 0;
        out->mem_available_kb = 0;
    }

    time_t now = time(NULL);
    struct tm tm_utc;
#ifdef _WIN32
    if (gmtime_s(&tm_utc, &now) == 0) {
        strftime(out->collected_at, sizeof(out->collected_at), "%Y-%m-%dT%H:%M:%SZ", &tm_utc);
    } else {
        snprintf(out->collected_at, sizeof(out->collected_at), "1970-01-01T00:00:00Z");
    }
#else
    if (gmtime_r(&now, &tm_utc) != NULL) {
        strftime(out->collected_at, sizeof(out->collected_at), "%Y-%m-%dT%H:%M:%SZ", &tm_utc);
    } else {
        snprintf(out->collected_at, sizeof(out->collected_at), "1970-01-01T00:00:00Z");
    }
#endif

    return 0;
}
