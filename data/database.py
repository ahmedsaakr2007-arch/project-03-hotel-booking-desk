"""Data tier: every SQL statement of StayDesk lives here."""

from __future__ import annotations

import os
import sqlite3
import sys

try:  # the hosted demo talks to Turso; the desktop build never has it
    import store  # type: ignore
except Exception:  # pragma: no cover - frozen build without store.py
    store = None

def remote_database() -> bool:
    """True when the app is talking to the shared Turso database, not a local file.

    Set TURSO_DATABASE_URL and TURSO_AUTH_TOKEN and every query goes over HTTPS to
    one database that all serverless instances share. Unset, nothing changes: a
    local SQLite file, the same code path the desktop build has always used.
    """
    return store is not None and store.enabled()

if getattr(sys, "frozen", False):
    _RESOURCE_DIR = getattr(sys, "_MEIPASS")
    _RUN_DIR = os.path.dirname(sys.executable)
else:
    _RESOURCE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    _RUN_DIR = _RESOURCE_DIR

BASE_DIR = _RESOURCE_DIR
SCHEMA_PATH = os.path.join(_RESOURCE_DIR, "data", "schema.sql")
DEFAULT_DB = os.environ.get("APP_DB") or os.path.join(_RUN_DIR, "staydesk.db")

LIVE = ("booked", "checked_in")


