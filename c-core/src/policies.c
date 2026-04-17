#include "hwdiscover.h"

#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#ifdef _WIN32
#include <windows.h>
#define HW_POPEN _popen
#define HW_PCLOSE _pclose
#else
#define HW_POPEN popen
#define HW_PCLOSE pclose
#endif
#ifdef _WIN32
static int write_windows_temp_payload(const char *payload, char *path_out, size_t path_out_size) {
    if (payload == NULL || path_out == NULL || path_out_size == 0) return 0;

    char temp_dir[MAX_PATH];
    DWORD temp_len = GetTempPathA(MAX_PATH, temp_dir);
    if (temp_len == 0 || temp_len >= MAX_PATH) return 0;

    char temp_file[MAX_PATH];
    if (GetTempFileNameA(temp_dir, "hwd", 0, temp_file) == 0) return 0;

    FILE *file = fopen(temp_file, "wb");
    if (file == NULL) {
        remove(temp_file);
        return 0;
    }

    size_t payload_len = strlen(payload);
    size_t written = fwrite(payload, 1, payload_len, file);
    fclose(file);
    if (written != payload_len) {
        remove(temp_file);
        return 0;
    }

    snprintf(path_out, path_out_size, "%s", temp_file);
    return 1;
}
#endif

static void json_safe_copy(char *out, size_t out_size, const char *in) {
    size_t j = 0;
    for (size_t i = 0; in != NULL && in[i] != '\0' && j + 1 < out_size; i++) {
        char c = in[i];
        if (c == '"' || c == '\\' || c == '\n' || c == '\r' || c == '\t') {
            out[j++] = ' ';
        } else {
            out[j++] = c;
        }
    }
    out[j] = '\0';
}

static const char *command_policy_name(const char *command) {
    if (strcmp(command, "cpuopt") == 0) return "hardware-optimized-cpu";
    if (strcmp(command, "memoryopt") == 0) return "hardware-optimized-memory-management";
    if (strcmp(command, "networkstack") == 0) return "hardware-optimized-network-stack";
    if (strcmp(command, "timecontrol") == 0) return "hardware-accelerated-time-management";
    if (strcmp(command, "inputcontrol") == 0) return "adaptive-input-control";
    if (strcmp(command, "resource-control") == 0) return "dynamic-systemd-resource-policy";
    if (strcmp(command, "unified-resource") == 0) return "unified-cross-platform-resource-policy";
    if (strcmp(command, "security") == 0) return "unified-security-policy";
    if (strcmp(command, "secureboot") == 0) return "adaptive-secure-boot-policy";
    if (strcmp(command, "bootconfig") == 0) return "hardware-aware-bootloader-config";
    if (strcmp(command, "kconfig") == 0) return "hardware-aware-kernel-config";
    if (strcmp(command, "appcompat") == 0) return "universal-application-compatibility";
    if (strcmp(command, "launcher") == 0) return "universal-application-launcher";
    if (strcmp(command, "ai") == 0) return "prompt-driven-ai-assistant";
    if (strcmp(command, "optimize") == 0) return "ai-assisted-optimization";
    if (strcmp(command, "platform-profile") == 0) return "mixed-platform-profile";
    return "generic-policy";
}

static int set_buffer(hw_buffer *buffer, const char *text) {
    size_t len = strlen(text);
    buffer->capacity = len + 1;
    buffer->length = len;
    buffer->data = (char *)calloc(buffer->capacity, sizeof(char));
    if (buffer->data == NULL) {
        return -1;
    }
    memcpy(buffer->data, text, len);
    buffer->data[len] = '\0';
    return 0;
}

static int to_percent_int(double value) {
    int scaled = (int)(value * 100.0);
    if (scaled < 0) return 0;
    if (scaled > 100) return 100;
    return scaled;
}

