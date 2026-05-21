-- Включаем foreign keys (SQLite по умолчанию выключает)
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

------------------------------------------------------------------------
-- Справочник: коды статусов
------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS status_codes (
    code        TEXT PRIMARY KEY,
    label_ru    TEXT NOT NULL,
    description TEXT
);

------------------------------------------------------------------------
-- Справочник: типы локаций
------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS location_kind (
    name        TEXT PRIMARY KEY,
    label_ru    TEXT NOT NULL,
    description TEXT
);


------------------------------------------------------------------------
-- Master: все локации мира
------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS locations (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    kind            TEXT NOT NULL REFERENCES location_kind(name),
        CHECK (kind IN ('republic','region','settlement','object','moving','liminal')),
    name            TEXT NOT NULL,
    name_alt_json   TEXT,                            -- JSON array альтернативных имён
    parent_id       INTEGER REFERENCES locations(id) ON DELETE RESTRICT,

    -- Точечные координаты (settlement/object/moving — обязательны; republic/region — опц.)
    lat             REAL CHECK (lat IS NULL OR (lat BETWEEN -90 AND 90)),
    lon             REAL CHECK (lon IS NULL OR (lon BETWEEN -180 AND 180)),

    -- Bbox (republic/region — обязательны; объекты с площадью — опц.)
    bbox_min_lat    REAL CHECK (bbox_min_lat IS NULL OR (bbox_min_lat BETWEEN -90 AND 90)),
    bbox_max_lat   REAL CHECK (bbox_max_lat IS NULL OR (bbox_max_lat BETWEEN -90 AND 90)),
    bbox_min_lon    REAL CHECK (bbox_min_lon IS NULL OR (bbox_min_lon BETWEEN -180 AND 180)),
    bbox_max_lon    REAL CHECK (bbox_max_lon IS NULL OR (bbox_max_lon BETWEEN -180 AND 180)),

    -- Метаданные
    is_canonical    INTEGER NOT NULL DEFAULT 1 CHECK (is_canonical IN (0, 1)),
    
    population      INTEGER, -- только для settlement
    notes           TEXT,
    tags_json       TEXT,    -- JSON array тегов: ["zato","anomaly","arctic"]

    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at      TEXT NOT NULL DEFAULT (datetime('now')),
);

CREATE INDEX IF NOT EXISTS idx_loc_parent      ON locations(parent_id);
CREATE INDEX IF NOT EXISTS idx_loc_kind        ON locations(kind);
CREATE INDEX IF NOT EXISTS idx_loc_coords      ON locations(lat, lon);

CREATE TRIGGER IF NOT EXISTS trg_locations_updated_at
AFTER UPDATE ON locations
FOR EACH ROW
BEGIN
    UPDATE locations SET updated_at = datetime('now') WHERE id = NEW.id;
END;

------------------------------------------------------------------------
-- История статусов
------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS location_status_history (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    location_id     INTEGER NOT NULL REFERENCES locations(id) ON DELETE CASCADE,
    status          TEXT NOT NULL REFERENCES status_codes(code),
    valid_from_ts   TEXT NOT NULL,        -- IRL момент записи (ISO 8601)
    valid_to_ts     TEXT,                  -- NULL — открытый период (текущий)
    in_world_from   TEXT,                  -- момент в мире (опционально)
    in_world_to     TEXT,
    reason          TEXT,
    source_event_id TEXT,
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_status_loc       ON location_status_history(location_id);
CREATE INDEX IF NOT EXISTS idx_status_current   ON location_status_history(location_id, valid_to_ts);

------------------------------------------------------------------------
-- История перемещений (только для kind='moving')
------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS moving_history (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    location_id        TEXT NOT NULL REFERENCES locations(id) ON DELETE CASCADE,
    lat                REAL NOT NULL CHECK (lat BETWEEN -90 AND 90),
    lon                REAL NOT NULL CHECK (lon BETWEEN -180 AND 180),
    recorded_ts        TEXT NOT NULL,                  -- IRL
    in_world_ts        TEXT,                            -- в мире
    near_location_id   INTEGER REFERENCES locations(id),
    note               TEXT,
    source_event_id    TEXT
);

CREATE INDEX IF NOT EXISTS idx_movhist_loc_world ON moving_history(location_id, in_world_ts);
CREATE INDEX IF NOT EXISTS idx_movhist_loc_irl   ON moving_history(location_id, recorded_ts);

------------------------------------------------------------------------
-- Слухи / неверифицированные топонимы (галлюцинации нейронок)
------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS rumors (
    id                       TEXT PRIMARY KEY,
    name                     TEXT NOT NULL,
    suspected_kind                     TEXT NOT NULL REFERENCES location_kind(name),
    suspected_parent_id                INTEGER REFERENCES locations(id),
    suspected_lat                      REAL,
    suspected_lon                      REAL,
    mention_count            INTEGER NOT NULL DEFAULT 1,
    first_mention_event_id   TEXT,
    last_mention_event_id    TEXT,
    first_mention_at         TEXT NOT NULL DEFAULT (datetime('now')),
    last_mention_at          TEXT NOT NULL DEFAULT (datetime('now')),
    promoted_to_location_id  TEXT REFERENCES locations(id),
    notes                    TEXT
);

CREATE INDEX IF NOT EXISTS idx_rumors_name      ON rumors(name);
CREATE INDEX IF NOT EXISTS idx_rumors_promoted  ON rumors(promoted_to_location_id);

------------------------------------------------------------------------
-- Произвольные связи между локациями (резонансы, маршруты, отголоски)
------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS location_links (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    src_id      INTEGER NOT NULL REFERENCES locations(id) ON DELETE CASCADE,
    dst_id      INTEGER NOT NULL REFERENCES locations(id) ON DELETE CASCADE,
    link_type   TEXT NOT NULL CHECK (link_type IN
        ('resonance','route_segment','overlay','echo','succession')),
    notes       TEXT,
    created_at  TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (src_id, dst_id, link_type)
);

CREATE INDEX IF NOT EXISTS idx_links_src   ON location_links(src_id, link_type);
CREATE INDEX IF NOT EXISTS idx_links_dst   ON location_links(dst_id, link_type);