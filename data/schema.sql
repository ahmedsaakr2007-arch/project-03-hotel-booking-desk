-- StayDesk - Hotel Booking Desk
-- Data tier schema (SQLite). 3 related tables: rooms, guests, reservations.

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS housekeeping_tasks;
DROP TABLE IF EXISTS favorites;
DROP TABLE IF EXISTS reviews;
DROP TABLE IF EXISTS payments;
DROP TABLE IF EXISTS reservation_extras;
DROP TABLE IF EXISTS extras;
DROP TABLE IF EXISTS promo_codes;
DROP TABLE IF EXISTS seasons;
DROP TABLE IF EXISTS room_amenities;
DROP TABLE IF EXISTS amenities;
DROP TABLE IF EXISTS reservations;
DROP TABLE IF EXISTS rate_plans;
DROP TABLE IF EXISTS guests;
DROP TABLE IF EXISTS rooms;

CREATE TABLE rooms (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    number          TEXT    NOT NULL UNIQUE,
    type            TEXT    NOT NULL CHECK (type IN ('Single', 'Double', 'Suite')),
    price_per_night REAL    NOT NULL CHECK (price_per_night > 0),
    status          TEXT    NOT NULL DEFAULT 'available'
                    CHECK (status IN ('available', 'maintenance', 'cleaning')),
    floor           INTEGER NOT NULL DEFAULT 1,
    capacity        INTEGER NOT NULL DEFAULT 2 CHECK (capacity BETWEEN 1 AND 8),
    beds            TEXT    NOT NULL DEFAULT '1 double bed',
    size_m2         INTEGER NOT NULL DEFAULT 24,
    view            TEXT    NOT NULL DEFAULT 'City',
    theme           TEXT    NOT NULL DEFAULT 'sea',     -- picture style of the photo card
    title           TEXT    NOT NULL DEFAULT '',
    description     TEXT    NOT NULL DEFAULT ''
);

CREATE TABLE guests (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    name      TEXT    NOT NULL,
    phone     TEXT    NOT NULL,
    id_number TEXT    NOT NULL,
    email     TEXT    NOT NULL DEFAULT '',
    country   TEXT    NOT NULL DEFAULT 'Egypt',
    points    INTEGER NOT NULL DEFAULT 0 CHECK (points >= 0),
    notes     TEXT    NOT NULL DEFAULT '',
    owner     TEXT    NOT NULL DEFAULT '',  -- '' = the demo's own data, else a visitor id
    CHECK (length(trim(name)) > 1),
    CHECK (length(phone) BETWEEN 8 AND 15)
);

CREATE TABLE rate_plans (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    name      TEXT    NOT NULL UNIQUE,
    includes  TEXT    NOT NULL DEFAULT '',      -- what the plan covers, in plain words
    per_night REAL    NOT NULL DEFAULT 0 CHECK (per_night >= 0)
);

CREATE TABLE reservations (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    room_id    INTEGER NOT NULL REFERENCES rooms(id)  ON DELETE RESTRICT,
    guest_id   INTEGER NOT NULL REFERENCES guests(id) ON DELETE RESTRICT,
    check_in   TEXT    NOT NULL,          -- 'YYYY-MM-DD'
    check_out  TEXT    NOT NULL,          -- 'YYYY-MM-DD', checkout day is free
    nights     INTEGER NOT NULL CHECK (nights BETWEEN 1 AND 30),
    total      REAL    NOT NULL CHECK (total >= 0),
    status     TEXT    NOT NULL DEFAULT 'booked'
               CHECK (status IN ('booked', 'checked_in', 'checked_out', 'cancelled')),
    created_at TEXT    NOT NULL DEFAULT (datetime('now')),
    adults     INTEGER NOT NULL DEFAULT 1 CHECK (adults >= 1),
    children   INTEGER NOT NULL DEFAULT 0 CHECK (children >= 0),
    source     TEXT    NOT NULL DEFAULT 'desk' CHECK (source IN ('desk', 'web', 'phone', 'agency')),
    promo_code TEXT    NOT NULL DEFAULT '',
    discount   REAL    NOT NULL DEFAULT 0 CHECK (discount >= 0),
    requests   TEXT    NOT NULL DEFAULT '',
    plan_id       INTEGER REFERENCES rate_plans(id),   -- the rate plan the stay was sold on
    plan_name     TEXT    NOT NULL DEFAULT '',          -- kept on the stay, so an old booking keeps its plan
    plan_includes TEXT    NOT NULL DEFAULT '',
    plan_total    REAL    NOT NULL DEFAULT 0 CHECK (plan_total >= 0),
    owner         TEXT    NOT NULL DEFAULT '',   -- '' = the demo's own data, else a visitor id
    CHECK (check_out > check_in)
);