static const char *governor_for_mode(const char *mode) {
    if (strcmp(mode, "performance") == 0 || strcmp(mode, "compute") == 0 || strcmp(mode, "gaming") == 0) {
        return "performance";
    }
    if (strcmp(mode, "battery") == 0) {
        return "powersave";
    }
    return "schedutil";
}

static const char *memory_swappiness(const char *mode) {
    if (strcmp(mode, "performance") == 0 || strcmp(mode, "latency") == 0) return "10";
    if (strcmp(mode, "battery") == 0) return "80";
    if (strcmp(mode, "compute") == 0) return "20";
    return "40";
}

static const char *network_qos_profile(const char *mode) {
    if (strcmp(mode, "latency") == 0 || strcmp(mode, "gaming") == 0) return "low-latency";
    if (strcmp(mode, "throughput") == 0 || strcmp(mode, "server") == 0) return "high-throughput";
    return "balanced";
}

static const char *risk_label(int safety_score) {
    if (safety_score < 35) return "high";
    if (safety_score < 65) return "medium";
    return "low";
}

static int json_extract_quoted_string(const char *input, size_t start_index, char *out, size_t out_size, size_t *end_index) {
    if (input == NULL || out == NULL || out_size == 0) return 0;
    if (input[start_index] != '"') return 0;

    size_t j = 0;
    size_t i = start_index + 1;
    while (input[i] != '\0') {
        char c = input[i];
        if (c == '"') {
            out[j] = '\0';
            if (end_index != NULL) *end_index = i + 1;
            return 1;
        }
        if (c == '\\') {
            i++;
            if (input[i] == '\0') break;
            c = input[i];
            if (c == 'n') c = '\n';
            else if (c == 'r') c = '\r';
            else if (c == 't') c = '\t';
            else if (c == '"') c = '"';
            else if (c == '\\') c = '\\';
            else if (c == '/') c = '/';
            else if (c == 'b') c = '\b';
            else if (c == 'f') c = '\f';
        }
        if (j + 1 < out_size) {
            out[j++] = c;
        }
        i++;
    }

    out[j] = '\0';
    return 0;
}

static int json_find_key_value_string(const char *json, const char *key, char *out, size_t out_size) {
    if (json == NULL || key == NULL || out == NULL) return 0;

    char needle[128];
    snprintf(needle, sizeof(needle), "\"%s\"", key);

    const char *cursor = json;
    while (1) {
        const char *pos = strstr(cursor, needle);
        if (pos == NULL) {
            return 0;
        }
        pos += strlen(needle);

        while (*pos != '\0' && isspace((unsigned char)*pos)) pos++;
        if (*pos != ':') {
            cursor = pos;
            continue;
        }
        pos++;

        while (*pos != '\0' && isspace((unsigned char)*pos)) pos++;
        if (*pos != '"') {
            cursor = pos;
            continue;
        }

        return json_extract_quoted_string(pos, 0, out, out_size, NULL);
    }
}

static int extract_openrouter_content(const char *response, char *out, size_t out_size) {
    if (response == NULL || out == NULL || out_size == 0) return 0;
    out[0] = '\0';

    const char *choices = strstr(response, "\"choices\"");
    if (choices != NULL) {
        const char *message = strstr(choices, "\"message\"");
        if (message != NULL && json_find_key_value_string(message, "content", out, out_size)) {
            return out[0] != '\0';
        }
    }

    return json_find_key_value_string(response, "content", out, out_size) && out[0] != '\0';
}

