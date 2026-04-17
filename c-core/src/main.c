#include "hwdiscover.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#ifdef _WIN32
#include <windows.h>
#else
#include <unistd.h>
#endif

static const char *default_db_path(void) {
    return "hwdiscover.sqlite3";
}

static const char *find_opt_value(int argc, char **argv, int start_index, const char *name, const char *fallback) {
    for (int i = start_index; i + 1 < argc; i++) {
        if (strcmp(argv[i], name) == 0) {
            return argv[i + 1];
        }
    }
    return fallback;
}

static int has_flag(int argc, char **argv, int start_index, const char *name) {
    for (int i = start_index; i < argc; i++) {
        if (strcmp(argv[i], name) == 0) {
            return 1;
        }
    }
    return 0;
}

static void sleep_seconds_double(double seconds) {
    if (seconds <= 0.0) {
        return;
    }
#ifdef _WIN32
    DWORD millis = (DWORD)(seconds * 1000.0);
    if (millis == 0) millis = 1;
    Sleep(millis);
#else
    useconds_t micros = (useconds_t)(seconds * 1000000.0);
    if (micros == 0) micros = 1;
    usleep(micros);
#endif
}

static void normalize_executable_name(const char *path, char *out, size_t out_size) {
    const char *a = strrchr(path, '/');
    const char *b = strrchr(path, '\\');
    const char *last = a;
    if (b != NULL && (last == NULL || b > last)) {
        last = b;
    }
    const char *name = last == NULL ? path : last + 1;
    snprintf(out, out_size, "%s", name);
    size_t len = strlen(out);
    if (len > 4) {
        char c1 = out[len - 4];
        char c2 = out[len - 3];
        char c3 = out[len - 2];
        char c4 = out[len - 1];
        if ((c1 == '.') && (c2 == 'e' || c2 == 'E') && (c3 == 'x' || c3 == 'X') && (c4 == 'e' || c4 == 'E')) {
            out[len - 4] = '\0';
        }
    }
}

static const char *command_from_alias(const char *name) {
    if (strcmp(name, "hwdiscover") == 0) return "";
    if (strcmp(name, "hwdiscover-config") == 0) return "kconfig";
    if (strcmp(name, "hwdiscover-bootconfig") == 0) return "bootconfig";
    if (strcmp(name, "hwdiscover-secureboot") == 0) return "secureboot";
    if (strcmp(name, "hwdiscover-cpuopt") == 0) return "cpuopt";
    if (strcmp(name, "hwdiscover-inputcontrol") == 0) return "inputcontrol";
    if (strcmp(name, "hwdiscover-memoryopt") == 0) return "memoryopt";
    if (strcmp(name, "hwdiscover-appcompat") == 0) return "appcompat";
    if (strcmp(name, "hwdiscover-unifiedresource") == 0) return "unified-resource";
    if (strcmp(name, "hwdiscover-universallauncher") == 0) return "launcher";
    if (strcmp(name, "hwdiscover-security") == 0) return "security";
    if (strcmp(name, "hwdiscover-ai") == 0) return "ai";
    if (strcmp(name, "hwdiscover-networkstack") == 0) return "networkstack";
    if (strcmp(name, "hwdiscover-timecontrol") == 0) return "timecontrol";
    return NULL;
}

static void print_usage(void) {
    fprintf(stderr, "Usage:\n");
    fprintf(stderr, "  hwdiscover-c <command> [options]\n");
    fprintf(stderr, "\nCore commands:\n");
    fprintf(stderr, "  scan export optimize platform-profile daemon serve\n");
    fprintf(stderr, "\nPolicy commands:\n");
    fprintf(stderr, "  kconfig resource-control bootconfig secureboot cpuopt inputcontrol\n");
    fprintf(stderr, "  networkstack timecontrol memoryopt appcompat unified-resource launcher security ai ai-check\n");
    fprintf(stderr, "\nDaemon options:\n");
    fprintf(stderr, "  --interval <seconds> --cycles <n|0 for infinite> --mode <value> --goal <value> --apply\n");
    fprintf(stderr, "\nGlobal options:\n");
    fprintf(stderr, "  --db <path> --format <json|text|yaml> --mode <value> --goal <value> --query <value>\n");
}

