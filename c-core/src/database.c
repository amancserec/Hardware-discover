#include "hwdiscover.h"

#include <sqlite3.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

static int open_db(const char *db_path, sqlite3 **db) {
    if (sqlite3_open(db_path, db) != SQLITE_OK) {
        return -1;
    }
    return 0;
}

static int buffer_reserve(hw_buffer *buffer, size_t extra) {
    if (buffer->length + extra + 1 <= buffer->capacity) {
        return 0;
    }

    size_t target = buffer->capacity > 0 ? buffer->capacity : 256;
    while (target < buffer->length + extra + 1) {
        target *= 2;
    }

    char *next = (char *)realloc(buffer->data, target);
    if (next == NULL) return -1;
    buffer->data = next;
    buffer->capacity = target;
    return 0;
}

static int buffer_append(hw_buffer *buffer, const char *text) {
    size_t len = strlen(text);
    if (buffer_reserve(buffer, len) != 0) return -1;
    memcpy(buffer->data + buffer->length, text, len);
    buffer->length += len;
    buffer->data[buffer->length] = '\0';
    return 0;
}

static int buffer_append_char(hw_buffer *buffer, char ch) {
    if (buffer_reserve(buffer, 1) != 0) return -1;
    buffer->data[buffer->length++] = ch;
    buffer->data[buffer->length] = '\0';
    return 0;
}

static int buffer_append_json_escaped(hw_buffer *buffer, const char *text) {
    for (size_t i = 0; text != NULL && text[i] != '\0'; i++) {
        char c = text[i];
        if (c == '"' || c == '\\') {
            if (buffer_append_char(buffer, '\\') != 0) return -1;
            if (buffer_append_char(buffer, c) != 0) return -1;
        } else if (c == '\n') {
            if (buffer_append(buffer, "\\n") != 0) return -1;
        } else if (c == '\r') {
            if (buffer_append(buffer, "\\r") != 0) return -1;
        } else if (c == '\t') {
            if (buffer_append(buffer, "\\t") != 0) return -1;
        } else {
            if (buffer_append_char(buffer, c) != 0) return -1;
        }
    }
    return 0;
}

static void now_utc(char *out, size_t out_size) {
    time_t now = time(NULL);
    struct tm tm_utc;
#ifdef _WIN32
    if (gmtime_s(&tm_utc, &now) == 0) {
        strftime(out, out_size, "%Y-%m-%dT%H:%M:%SZ", &tm_utc);
    } else {
        snprintf(out, out_size, "1970-01-01T00:00:00Z");
    }
#else
    if (gmtime_r(&now, &tm_utc) != NULL) {
        strftime(out, out_size, "%Y-%m-%dT%H:%M:%SZ", &tm_utc);
    } else {
        snprintf(out, out_size, "1970-01-01T00:00:00Z");
    }
#endif
}

int hw_db_init(const char *db_path) {
    sqlite3 *db = NULL;
    if (open_db(db_path, &db) != 0) {
        return -1;
    }

    const char *schema_sql =
        "CREATE TABLE IF NOT EXISTS snapshots ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT,"
        "fingerprint TEXT NOT NULL,"
        "collected_at TEXT NOT NULL,"
        "payload_json TEXT NOT NULL"
        ");"
        "CREATE INDEX IF NOT EXISTS idx_snapshots_collected_at ON snapshots(collected_at);"
        "CREATE TABLE IF NOT EXISTS baselines ("
        "component TEXT PRIMARY KEY,"
        "updated_at TEXT NOT NULL,"
        "payload_json TEXT NOT NULL"
        ");"
        "CREATE TABLE IF NOT EXISTS history ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT,"
        "kind TEXT NOT NULL,"
        "created_at TEXT NOT NULL,"
        "payload_json TEXT NOT NULL"
        ");"
        "CREATE INDEX IF NOT EXISTS idx_history_created_at ON history(created_at);";

    char *error = NULL;
    int rc = sqlite3_exec(db, schema_sql, NULL, NULL, &error);
    if (rc != SQLITE_OK) {
        sqlite3_free(error);
        sqlite3_close(db);
        return -1;
    }

    sqlite3_close(db);
    return 0;
}