static int extract_openrouter_error(const char *response, char *out, size_t out_size) {
    if (response == NULL || out == NULL || out_size == 0) return 0;
    out[0] = '\0';

    char message[512];
    char raw[1024];
    message[0] = '\0';
    raw[0] = '\0';

    const char *error_node = strstr(response, "\"error\"");
    if (error_node != NULL) {
        json_find_key_value_string(error_node, "message", message, sizeof(message));
        json_find_key_value_string(error_node, "raw", raw, sizeof(raw));
    }

    if (message[0] == '\0') {
        json_find_key_value_string(response, "message", message, sizeof(message));
    }

    if (message[0] == '\0' && raw[0] == '\0') {
        return 0;
    }

    if (raw[0] != '\0' && message[0] != '\0') {
        snprintf(out, out_size, "%s: %s", message, raw);
        return 1;
    }
    if (message[0] != '\0') {
        snprintf(out, out_size, "%s", message);
        return 1;
    }

    snprintf(out, out_size, "%s", raw);
    return 1;
}

static int parse_http_status_and_trim(char *response) {
    if (response == NULL) return 0;

    const char *marker = "__HWD_HTTP__:";
    char *pos = strstr(response, marker);
    if (pos == NULL) return 0;

    int status = atoi(pos + strlen(marker));
    if (pos > response && *(pos - 1) == '\n') {
        *(pos - 1) = '\0';
    } else {
        *pos = '\0';
    }
    return status;
}

static int try_openrouter_answer(
    const char *prompt,
    char *answer,
    size_t answer_size,
    char *model_out,
    size_t model_out_size,
    char *error_out,
    size_t error_out_size
) {
    const char *api_key = getenv("OPENROUTER_API_KEY");
    if (api_key == NULL || api_key[0] == '\0') {
        if (error_out != NULL && error_out_size > 0) {
            snprintf(error_out, error_out_size, "OPENROUTER_API_KEY is not set");
        }
        return 0;
    }

    const char *model = getenv("OPENROUTER_MODEL");
    if (model == NULL || model[0] == '\0') {
        model = "google/gemma-4-31b-it:free";
    }

    char safe_prompt[1024];
    char safe_model[256];
    json_safe_copy(safe_prompt, sizeof(safe_prompt), prompt != NULL ? prompt : "");
    json_safe_copy(safe_model, sizeof(safe_model), model);

    snprintf(model_out, model_out_size, "%s", safe_model);

    int max_time = 30;
    const char *timeout_env = getenv("OPENROUTER_TIMEOUT_SEC");
    if (timeout_env != NULL && timeout_env[0] != '\0') {
        int parsed = atoi(timeout_env);
        if (parsed >= 5 && parsed <= 180) {
            max_time = parsed;
        }
    }

    int retries = 2;
    const char *retries_env = getenv("OPENROUTER_RETRIES");
    if (retries_env != NULL && retries_env[0] != '\0') {
        int parsed = atoi(retries_env);
        if (parsed >= 1 && parsed <= 5) {
            retries = parsed;
        }
    }

    char payload[2048];
    snprintf(
        payload,
        sizeof(payload),
        "{\"model\":\"%s\",\"messages\":[{\"role\":\"system\",\"content\":\"You are a hardware optimization assistant. Provide practical concise troubleshooting guidance.\"},{\"role\":\"user\",\"content\":\"%s\"}]}",
        safe_model,
        safe_prompt
    );

    if (answer != NULL && answer_size > 0) {
        answer[0] = '\0';
    }
    if (error_out != NULL && error_out_size > 0) {
        error_out[0] = '\0';
    }

    for (int attempt = 1; attempt <= retries; attempt++) {
        char command[6144];
#ifdef _WIN32
        char payload_path[MAX_PATH];
        payload_path[0] = '\0';
        if (!write_windows_temp_payload(payload, payload_path, sizeof(payload_path))) {
            if (error_out != NULL && error_out_size > 0) {
                snprintf(error_out, error_out_size, "unable to create temporary payload file");
            }
            continue;
        }

        snprintf(
            command,
            sizeof(command),
            "curl -sS --connect-timeout 10 --max-time %d https://openrouter.ai/api/v1/chat/completions -H \"Authorization: Bearer %s\" -H \"Content-Type: application/json\" --data-binary @\"%s\" -w \"\\n__HWD_HTTP__:%%{http_code}\"",
            max_time,
            api_key,
            payload_path
        );
#else
        snprintf(
            command,
            sizeof(command),
            "curl -sS --connect-timeout 10 --max-time %d https://openrouter.ai/api/v1/chat/completions -H 'Authorization: Bearer %s' -H 'Content-Type: application/json' -d '%s' -w '\n__HWD_HTTP__:%%{http_code}'",
            max_time,
            api_key,
            payload
        );
#endif

        FILE *pipe = HW_POPEN(command, "r");
        if (pipe == NULL) {
#ifdef _WIN32
            if (payload_path[0] != '\0') remove(payload_path);
#endif
            if (error_out != NULL && error_out_size > 0) {
                snprintf(error_out, error_out_size, "unable to execute curl");
            }
            continue;
        }

        char response[24576];
        size_t used = 0;
        response[0] = '\0';
        while (!feof(pipe) && used + 1 < sizeof(response)) {
            size_t read_count = fread(response + used, 1, sizeof(response) - used - 1, pipe);
            if (read_count == 0) break;
            used += read_count;
        }
        response[used] = '\0';
        HW_PCLOSE(pipe);
#ifdef _WIN32
        if (payload_path[0] != '\0') remove(payload_path);
#endif

        int http_status = parse_http_status_and_trim(response);
        if (extract_openrouter_content(response, answer, answer_size)) {
            return 1;
        }

        if (error_out != NULL && error_out_size > 0) {
            if (!extract_openrouter_error(response, error_out, error_out_size)) {
                if (http_status > 0) {
                    snprintf(error_out, error_out_size, "OpenRouter HTTP %d (attempt %d/%d)", http_status, attempt, retries);
                } else {
                    snprintf(error_out, error_out_size, "no content returned from OpenRouter (attempt %d/%d)", attempt, retries);
                }
            } else if (http_status >= 400) {
                size_t used_err = strlen(error_out);
                if (used_err + 16 < error_out_size) {
                    snprintf(error_out + used_err, error_out_size - used_err, " [HTTP %d]", http_status);
                }
            }
        }
    }

    return 0;
}