static void persist_default_baselines(const char *db_path, const hw_snapshot *snapshot) {
    char cpu_payload[128];
    char memory_payload[128];
    char system_payload[192];

    snprintf(cpu_payload, sizeof(cpu_payload), "{\"logical_cores\":%d}", snapshot->logical_cores);
    snprintf(memory_payload, sizeof(memory_payload), "{\"total_kb\":%ld,\"available_kb\":%ld}", snapshot->mem_total_kb, snapshot->mem_available_kb);
    snprintf(system_payload, sizeof(system_payload), "{\"architecture\":\"%.48s\",\"hostname\":\"%.96s\"}", snapshot->architecture, snapshot->hostname);

    hw_db_save_baseline(db_path, "cpu", cpu_payload);
    hw_db_save_baseline(db_path, "memory", memory_payload);
    hw_db_save_baseline(db_path, "system", system_payload);
}

static int load_or_collect_snapshot(const char *db_path, hw_snapshot *snapshot) {
    if (snapshot == NULL) {
        return -1;
    }

    if (hw_collect_snapshot(snapshot) != 0) {
        return -1;
    }
    hw_snapshot_fingerprint(snapshot);

    hw_buffer json = {0};
    if (hw_snapshot_to_json(snapshot, &json) == 0) {
        hw_db_init(db_path);
        hw_db_save_snapshot(db_path, snapshot, json.data);
        persist_default_baselines(db_path, snapshot);
        hw_db_append_history(db_path, "snapshot", json.data);
        hw_buffer_free(&json);
    }
    return 0;
}

static int run_scan(const char *db_path) {
    hw_snapshot snapshot;
    if (load_or_collect_snapshot(db_path, &snapshot) != 0) {
        fprintf(stderr, "error: failed collecting snapshot\n");
        return 1;
    }

    hw_buffer json = {0};
    if (hw_snapshot_to_json(&snapshot, &json) != 0) {
        fprintf(stderr, "error: failed serializing snapshot\n");
        return 1;
    }

    printf("%s", json.data);
    hw_buffer_free(&json);
    return 0;
}

static int run_export(const char *db_path) {
    hw_buffer json = {0};
    if (hw_db_load_latest_snapshot_json(db_path, &json) != 0) {
        fprintf(stderr, "error: no snapshot available in db '%s'\n", db_path);
        return 1;
    }
    printf("%s\n", json.data);
    hw_buffer_free(&json);
    return 0;
}

static int run_policy_command(int argc, char **argv, int start_index, const char *db_path, const char *command) {
    const char *default_mode = "balanced";
    const char *default_goal = "productivity";

    if (strcmp(command, "cpuopt") == 0) default_mode = "performance";
    if (strcmp(command, "inputcontrol") == 0) default_mode = "focus";
    if (strcmp(command, "networkstack") == 0) default_mode = "balanced";
    if (strcmp(command, "timecontrol") == 0) default_mode = "focus";
    if (strcmp(command, "resource-control") == 0) default_mode = "balanced";
    if (strcmp(command, "ai") == 0) default_goal = "general";

    const char *format = find_opt_value(argc, argv, start_index, "--format", "json");
    const char *mode = find_opt_value(argc, argv, start_index, "--mode", default_mode);
    const char *goal = find_opt_value(argc, argv, start_index, "--goal", default_goal);
    const char *query = find_opt_value(argc, argv, start_index, "--query", "");
    const char *prompt = find_opt_value(argc, argv, start_index, "--prompt", query);

    hw_snapshot snapshot;
    if (load_or_collect_snapshot(db_path, &snapshot) != 0) {
        fprintf(stderr, "error: failed collecting snapshot for policy\n");
        return 1;
    }

    hw_buffer out = {0};
    const char *policy_query = (strcmp(command, "ai") == 0) ? prompt : query;
    if (hw_build_policy_output(&snapshot, command, mode, goal, policy_query, format, &out) != 0) {
        fprintf(stderr, "error: failed building policy output\n");
        return 1;
    }

    hw_db_append_history(db_path, command, out.data);
    printf("%s", out.data);
    hw_buffer_free(&out);
    return 0;
}