class Database:
    def __init__(self, path: str | None = None):
        self.path = path or DEFAULT_DB
        self._conn: sqlite3.Connection | None = None

    def _vis(self) -> str:
        """The visitor making this request; '' when nobody is signed in."""
        try:
            import tenancy
        except Exception:
            return ""
        return tenancy.current()

    def connect(self) -> sqlite3.Connection:
        if self._conn is None:
            if store is not None and store.enabled():
                # Hosted demo: one Turso database, reached over HTTPS with a
                # server-side token. Same SQL, same call sites.
                self._conn = store.connect()  # type: ignore[assignment]
            else:
                self._conn = sqlite3.connect(self.path, check_same_thread=False)
                self._conn.row_factory = sqlite3.Row
                self._conn.execute("PRAGMA foreign_keys = ON")
        return self._conn

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    def init_schema(self) -> None:
        if remote_database():
            # The schema file starts with DROP TABLE. On the shared database that
            # would wipe every visitor's record, so it is never run against one.
            raise RuntimeError(
                "Refusing to rebuild the schema of the shared database; "
                "load a local file with tools/turso_load.py instead")
        with open(SCHEMA_PATH, encoding="utf-8") as fh:
            self.connect().executescript(fh.read())
        self.connect().commit()

    def reset(self) -> None:
        self.init_schema()

    def add_room(self, number: str, room_type: str, price_per_night: float,
                 status: str = "available") -> int:
        cur = self.connect().execute(
            "INSERT INTO rooms (number, type, price_per_night, status) VALUES (?,?,?,?)",
            (number, room_type, price_per_night, status))
        self.connect().commit()
        return int(cur.lastrowid or 0)

    def get_room(self, room_id: int) -> sqlite3.Row | None:
        return self.connect().execute(
            "SELECT * FROM rooms WHERE id = ?", (room_id,)).fetchone()

    def room_by_number(self, number: str) -> sqlite3.Row | None:
        return self.connect().execute(
            "SELECT * FROM rooms WHERE number = ?", (number,)).fetchone()

    def list_rooms(self) -> list[sqlite3.Row]:
        return self.connect().execute(
            "SELECT * FROM rooms ORDER BY number").fetchall()

    def set_room_status(self, room_id: int, status: str) -> None:
        self.connect().execute(
            "UPDATE rooms SET status = ? WHERE id = ?", (status, room_id))
        self.connect().commit()

    def update_room_price(self, room_id: int, price: float) -> None:
        self.connect().execute(
            "UPDATE rooms SET price_per_night = ? WHERE id = ?", (price, room_id))
        self.connect().commit()

    def delete_room(self, room_id: int) -> None:
        self.connect().execute("DELETE FROM rooms WHERE id = ?", (room_id,))
        self.connect().commit()

    def add_guest(self, name: str, phone: str, id_number: str) -> int:
        cur = self.connect().execute(
            "INSERT INTO guests (name, phone, id_number, owner) VALUES (?,?,?,?)",
            (name, phone, id_number, self._vis()))
        self.connect().commit()
        return int(cur.lastrowid or 0)

    def get_guest(self, guest_id: int) -> sqlite3.Row | None:
        return self.connect().execute(
            "SELECT * FROM guests WHERE id = ? AND (owner = '' OR owner = ?)",
            (guest_id, self._vis())).fetchone()

    def find_guest(self, text: str) -> list[sqlite3.Row]:
        like = f"%{(text or '').strip()}%"
        return self.connect().execute(
            "SELECT * FROM guests WHERE (name LIKE ? OR phone LIKE ? OR id_number LIKE ?) "
            "AND (owner = '' OR owner = ?) ORDER BY name", (like, like, like, self._vis())).fetchall()

    def guest_by_id_number(self, id_number: str) -> sqlite3.Row | None:
        return self.connect().execute(
            "SELECT * FROM guests WHERE id_number = ? AND owner = ?", (id_number, self._vis())).fetchone()

    def list_guests(self) -> list[sqlite3.Row]:
        return self.connect().execute(
            "SELECT * FROM guests WHERE owner = '' OR owner = ? ORDER BY name", (self._vis(),)).fetchall()

    def free_rooms(self, start: str, end: str, room_type: str | None = None) -> list[sqlite3.Row]:
        """Rooms with no live reservation touching [start, end)."""
        sql = ("SELECT r.* FROM rooms r WHERE r.status = 'available' AND NOT EXISTS ("
               "  SELECT 1 FROM reservations x WHERE x.room_id = r.id "
               "  AND x.status IN ('booked','checked_in') "
               "  AND x.check_in < ? AND ? < x.check_out) ")
        params: list = [end, start]
        if room_type:
            sql += "AND r.type = ? "
            params.append(room_type)
        sql += "ORDER BY r.number"
        return self.connect().execute(sql, params).fetchall()

    def has_overlap(self, room_id: int, start: str, end: str,
                    ignore_reservation_id: int | None = None) -> bool:
        sql = ("SELECT COUNT(*) AS n FROM reservations WHERE room_id = ? "
               "AND status IN ('booked','checked_in') "
               "AND check_in < ? AND ? < check_out")
        params: list = [room_id, end, start]
        if ignore_reservation_id is not None:
            sql += " AND id <> ?"
            params.append(ignore_reservation_id)
        return int(self.connect().execute(sql, params).fetchone()["n"]) > 0

    def overlapping_reservations(self, room_id: int, start: str, end: str,
                                 ignore_reservation_id: int | None = None) -> list[dict]:
        """The live bookings that already sit on these dates, oldest first, with the guest name."""
        sql = ("SELECT r.id, r.check_in, r.check_out, g.name AS guest_name FROM reservations r "
               "JOIN guests g ON g.id = r.guest_id WHERE r.room_id = ? "
               "AND r.status IN ('booked','checked_in') "
               "AND r.check_in < ? AND ? < r.check_out AND (g.owner = '' OR g.owner = ?)")
        params: list = [room_id, end, start, self._vis()]
        if ignore_reservation_id is not None:
            sql += " AND r.id <> ?"
            params.append(ignore_reservation_id)
        return [dict(r) for r in self.connect().execute(sql + " ORDER BY r.check_in", params).fetchall()]

    def add_reservation(self, room_id: int, guest_id: int, check_in: str,
                        check_out: str, nights: int, total: float) -> int:
        cur = self.connect().execute(
            "INSERT INTO reservations (room_id, guest_id, check_in, check_out, nights, total, owner) "
            "VALUES (?,?,?,?,?,?,?)",
            (room_id, guest_id, check_in, check_out, nights, total, self._vis()))
        self.connect().commit()
        return int(cur.lastrowid or 0)

    def get_reservation(self, reservation_id: int) -> sqlite3.Row | None:
        return self.connect().execute(
            "SELECT * FROM reservations WHERE id = ? AND (owner = '' OR owner = ?)",
            (reservation_id, self._vis())).fetchone()

    def set_reservation_status(self, reservation_id: int, status: str,
                               total: float | None = None) -> None:
        if total is None:
            self.connect().execute(
                "UPDATE reservations SET status = ? WHERE id = ? AND (owner = '' OR owner = ?)",
                (status, reservation_id, self._vis()))
        else:
            self.connect().execute(
                "UPDATE reservations SET status = ?, total = ? WHERE id = ? AND (owner = '' OR owner = ?)",
                (status, total, reservation_id, self._vis()))
        self.connect().commit()

    def reservations_between(self, start: str, end: str) -> list[sqlite3.Row]:
        return self.connect().execute(
            "SELECT r.*, ro.number, ro.type, g.name AS guest_name, g.phone "
            "FROM reservations r JOIN rooms ro ON ro.id = r.room_id "
            "JOIN guests g ON g.id = r.guest_id "
            "WHERE r.status IN ('booked','checked_in','checked_out') "
            "AND r.check_in < ? AND ? < r.check_out AND (g.owner = '' OR g.owner = ?) "
            "ORDER BY r.check_in", (end, start, self._vis())).fetchall()

    def arrivals(self, day: str) -> list[sqlite3.Row]:
        return self.connect().execute(
            "SELECT r.*, ro.number, g.name AS guest_name FROM reservations r "
            "JOIN rooms ro ON ro.id = r.room_id JOIN guests g ON g.id = r.guest_id "
            "WHERE r.status = 'booked' AND r.check_in = ? AND (g.owner = '' OR g.owner = ?) "
            "ORDER BY ro.number", (day, self._vis())).fetchall()

    def departures(self, day: str) -> list[sqlite3.Row]:
        return self.connect().execute(
            "SELECT r.*, ro.number, g.name AS guest_name FROM reservations r "
            "JOIN rooms ro ON ro.id = r.room_id JOIN guests g ON g.id = r.guest_id "
            "WHERE r.status = 'checked_in' AND r.check_out = ? AND (g.owner = '' OR g.owner = ?) "
            "ORDER BY ro.number", (day, self._vis())).fetchall()

    def in_house(self, day: str) -> list[sqlite3.Row]:
        return self.connect().execute(
            "SELECT r.*, ro.number, g.name AS guest_name FROM reservations r "
            "JOIN rooms ro ON ro.id = r.room_id JOIN guests g ON g.id = r.guest_id "
            "WHERE r.status = 'checked_in' AND r.check_in <= ? AND r.check_out > ? "
            "AND (g.owner = '' OR g.owner = ?) ORDER BY ro.number", (day, day, self._vis())).fetchall()

    def occupied_rooms_on(self, day: str) -> int:
        row = self.connect().execute(
            "SELECT COUNT(DISTINCT room_id) AS n FROM reservations "
            "WHERE status IN ('booked','checked_in') AND check_in <= ? AND check_out > ?",
            (day, day)).fetchone()
        return int(row["n"])

    def total_rooms(self) -> int:
        return int(self.connect().execute("SELECT COUNT(*) AS n FROM rooms").fetchone()["n"])

    def monthly_report(self, month: str) -> list[sqlite3.Row]:
        """month is 'YYYY-MM'; one row per day with rooms sold and revenue."""
        return self.connect().execute(
            "SELECT substr(check_in, 1, 7) AS month, check_in, check_out, nights, "
            "       total, status FROM reservations "
            "WHERE status <> 'cancelled' AND substr(check_in, 1, 7) = ? "
            "ORDER BY check_in", (month,)).fetchall()

    def revenue_between(self, start: str, end: str) -> float:
        row = self.connect().execute(
            "SELECT COALESCE(SUM(total), 0) AS s FROM reservations "
            "WHERE status <> 'cancelled' AND check_in >= ? AND check_in < ?",
            (start, end)).fetchone()
        return float(row["s"])