int hw_openrouter_check(const char *format, hw_buffer *buffer) {
    if (buffer == NULL) return -1;

    const char *safe_format = (format != NULL && format[0] != '\0') ? format : "json";
    char answer[512];
    char model[256];
    char error[512];
    int ok = try_openrouter_answer("health check", answer, sizeof(answer), model, sizeof(model), error, sizeof(error));

    if (strcmp(safe_format, "text") == 0) {
        char out[2048];
        if (ok) {
            snprintf(out, sizeof(out), "status=ok\nprovider=openrouter\nmodel=%s\nanswer_preview=%s\n", model, answer);
        } else {
            snprintf(out, sizeof(out), "status=error\nprovider=openrouter\nerror=%s\n", error[0] != '\0' ? error : "unknown error");
        }
        return set_buffer(buffer, out);
    }

    char out[4096];
    if (ok) {
        char safe_answer[512];
        json_safe_copy(safe_answer, sizeof(safe_answer), answer);
        snprintf(
            out,
            sizeof(out),
            "{\"status\":\"ok\",\"provider\":\"openrouter\",\"model\":\"%s\",\"answer_preview\":\"%s\"}",
            model,
            safe_answer
        );
    } else {
        char safe_error[512];
        json_safe_copy(safe_error, sizeof(safe_error), error[0] != '\0' ? error : "unknown error");
        snprintf(
            out,
            sizeof(out),
            "{\"status\":\"error\",\"provider\":\"openrouter\",\"error\":\"%s\"}",
            safe_error
        );
    }
    return set_buffer(buffer, out);
}