static const char *daemon_policy_for_command(const char *command) {
    if (strcmp(command, "resource-daemon") == 0) return "resource-control";
    if (strcmp(command, "cpu-daemon") == 0) return "cpuopt";
    if (strcmp(command, "input-daemon") == 0) return "inputcontrol";
    if (strcmp(command, "network-daemon") == 0) return "networkstack";
    if (strcmp(command, "time-daemon") == 0) return "timecontrol";
    if (strcmp(command, "memory-daemon") == 0) return "memoryopt";
    if (strcmp(command, "appcompat-daemon") == 0) return "appcompat";
    if (strcmp(command, "unified-resource-daemon") == 0) return "unified-resource";
    if (strcmp(command, "launcher-daemon") == 0) return "launcher";
    if (strcmp(command, "security-daemon") == 0) return "security";
    return "optimize";
}

static int run_daemon(int argc, char **argv, int start_index, const char *db_path, const char *command) {
    const char *interval_raw = find_opt_value(argc, argv, start_index, "--interval", "10");
    const char *mode = find_opt_value(argc, argv, start_index, "--mode", "balanced");
    const char *goal = find_opt_value(argc, argv, start_index, "--goal", "productivity");
    const char *query = find_opt_value(argc, argv, start_index, "--query", "");
    const char *cycles_raw = find_opt_value(argc, argv, start_index, "--cycles", "0");
    const char *apply = has_flag(argc, argv, start_index, "--apply") ? "true" : "false";

    double interval_seconds = atof(interval_raw);
    if (interval_seconds <= 0.0) interval_seconds = 10.0;

    long cycles = atol(cycles_raw);
    if (cycles < 0) cycles = 0;

    const char *policy_command = daemon_policy_for_command(command);

    long iteration = 0;
    while (cycles == 0 || iteration < cycles) {
        iteration++;
        hw_snapshot snapshot;
        if (load_or_collect_snapshot(db_path, &snapshot) != 0) {
            fprintf(stderr, "error: failed collecting snapshot for daemon\n");
            return 1;
        }

        hw_buffer decision = {0};
        if (hw_build_policy_output(&snapshot, policy_command, mode, goal, query, "json", &decision) != 0) {
            fprintf(stderr, "error: failed building daemon policy decision\n");
            return 1;
        }

        hw_db_append_history(db_path, command, decision.data);

        printf(
            "{\n"
            "  \"daemon\": \"%s\",\n"
            "  \"iteration\": %ld,\n"
            "  \"interval_seconds\": %.3f,\n"
            "  \"mode\": \"%s\",\n"
            "  \"goal\": \"%s\",\n"
            "  \"apply\": %s,\n"
            "  \"fingerprint\": \"%s\",\n"
            "  \"decision\": %s\n"
            "}\n",
            command,
            iteration,
            interval_seconds,
            mode,
            goal,
            apply,
            snapshot.fingerprint,
            decision.data
        );
        fflush(stdout);
        hw_buffer_free(&decision);

        if (cycles > 0 && iteration >= cycles) {
            break;
        }
        sleep_seconds_double(interval_seconds);
    }
    return 0;
}

