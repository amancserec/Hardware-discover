#include "hwdiscover.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#ifdef _WIN32
#include <winsock2.h>
#include <ws2tcpip.h>
typedef int socklen_compat;
#else
#include <arpa/inet.h>
#include <netinet/in.h>
#include <sys/socket.h>
#include <unistd.h>
typedef socklen_t socklen_compat;
#endif

static void close_socket_compat(int fd) {
#ifdef _WIN32
    closesocket(fd);
#else
    close(fd);
#endif
}

static int init_socket_runtime(void) {
#ifdef _WIN32
    WSADATA wsa;
    return WSAStartup(MAKEWORD(2, 2), &wsa) == 0 ? 0 : -1;
#else
    return 0;
#endif
}

static void shutdown_socket_runtime(void) {
#ifdef _WIN32
    WSACleanup();
#endif
}

static int parse_bind(const char *bind, char *host, size_t host_size, int *port_out) {
    if (bind == NULL || host == NULL || port_out == NULL) return -1;
    const char *colon = strrchr(bind, ':');
    if (colon == NULL) return -1;

    size_t host_len = (size_t)(colon - bind);
    if (host_len == 0 || host_len >= host_size) return -1;
    memcpy(host, bind, host_len);
    host[host_len] = '\0';

    int port = atoi(colon + 1);
    if (port <= 0 || port > 65535) return -1;
    *port_out = port;
    return 0;
}

static int write_http_with_type(int client_fd, int status_code, const char *status_text, const char *content_type, const char *body) {
    char header[512];
    size_t body_len = body != NULL ? strlen(body) : 0;
    int header_len = snprintf(
        header,
        sizeof(header),
        "HTTP/1.1 %d %s\r\n"
        "Content-Type: %s\r\n"
        "Content-Length: %zu\r\n"
        "Connection: close\r\n"
        "\r\n",
        status_code,
        status_text,
        content_type,
        body_len
    );
    if (header_len <= 0 || (size_t)header_len >= sizeof(header)) return -1;

    send(client_fd, header, (int)header_len, 0);
    if (body_len > 0) {
        send(client_fd, body, (int)body_len, 0);
    }
    return 0;
}

static int write_http_json(int client_fd, int status_code, const char *status_text, const char *body) {
    return write_http_with_type(client_fd, status_code, status_text, "application/json", body);
}

static int load_or_collect_json(const char *db_path, hw_snapshot *snapshot, hw_buffer *json_out) {
    if (snapshot == NULL || json_out == NULL) return -1;
    if (hw_collect_snapshot(snapshot) != 0) return -1;
    hw_snapshot_fingerprint(snapshot);

    if (hw_snapshot_to_json(snapshot, json_out) != 0) return -1;
    hw_db_init(db_path);
    hw_db_save_snapshot(db_path, snapshot, json_out->data);
    return 0;
}

static const char *query_value(const char *query, const char *key, char *out, size_t out_size) {
    out[0] = '\0';
    if (query == NULL || key == NULL) return NULL;

    size_t key_len = strlen(key);
    const char *q = query;
    while (*q != '\0') {
        if (strncmp(q, key, key_len) == 0 && q[key_len] == '=') {
            const char *value_start = q + key_len + 1;
            const char *value_end = strchr(value_start, '&');
            if (value_end == NULL) value_end = value_start + strlen(value_start);
            size_t len = (size_t)(value_end - value_start);
            if (len >= out_size) len = out_size - 1;
            memcpy(out, value_start, len);
            out[len] = '\0';
            return out;
        }
        const char *next = strchr(q, '&');
        if (next == NULL) break;
        q = next + 1;
    }
    return NULL;
}

static void split_url(const char *url, char *path_out, size_t path_size, char *query_out, size_t query_size) {
    const char *qmark = strchr(url, '?');
    if (qmark == NULL) {
        snprintf(path_out, path_size, "%s", url);
        query_out[0] = '\0';
        return;
    }
    size_t path_len = (size_t)(qmark - url);
    if (path_len >= path_size) path_len = path_size - 1;
    memcpy(path_out, url, path_len);
    path_out[path_len] = '\0';
    snprintf(query_out, query_size, "%s", qmark + 1);
}

static void render_status_json(const hw_snapshot *snapshot, char *out, size_t out_size) {
    snprintf(
        out,
        out_size,
        "{\"fingerprint\":\"%s\",\"collected_at\":\"%s\",\"alerts\":[]}",
        snapshot->fingerprint,
        snapshot->collected_at
    );
}