int hw_build_policy_output(
    const hw_snapshot *snapshot,
    const char *command,
    const char *mode,
    const char *goal,
    const char *query,
    const char *format,
    hw_buffer *buffer
) {
    if (snapshot == NULL || command == NULL || buffer == NULL) {
        return -1;
    }

    const char *safe_mode = (mode != NULL && mode[0] != '\0') ? mode : "balanced";
    const char *safe_goal = (goal != NULL && goal[0] != '\0') ? goal : "productivity";
    const char *safe_query = query != NULL ? query : "";
    const char *safe_format = (format != NULL && format[0] != '\0') ? format : "json";

    char hostname[HWDISCOVER_STR_MEDIUM];
    char model[HWDISCOVER_STR_MEDIUM];
    json_safe_copy(hostname, sizeof(hostname), snapshot->hostname);
    json_safe_copy(model, sizeof(model), snapshot->model);

    if (strcmp(command, "ai") == 0) {
        char ai_answer[8192];
        char ai_model[256];
        char ai_error[512];
        int openrouter_ok = try_openrouter_answer(
            safe_query,
            ai_answer,
            sizeof(ai_answer),
            ai_model,
            sizeof(ai_model),
            ai_error,
            sizeof(ai_error)
        );

        if (openrouter_ok) {
            char safe_answer[8192];
            json_safe_copy(safe_answer, sizeof(safe_answer), ai_answer);

            if (strcmp(safe_format, "text") == 0) {
                char text_out[HWDISCOVER_JSON_CAPACITY];
                int n = snprintf(
                    text_out,
                    sizeof(text_out),
                    "provider=openrouter\nmodel=%s\nmode=%s\ngoal=%s\nprompt=%s\n\n%s\n",
                    ai_model,
                    safe_mode,
                    safe_goal,
                    safe_query,
                    ai_answer
                );
                if (n <= 0 || (size_t)n >= sizeof(text_out)) {
                    return -1;
                }
                return set_buffer(buffer, text_out);
            }

            char json_out[HWDISCOVER_JSON_CAPACITY];
            int n = snprintf(
                json_out,
                sizeof(json_out),
                "{\n"
                "  \"policy_name\": \"prompt-driven-ai-assistant\",\n"
                "  \"provider\": \"openrouter\",\n"
                "  \"model\": \"%s\",\n"
                "  \"mode\": \"%s\",\n"
                "  \"goal\": \"%s\",\n"
                "  \"prompt\": \"%s\",\n"
                "  \"answer\": \"%s\"\n"
                "}\n",
                ai_model,
                safe_mode,
                safe_goal,
                safe_query,
                safe_answer
            );
            if (n <= 0 || (size_t)n >= sizeof(json_out)) {
                return -1;
            }
            return set_buffer(buffer, json_out);
        }

        if (strcmp(safe_format, "text") == 0) {
            char text_out[HWDISCOVER_JSON_CAPACITY];
            int n = snprintf(
                text_out,
                sizeof(text_out),
                "provider=local-fallback\nmode=%s\ngoal=%s\nprompt=%s\nopenrouter_error=%s\n",
                safe_mode,
                safe_goal,
                safe_query,
                ai_error[0] != '\0' ? ai_error : "openrouter unavailable"
            );
            if (n <= 0 || (size_t)n >= sizeof(text_out)) {
                return -1;
            }
            return set_buffer(buffer, text_out);
        }
    }

    double available_ratio = 0.0;
    if (snapshot->mem_total_kb > 0) {
        available_ratio = (double)snapshot->mem_available_kb / (double)snapshot->mem_total_kb;
    }

    int safety_score = to_percent_int(available_ratio);
    int pressure_score = 100 - safety_score;
    int cpu_pressure_hint = snapshot->logical_cores >= 16 ? 35 : (snapshot->logical_cores >= 8 ? 50 : 70);

    const char *policy_name = command_policy_name(command);
    const char *recommendation = available_ratio < 0.15
        ? "memory pressure high, prefer balanced mode and throttled background tasks"
        : "resources healthy, performance profile can be enabled safely";

    const char *governor = governor_for_mode(safe_mode);
    const char *swappiness = memory_swappiness(safe_mode);
    const char *qos = network_qos_profile(safe_mode);
    const char *risk = risk_label(safety_score);

    char out[HWDISCOVER_JSON_CAPACITY];
    if (strcmp(safe_format, "text") == 0) {
        int n = snprintf(
            out,
            sizeof(out),
            "policy=%s\n"
            "command=%s\n"
            "created_at=%s\n"
            "mode=%s\n"
            "goal=%s\n"
            "query=%s\n"
            "host=%s\n"
            "architecture=%s\n"
            "cpu_model=%s\n"
            "logical_cores=%d\n"
            "memory_total_kb=%ld\n"
            "memory_available_kb=%ld\n"
            "safety_score=%d\n"
            "pressure_score=%d\n"
            "risk_level=%s\n"
            "cpu_governor=%s\n"
            "memory_swappiness=%s\n"
            "network_qos=%s\n"
            "recommendation=%s\n",
            policy_name,
            command,
            snapshot->collected_at,
            safe_mode,
            safe_goal,
            safe_query,
            hostname,
            snapshot->architecture,
            model,
            snapshot->logical_cores,
            snapshot->mem_total_kb,
            snapshot->mem_available_kb,
            safety_score,
            pressure_score,
            risk,
            governor,
            swappiness,
            qos,
            recommendation
        );
        if (n <= 0 || (size_t)n >= sizeof(out)) {
            return -1;
        }
        return set_buffer(buffer, out);
    }

    int n = snprintf(
        out,
        sizeof(out),
        "{\n"
        "  \"policy_name\": \"%s\",\n"
        "  \"command\": \"%s\",\n"
        "  \"created_at\": \"%s\",\n"
        "  \"mode\": \"%s\",\n"
        "  \"goal\": \"%s\",\n"
        "  \"query\": \"%s\",\n"
        "  \"system\": {\n"
        "    \"hostname\": \"%s\",\n"
        "    \"architecture\": \"%s\",\n"
        "    \"kernel\": \"%s\"\n"
        "  },\n"
        "  \"hardware\": {\n"
        "    \"cpu_model\": \"%s\",\n"
        "    \"logical_cores\": %d,\n"
        "    \"memory_total_kb\": %ld,\n"
        "    \"memory_available_kb\": %ld,\n"
        "    \"fingerprint\": \"%s\"\n"
        "  },\n"
        "  \"heuristics\": {\n"
        "    \"safety_score\": %d,\n"
        "    \"pressure_score\": %d,\n"
        "    \"cpu_pressure_hint\": %d,\n"
        "    \"risk_level\": \"%s\"\n"
        "  },\n"
        "  \"tuning\": {\n"
        "    \"cpu_governor\": \"%s\",\n"
        "    \"memory_swappiness\": %s,\n"
        "    \"network_qos\": \"%s\"\n"
        "  },\n"
        "  \"actions\": [\n"
        "    \"evaluate thermal and power safety limits\",\n"
        "    \"apply workload-aware tuning profile\",\n"
        "    \"record decision in optimization history\"\n"
        "  ],\n"
        "  \"recommendation\": \"%s\"\n"
        "}\n",
        policy_name,
        command,
        snapshot->collected_at,
        safe_mode,
        safe_goal,
        safe_query,
        hostname,
        snapshot->architecture,
        snapshot->kernel,
        model,
        snapshot->logical_cores,
        snapshot->mem_total_kb,
        snapshot->mem_available_kb,
        snapshot->fingerprint,
        safety_score,
        pressure_score,
        cpu_pressure_hint,
        risk,
        governor,
        swappiness,
        qos,
        recommendation
    );

    if (n <= 0 || (size_t)n >= sizeof(out)) {
        return -1;
    }
    return set_buffer(buffer, out);
}