int main(int argc, char **argv) {
    char executable_name[128];
    normalize_executable_name(argv[0], executable_name, sizeof(executable_name));

    const char *alias_command = command_from_alias(executable_name);
    const char *command = NULL;
    int start_index = 2;

    if (argc >= 2 && argv[1][0] != '-') {
        command = argv[1];
        start_index = 2;
    } else if (alias_command != NULL && alias_command[0] != '\0') {
        command = alias_command;
        start_index = 1;
    } else {
        print_usage();
        return 1;
    }

    const char *db_path = find_opt_value(argc, argv, start_index, "--db", default_db_path());

    if (strcmp(command, "scan") == 0) return run_scan(db_path);
    if (strcmp(command, "export") == 0) return run_export(db_path);

    if (strcmp(command, "optimize") == 0) return run_policy_command(argc, argv, start_index, db_path, command);
    if (strcmp(command, "platform-profile") == 0) return run_policy_command(argc, argv, start_index, db_path, command);
    if (strcmp(command, "kconfig") == 0) return run_policy_command(argc, argv, start_index, db_path, command);
    if (strcmp(command, "resource-control") == 0) return run_policy_command(argc, argv, start_index, db_path, command);
    if (strcmp(command, "bootconfig") == 0) return run_policy_command(argc, argv, start_index, db_path, command);
    if (strcmp(command, "secureboot") == 0) return run_policy_command(argc, argv, start_index, db_path, command);
    if (strcmp(command, "cpuopt") == 0) return run_policy_command(argc, argv, start_index, db_path, command);
    if (strcmp(command, "inputcontrol") == 0) return run_policy_command(argc, argv, start_index, db_path, command);
    if (strcmp(command, "networkstack") == 0) return run_policy_command(argc, argv, start_index, db_path, command);
    if (strcmp(command, "timecontrol") == 0) return run_policy_command(argc, argv, start_index, db_path, command);
    if (strcmp(command, "memoryopt") == 0) return run_policy_command(argc, argv, start_index, db_path, command);
    if (strcmp(command, "appcompat") == 0) return run_policy_command(argc, argv, start_index, db_path, command);
    if (strcmp(command, "unified-resource") == 0) return run_policy_command(argc, argv, start_index, db_path, command);
    if (strcmp(command, "launcher") == 0) return run_policy_command(argc, argv, start_index, db_path, command);
    if (strcmp(command, "security") == 0) return run_policy_command(argc, argv, start_index, db_path, command);
    if (strcmp(command, "ai") == 0) return run_policy_command(argc, argv, start_index, db_path, command);

    if (strcmp(command, "ai-check") == 0) {
        const char *format = find_opt_value(argc, argv, start_index, "--format", "json");
        hw_buffer out = {0};
        if (hw_openrouter_check(format, &out) != 0) {
            fprintf(stderr, "error: failed running ai-check\n");
            return 1;
        }
        printf("%s\n", out.data);
        hw_buffer_free(&out);
        return 0;
    }

    if (strcmp(command, "daemon") == 0) return run_daemon(argc, argv, start_index, db_path, command);
    if (strcmp(command, "resource-daemon") == 0) return run_daemon(argc, argv, start_index, db_path, command);
    if (strcmp(command, "cpu-daemon") == 0) return run_daemon(argc, argv, start_index, db_path, command);
    if (strcmp(command, "input-daemon") == 0) return run_daemon(argc, argv, start_index, db_path, command);
    if (strcmp(command, "network-daemon") == 0) return run_daemon(argc, argv, start_index, db_path, command);
    if (strcmp(command, "time-daemon") == 0) return run_daemon(argc, argv, start_index, db_path, command);
    if (strcmp(command, "memory-daemon") == 0) return run_daemon(argc, argv, start_index, db_path, command);
    if (strcmp(command, "appcompat-daemon") == 0) return run_daemon(argc, argv, start_index, db_path, command);
    if (strcmp(command, "unified-resource-daemon") == 0) return run_daemon(argc, argv, start_index, db_path, command);
    if (strcmp(command, "launcher-daemon") == 0) return run_daemon(argc, argv, start_index, db_path, command);
    if (strcmp(command, "security-daemon") == 0) return run_daemon(argc, argv, start_index, db_path, command);

    if (strcmp(command, "serve") == 0) {
        const char *host = find_opt_value(argc, argv, start_index, "--host", "127.0.0.1");
        const char *port = find_opt_value(argc, argv, start_index, "--port", "8765");
        char bind[128];
        snprintf(bind, sizeof(bind), "%s:%s", host, port);
        return hw_run_api_server(bind, db_path);
    }

    print_usage();
    return 1;
}