static int route_policy(int client_fd, const hw_snapshot *snapshot, const char *policy_command, const char *query) {
    hw_buffer out = {0};
    char mode[64] = "balanced";
    char goal[64] = "productivity";
    char prompt[128] = "";

    query_value(query, "mode", mode, sizeof(mode));
    query_value(query, "goal", goal, sizeof(goal));
    query_value(query, "prompt", prompt, sizeof(prompt));

    if (strcmp(policy_command, "cpuopt") == 0 && mode[0] == '\0') snprintf(mode, sizeof(mode), "performance");
    if (strcmp(policy_command, "timecontrol") == 0 && mode[0] == '\0') snprintf(mode, sizeof(mode), "focus");
    if (strcmp(policy_command, "inputcontrol") == 0 && mode[0] == '\0') snprintf(mode, sizeof(mode), "focus");
    if (strcmp(policy_command, "ai") == 0 && goal[0] == '\0') snprintf(goal, sizeof(goal), "general");

    if (mode[0] == '\0') snprintf(mode, sizeof(mode), "balanced");
    if (goal[0] == '\0') snprintf(goal, sizeof(goal), "productivity");

    if (hw_build_policy_output(snapshot, policy_command, mode, goal, prompt, "json", &out) != 0) {
        write_http_json(client_fd, 500, "Internal Server Error", "{\"error\":\"policy_failed\"}");
        return -1;
    }

    write_http_json(client_fd, 200, "OK", out.data);
    hw_buffer_free(&out);
    return 0;
}

static const char *map_get_policy_path(const char *path) {
    if (strcmp(path, "/api/v1/platform-profile") == 0) return "platform-profile";
    if (strcmp(path, "/api/v1/kernel-config") == 0) return "kconfig";
    if (strcmp(path, "/api/v1/cpu-policy") == 0) return "cpuopt";
    if (strcmp(path, "/api/v1/memory-policy") == 0) return "memoryopt";
    if (strcmp(path, "/api/v1/application-policy") == 0) return "appcompat";
    if (strcmp(path, "/api/v1/unified-resource-policy") == 0) return "unified-resource";
    if (strcmp(path, "/api/v1/launcher-policy") == 0) return "launcher";
    if (strcmp(path, "/api/v1/security-policy") == 0) return "security";
    if (strcmp(path, "/api/v1/resource-policy") == 0) return "resource-control";
    if (strcmp(path, "/api/v1/boot-config") == 0) return "bootconfig";
    if (strcmp(path, "/api/v1/secure-boot") == 0) return "secureboot";
    if (strcmp(path, "/api/v1/input-policy") == 0) return "inputcontrol";
    if (strcmp(path, "/api/v1/network-policy") == 0) return "networkstack";
    if (strcmp(path, "/api/v1/time-policy") == 0) return "timecontrol";
    if (strcmp(path, "/api/v1/ai-assistant") == 0) return "ai";
    return NULL;
}

static const char *map_post_policy_path(const char *path) {
    if (strcmp(path, "/api/v1/optimize") == 0) return "optimize";
    if (strcmp(path, "/api/v1/cpu-control") == 0) return "cpuopt";
    if (strcmp(path, "/api/v1/memory-control") == 0) return "memoryopt";
    if (strcmp(path, "/api/v1/application-control") == 0) return "appcompat";
    if (strcmp(path, "/api/v1/unified-resource-control") == 0) return "unified-resource";
    if (strcmp(path, "/api/v1/launcher-control") == 0) return "launcher";
    if (strcmp(path, "/api/v1/security-control") == 0) return "security";
    if (strcmp(path, "/api/v1/ai-control") == 0) return "ai";
    if (strcmp(path, "/api/v1/resource-rebalance") == 0) return "resource-control";
    if (strcmp(path, "/api/v1/input-control") == 0) return "inputcontrol";
    if (strcmp(path, "/api/v1/network-control") == 0) return "networkstack";
    if (strcmp(path, "/api/v1/time-control") == 0) return "timecontrol";
    return NULL;
}