int hw_db_save_snapshot(const char *db_path, const hw_snapshot *snapshot, const char *json_payload) {
    if (snapshot == NULL || json_payload == NULL) {
        return -1;
    }

    sqlite3 *db = NULL;
    if (open_db(db_path, &db) != 0) {
        return -1;
    }

    const char *insert_sql =
        "INSERT INTO snapshots (fingerprint, collected_at, payload_json) VALUES (?, ?, ?);";

    sqlite3_stmt *stmt = NULL;
    if (sqlite3_prepare_v2(db, insert_sql, -1, &stmt, NULL) != SQLITE_OK) {
        sqlite3_close(db);
        return -1;
    }

    sqlite3_bind_text(stmt, 1, snapshot->fingerprint, -1, SQLITE_STATIC);
    sqlite3_bind_text(stmt, 2, snapshot->collected_at, -1, SQLITE_STATIC);
    sqlite3_bind_text(stmt, 3, json_payload, -1, SQLITE_STATIC);

    int rc = sqlite3_step(stmt);
    sqlite3_finalize(stmt);
    sqlite3_close(db);

    return rc == SQLITE_DONE ? 0 : -1;
}

int hw_db_save_baseline(const char *db_path, const char *component, const char *payload_json) {
    if (component == NULL || payload_json == NULL) return -1;

    sqlite3 *db = NULL;
    if (open_db(db_path, &db) != 0) return -1;

    char updated_at[HWDISCOVER_STR_SMALL];
    now_utc(updated_at, sizeof(updated_at));

    const char *sql =
        "INSERT INTO baselines (component, updated_at, payload_json) VALUES (?, ?, ?) "
        "ON CONFLICT(component) DO UPDATE SET updated_at=excluded.updated_at, payload_json=excluded.payload_json;";

    sqlite3_stmt *stmt = NULL;
    if (sqlite3_prepare_v2(db, sql, -1, &stmt, NULL) != SQLITE_OK) {
        sqlite3_close(db);
        return -1;
    }

    sqlite3_bind_text(stmt, 1, component, -1, SQLITE_STATIC);
    sqlite3_bind_text(stmt, 2, updated_at, -1, SQLITE_STATIC);
    sqlite3_bind_text(stmt, 3, payload_json, -1, SQLITE_STATIC);

    int rc = sqlite3_step(stmt);
    sqlite3_finalize(stmt);
    sqlite3_close(db);
    return rc == SQLITE_DONE ? 0 : -1;
}

int hw_db_append_history(const char *db_path, const char *kind, const char *payload_json) {
    if (kind == NULL || payload_json == NULL) return -1;

    sqlite3 *db = NULL;
    if (open_db(db_path, &db) != 0) return -1;

    char created_at[HWDISCOVER_STR_SMALL];
    now_utc(created_at, sizeof(created_at));

    const char *sql = "INSERT INTO history (kind, created_at, payload_json) VALUES (?, ?, ?);";
    sqlite3_stmt *stmt = NULL;
    if (sqlite3_prepare_v2(db, sql, -1, &stmt, NULL) != SQLITE_OK) {
        sqlite3_close(db);
        return -1;
    }

    sqlite3_bind_text(stmt, 1, kind, -1, SQLITE_STATIC);
    sqlite3_bind_text(stmt, 2, created_at, -1, SQLITE_STATIC);
    sqlite3_bind_text(stmt, 3, payload_json, -1, SQLITE_STATIC);

    int rc = sqlite3_step(stmt);
    sqlite3_finalize(stmt);
    sqlite3_close(db);
    return rc == SQLITE_DONE ? 0 : -1;
}

int hw_db_load_latest_snapshot_json(const char *db_path, hw_buffer *buffer) {
    if (buffer == NULL) {
        return -1;
    }

    sqlite3 *db = NULL;
    if (open_db(db_path, &db) != 0) {
        return -1;
    }

    const char *query_sql =
        "SELECT payload_json FROM snapshots ORDER BY collected_at DESC, id DESC LIMIT 1;";

    sqlite3_stmt *stmt = NULL;
    if (sqlite3_prepare_v2(db, query_sql, -1, &stmt, NULL) != SQLITE_OK) {
        sqlite3_close(db);
        return -1;
    }

    int rc = sqlite3_step(stmt);
    if (rc != SQLITE_ROW) {
        sqlite3_finalize(stmt);
        sqlite3_close(db);
        return -1;
    }

    const unsigned char *text = sqlite3_column_text(stmt, 0);
    size_t len = text != NULL ? strlen((const char *)text) : 0;

    buffer->capacity = len + 1;
    buffer->length = len;
    buffer->data = (char *)calloc(buffer->capacity, sizeof(char));
    if (buffer->data == NULL) {
        sqlite3_finalize(stmt);
        sqlite3_close(db);
        return -1;
    }

    if (len > 0) {
        memcpy(buffer->data, text, len);
    }
    buffer->data[len] = '\0';

    sqlite3_finalize(stmt);
    sqlite3_close(db);
    return 0;
}

