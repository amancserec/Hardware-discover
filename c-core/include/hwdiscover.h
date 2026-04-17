#ifndef HWDISCOVER_H
#define HWDISCOVER_H

#include <stddef.h>

#define HWDISCOVER_STR_SMALL 64
#define HWDISCOVER_STR_MEDIUM 256
#define HWDISCOVER_STR_LARGE 1024
#define HWDISCOVER_JSON_CAPACITY 32768

typedef struct {
    char architecture[HWDISCOVER_STR_SMALL];
    char model[HWDISCOVER_STR_MEDIUM];
    int logical_cores;
    long mem_total_kb;
    long mem_available_kb;
    char hostname[HWDISCOVER_STR_MEDIUM];
    char kernel[HWDISCOVER_STR_MEDIUM];
    char collected_at[HWDISCOVER_STR_SMALL];
    char fingerprint[HWDISCOVER_STR_SMALL];
} hw_snapshot;

typedef struct {
    char *data;
    size_t length;
    size_t capacity;
} hw_buffer;

int hw_collect_snapshot(hw_snapshot *out);
void hw_snapshot_fingerprint(hw_snapshot *snapshot);
int hw_snapshot_to_json(const hw_snapshot *snapshot, hw_buffer *buffer);
void hw_buffer_free(hw_buffer *buffer);

int hw_db_init(const char *db_path);
int hw_db_save_snapshot(const char *db_path, const hw_snapshot *snapshot, const char *json_payload);
int hw_db_load_latest_snapshot_json(const char *db_path, hw_buffer *buffer);
int hw_db_save_baseline(const char *db_path, const char *component, const char *payload_json);
int hw_db_load_baselines_json(const char *db_path, hw_buffer *buffer);
int hw_db_append_history(const char *db_path, const char *kind, const char *payload_json);
int hw_db_load_history_json(const char *db_path, int limit, hw_buffer *buffer);

int hw_build_policy_output(
    const hw_snapshot *snapshot,
    const char *command,
    const char *mode,
    const char *goal,
    const char *query,
    const char *format,
    hw_buffer *buffer
);

int hw_run_api_server(const char *bind_address, const char *db_path);
int hw_openrouter_check(const char *format, hw_buffer *buffer);

#endif