static void handle_request(int client_fd, const char *db_path, const char *method, const char *url) {
    hw_snapshot snapshot;
    hw_buffer snapshot_json = {0};
    char path[1024];
    char query[2048];

    split_url(url, path, sizeof(path), query, sizeof(query));

    if (strcmp(method, "GET") == 0 && strcmp(path, "/api/v1/health") == 0) {
        write_http_json(client_fd, 200, "OK", "{\"status\":\"ok\",\"service\":\"hwdiscover-c\"}");
        return;
    }

    if (strcmp(method, "GET") == 0 && strcmp(path, "/api/v1/inventory") == 0) {
        if (load_or_collect_json(db_path, &snapshot, &snapshot_json) != 0) {
            write_http_json(client_fd, 500, "Internal Server Error", "{\"error\":\"snapshot_failed\"}");
            return;
        }
        write_http_json(client_fd, 200, "OK", snapshot_json.data);
        hw_buffer_free(&snapshot_json);
        return;
    }

    if (strcmp(method, "POST") == 0 && strcmp(path, "/api/v1/rescan") == 0) {
        if (load_or_collect_json(db_path, &snapshot, &snapshot_json) != 0) {
            write_http_json(client_fd, 500, "Internal Server Error", "{\"error\":\"rescan_failed\"}");
            return;
        }
        write_http_json(client_fd, 200, "OK", snapshot_json.data);
        hw_buffer_free(&snapshot_json);
        return;
    }

    if (load_or_collect_json(db_path, &snapshot, &snapshot_json) != 0) {
        write_http_json(client_fd, 500, "Internal Server Error", "{\"error\":\"snapshot_failed\"}");
        return;
    }
    hw_buffer_free(&snapshot_json);

    if (strcmp(method, "GET") == 0 && strcmp(path, "/api/v1/status") == 0) {
        char body[512];
        render_status_json(&snapshot, body, sizeof(body));
        write_http_json(client_fd, 200, "OK", body);
        return;
    }

    if (strcmp(method, "GET") == 0 && strcmp(path, "/api/v1/baselines") == 0) {
        hw_buffer baselines = {0};
        if (hw_db_load_baselines_json(db_path, &baselines) != 0) {
            write_http_json(client_fd, 500, "Internal Server Error", "{\"error\":\"baselines_failed\"}");
            return;
        }
        write_http_json(client_fd, 200, "OK", baselines.data);
        hw_buffer_free(&baselines);
        return;
    }

    if (strcmp(method, "GET") == 0 && strcmp(path, "/api/v1/learning") == 0) {
        hw_buffer history = {0};
        if (hw_db_load_history_json(db_path, 50, &history) != 0) {
            write_http_json(client_fd, 500, "Internal Server Error", "{\"error\":\"learning_failed\"}");
            return;
        }
        write_http_json(client_fd, 200, "OK", history.data);
        hw_buffer_free(&history);
        return;
    }

    if (strcmp(method, "GET") == 0) {
        const char *policy_command = map_get_policy_path(path);
        if (policy_command != NULL) {
            route_policy(client_fd, &snapshot, policy_command, query);
            return;
        }
    }

    if (strcmp(method, "POST") == 0) {
        const char *policy_command = map_post_policy_path(path);
        if (policy_command != NULL) {
            route_policy(client_fd, &snapshot, policy_command, query);
            return;
        }
    }

    write_http_json(client_fd, 404, "Not Found", "{\"error\":\"not_found\"}");
}

int hw_run_api_server(const char *bind_address, const char *db_path) {
    char host[128];
    int port = 0;

    if (parse_bind(bind_address, host, sizeof(host), &port) != 0) {
        fprintf(stderr, "error: invalid bind address '%s'\n", bind_address != NULL ? bind_address : "");
        return 1;
    }

    if (init_socket_runtime() != 0) {
        fprintf(stderr, "error: failed to initialize socket runtime\n");
        return 1;
    }

    int server_fd = (int)socket(AF_INET, SOCK_STREAM, 0);
    if (server_fd < 0) {
        shutdown_socket_runtime();
        fprintf(stderr, "error: socket creation failed\n");
        return 1;
    }

    int opt = 1;
#ifdef _WIN32
    setsockopt(server_fd, SOL_SOCKET, SO_REUSEADDR, (const char *)&opt, sizeof(opt));
#else
    setsockopt(server_fd, SOL_SOCKET, SO_REUSEADDR, &opt, sizeof(opt));
#endif

    struct sockaddr_in addr;
    memset(&addr, 0, sizeof(addr));
    addr.sin_family = AF_INET;
    addr.sin_port = htons((unsigned short)port);
    if (strcmp(host, "0.0.0.0") == 0) {
        addr.sin_addr.s_addr = INADDR_ANY;
    } else {
        addr.sin_addr.s_addr = inet_addr(host);
    }

    if (bind(server_fd, (struct sockaddr *)&addr, sizeof(addr)) != 0) {
        close_socket_compat(server_fd);
        shutdown_socket_runtime();
        fprintf(stderr, "error: bind failed on %s\n", bind_address);
        return 1;
    }

    if (listen(server_fd, 16) != 0) {
        close_socket_compat(server_fd);
        shutdown_socket_runtime();
        fprintf(stderr, "error: listen failed\n");
        return 1;
    }

    fprintf(stderr, "hwdiscover-c API server listening on http://%s\n", bind_address);

    while (1) {
        struct sockaddr_in client_addr;
        socklen_compat client_len = (socklen_compat)sizeof(client_addr);
        int client_fd = (int)accept(server_fd, (struct sockaddr *)&client_addr, &client_len);
        if (client_fd < 0) {
            continue;
        }

        char request[4096];
        int received = recv(client_fd, request, (int)sizeof(request) - 1, 0);
        if (received <= 0) {
            close_socket_compat(client_fd);
            continue;
        }
        request[received] = '\0';

        char method[16] = {0};
        char url[1024] = {0};
        if (sscanf(request, "%15s %1023s", method, url) == 2) {
            handle_request(client_fd, db_path, method, url);
        } else {
            write_http_json(client_fd, 400, "Bad Request", "{\"error\":\"bad_request\"}");
        }

        close_socket_compat(client_fd);
    }

    close_socket_compat(server_fd);
    shutdown_socket_runtime();
    return 0;
}