-- Overlap lookup is the hottest query: room + dates + live status
CREATE INDEX idx_res_room ON reservations (room_id, check_in, check_out, status);
CREATE INDEX idx_res_dates ON reservations (check_in, check_out);

-- ------------------------------------------------------------ version 2 tables
CREATE TABLE amenities (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    name  TEXT NOT NULL UNIQUE,
    icon  TEXT NOT NULL DEFAULT 'star'
);

CREATE TABLE room_amenities (
    room_id    INTEGER NOT NULL REFERENCES rooms(id)     ON DELETE CASCADE,
    amenity_id INTEGER NOT NULL REFERENCES amenities(id) ON DELETE CASCADE,
    PRIMARY KEY (room_id, amenity_id)
);

CREATE TABLE seasons (                       -- price multiplier for a date range
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL,
    start_day  TEXT NOT NULL,
    end_day    TEXT NOT NULL,
    multiplier REAL NOT NULL CHECK (multiplier BETWEEN 0.5 AND 3),
    CHECK (end_day >= start_day)
);

CREATE TABLE promo_codes (
    code        TEXT PRIMARY KEY,
    percent     INTEGER NOT NULL CHECK (percent BETWEEN 1 AND 60),
    valid_from  TEXT NOT NULL,
    valid_to    TEXT NOT NULL,
    min_nights  INTEGER NOT NULL DEFAULT 1 CHECK (min_nights >= 1),
    uses_left   INTEGER NOT NULL DEFAULT 100 CHECK (uses_left >= 0)
);

CREATE TABLE extras (                        -- services sold on top of the room
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    name  TEXT NOT NULL UNIQUE,
    price REAL NOT NULL CHECK (price >= 0),
    per   TEXT NOT NULL DEFAULT 'stay' CHECK (per IN ('stay', 'night', 'person')),
    icon  TEXT NOT NULL DEFAULT 'star'
);

CREATE TABLE reservation_extras (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    reservation_id INTEGER NOT NULL REFERENCES reservations(id) ON DELETE CASCADE,
    extra_id       INTEGER NOT NULL REFERENCES extras(id),
    quantity       INTEGER NOT NULL CHECK (quantity BETWEEN 1 AND 20),
    amount         REAL NOT NULL CHECK (amount >= 0),
    added_at       TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE payments (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    reservation_id INTEGER NOT NULL REFERENCES reservations(id) ON DELETE CASCADE,
    amount         REAL NOT NULL CHECK (amount > 0),
    method         TEXT NOT NULL CHECK (method IN ('cash', 'card', 'transfer')),
    kind           TEXT NOT NULL DEFAULT 'payment' CHECK (kind IN ('deposit', 'payment', 'refund')),
    paid_at        TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE reviews (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    reservation_id INTEGER NOT NULL UNIQUE REFERENCES reservations(id) ON DELETE CASCADE,
    room_id        INTEGER NOT NULL REFERENCES rooms(id),
    guest_id       INTEGER NOT NULL REFERENCES guests(id),
    rating         INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 10),
    comment        TEXT NOT NULL DEFAULT '',
    created_at     TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE favorites (
    guest_id INTEGER NOT NULL REFERENCES guests(id) ON DELETE CASCADE,
    room_id  INTEGER NOT NULL REFERENCES rooms(id)  ON DELETE CASCADE,
    PRIMARY KEY (guest_id, room_id)
);

CREATE TABLE housekeeping_tasks (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    room_id    INTEGER NOT NULL REFERENCES rooms(id) ON DELETE CASCADE,
    kind       TEXT NOT NULL CHECK (kind IN ('cleaning', 'inspection', 'repair', 'turndown')),
    status     TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'doing', 'done')),
    assignee   TEXT NOT NULL DEFAULT '',
    note       TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    done_at    TEXT
);
CREATE INDEX idx_hk_room ON housekeeping_tasks (room_id, status);
CREATE INDEX idx_rev_room ON reviews (room_id);

-- One guest record per id number per visitor: two visitors may type the same
-- passport number without colliding.
CREATE UNIQUE INDEX IF NOT EXISTS ux_guests_id_owner ON guests(id_number, owner);