int hw_db_load_baselines_json(const char *db_path, hw_buffer *buffer) {
    if (buffer == NULL) return -1;

    sqlite3 *db = NULL;
    if (open_db(db_path, &db) != 0) return -1;

    const char *sql = "SELECT component, payload_json FROM baselines ORDER BY component;";
    sqlite3_stmt *stmt = NULL;
    if (sqlite3_prepare_v2(db, sql, -1, &stmt, NULL) != SQLITE_OK) {
        sqlite3_close(db);
        return -1;
    }

    memset(buffer, 0, sizeof(*buffer));
    if (buffer_append_char(buffer, '{') != 0) {
        sqlite3_finalize(stmt);
        sqlite3_close(db);
        return -1;
    }

    int first = 1;
    while (sqlite3_step(stmt) == SQLITE_ROW) {
        const char *component = (const char *)sqlite3_column_text(stmt, 0);
        const char *payload = (const char *)sqlite3_column_text(stmt, 1);
        if (!first) {
            if (buffer_append_char(buffer, ',') != 0) break;
        }
        first = 0;
        if (buffer_append_char(buffer, '"') != 0) break;
        if (buffer_append_json_escaped(buffer, component != NULL ? component : "") != 0) break;
        if (buffer_append(buffer, "\":") != 0) break;
        if (buffer_append(buffer, payload != NULL ? payload : "{}") != 0) break;
    }

    if (buffer_append_char(buffer, '}') != 0) {
        sqlite3_finalize(stmt);
        sqlite3_close(db);
        hw_buffer_free(buffer);
        return -1;
    }

    sqlite3_finalize(stmt);
    sqlite3_close(db);
    return 0;
}

int hw_db_load_history_json(const char *db_path, int limit, hw_buffer *buffer) {
    if (buffer == NULL) return -1;
    if (limit <= 0) limit = 50;

    sqlite3 *db = NULL;
    if (open_db(db_path, &db) != 0) return -1;

    const char *sql =
        "SELECT kind, created_at, payload_json FROM history ORDER BY id DESC LIMIT ?;";

    sqlite3_stmt *stmt = NULL;
    if (sqlite3_prepare_v2(db, sql, -1, &stmt, NULL) != SQLITE_OK) {
        sqlite3_close(db);
        return -1;
    }
    sqlite3_bind_int(stmt, 1, limit);

    memset(buffer, 0, sizeof(*buffer));
    if (buffer_append_char(buffer, '[') != 0) {
        sqlite3_finalize(stmt);
        sqlite3_close(db);
        return -1;
    }

    int first = 1;
    while (sqlite3_step(stmt) == SQLITE_ROW) {
        const char *kind = (const char *)sqlite3_column_text(stmt, 0);
        const char *created_at = (const char *)sqlite3_column_text(stmt, 1);
        const char *payload = (const char *)sqlite3_column_text(stmt, 2);

        if (!first) {
            if (buffer_append_char(buffer, ',') != 0) break;
        }
        first = 0;

        if (buffer_append(buffer, "{\"kind\":\"") != 0) break;
        if (buffer_append_json_escaped(buffer, kind != NULL ? kind : "") != 0) break;
        if (buffer_append(buffer, "\",\"created_at\":\"") != 0) break;
        if (buffer_append_json_escaped(buffer, created_at != NULL ? created_at : "") != 0) break;
        if (buffer_append(buffer, "\",\"payload\":") != 0) break;
        if (buffer_append(buffer, payload != NULL ? payload : "{}") != 0) break;
        if (buffer_append_char(buffer, '}') != 0) break;
    }

    if (buffer_append_char(buffer, ']') != 0) {
        sqlite3_finalize(stmt);
        sqlite3_close(db);
        hw_buffer_free(buffer);
        return -1;
    }

    sqlite3_finalize(stmt);
    sqlite3_close(db);
    return 0;
}
