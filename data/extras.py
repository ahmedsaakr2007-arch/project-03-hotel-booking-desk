"""Data tier, part 2: SQL for the v2 tables (amenities, seasons, promo codes, extras, payments,
reviews, favorites, housekeeping) and the joined views the pages need.

Like database.py, this is the only place that writes SQL for these tables.
"""

from __future__ import annotations

import sqlite3

from .database import Database


def _rows(cur: sqlite3.Cursor) -> list[dict]:
    return [dict(r) for r in cur.fetchall()]


class HotelStore:
    def __init__(self, db: Database):
        self.db = db

    @property
    def conn(self) -> sqlite3.Connection:
        return self.db.connect()

    def _vis(self) -> str:
        """The visitor making this request; '' when nobody is signed in."""
        try:
            import tenancy
        except Exception:
            return ""
        return tenancy.current()

    def _one(self, sql: str, params: tuple = ()) -> dict | None:
        row = self.conn.execute(sql, params).fetchone()
        return dict(row) if row else None

    def _all(self, sql: str, params: tuple = ()) -> list[dict]:
        return _rows(self.conn.execute(sql, params))

    def _run(self, sql: str, params: tuple = ()) -> int:
        cur = self.conn.execute(sql, params)
        self.conn.commit()
        return int(cur.lastrowid or 0)

    def room_rows(self) -> list[dict]:
        return self._all(
            "SELECT r.*, COALESCE(AVG(v.rating), 0) AS rating, COUNT(v.id) AS reviews "
            "FROM rooms r LEFT JOIN reviews v ON v.room_id = r.id GROUP BY r.id ORDER BY r.number")

    def room_row(self, room_id: int) -> dict | None:
        return self._one(
            "SELECT r.*, COALESCE((SELECT AVG(rating) FROM reviews WHERE room_id = r.id), 0) AS rating, "
            "(SELECT COUNT(*) FROM reviews WHERE room_id = r.id) AS reviews FROM rooms r WHERE r.id = ?", (room_id,))

    def update_room(self, room_id: int, fields: dict) -> None:
        allowed = ("title", "description", "view", "theme", "floor", "capacity", "beds", "size_m2")
        sets = [k for k in fields if k in allowed]
        if not sets:
            return
        self._run("UPDATE rooms SET " + ", ".join(f"{k} = ?" for k in sets) + " WHERE id = ?",
                  tuple(fields[k] for k in sets) + (room_id,))

    def amenities(self) -> list[dict]:
        return self._all("SELECT * FROM amenities ORDER BY id")

    def add_amenity(self, name: str, icon: str) -> int:
        return self._run("INSERT INTO amenities (name, icon) VALUES (?,?)", (name, icon))

    def room_amenities(self) -> dict[int, list[dict]]:
        out: dict[int, list[dict]] = {}
        for row in self._all("SELECT ra.room_id, a.id, a.name, a.icon FROM room_amenities ra "
                             "JOIN amenities a ON a.id = ra.amenity_id ORDER BY a.id"):
            out.setdefault(row["room_id"], []).append({"id": row["id"], "name": row["name"], "icon": row["icon"]})
        return out

    def link_amenity(self, room_id: int, amenity_id: int) -> None:
        self._run("INSERT OR IGNORE INTO room_amenities (room_id, amenity_id) VALUES (?,?)", (room_id, amenity_id))

    def guest_row(self, guest_id: int) -> dict | None:
        return self._one("SELECT * FROM guests WHERE id = ? AND (owner = '' OR owner = ?)",
                         (guest_id, self._vis()))

    def guest_by_email(self, email: str) -> dict | None:
        return self._one("SELECT * FROM guests WHERE lower(email) = lower(?) AND owner = ?",
                         (email.strip(), self._vis()))

    def guest_rows(self) -> list[dict]:
        return self._all(
            "SELECT g.*, (SELECT COUNT(*) FROM reservations r WHERE r.guest_id = g.id AND r.status <> 'cancelled') AS stays, "
            "(SELECT COALESCE(SUM(total), 0) FROM reservations r WHERE r.guest_id = g.id AND r.status = 'checked_out') AS spent "
            "FROM guests g WHERE (g.owner = '' OR g.owner = ?) ORDER BY g.name", (self._vis(),))

    def update_guest(self, guest_id: int, fields: dict) -> None:
        sets = [k for k in fields if k in ("email", "country", "notes")]
        if sets:
            self._run("UPDATE guests SET " + ", ".join(f"{k} = ?" for k in sets)
                      + " WHERE id = ? AND (owner = '' OR owner = ?)",
                      tuple(fields[k] for k in sets) + (guest_id, self._vis()))

    def add_points(self, guest_id: int, points: int) -> None:
        self._run("UPDATE guests SET points = MAX(0, points + ?) WHERE id = ? AND (owner = '' OR owner = ?)",
                  (points, guest_id, self._vis()))

    _RES = ("SELECT r.*, ro.number AS room_number, ro.type AS room_type, ro.theme, ro.title AS room_title, ro.floor, "
            "g.name AS guest_name, g.email AS guest_email, g.phone AS guest_phone, "
            "COALESCE((SELECT SUM(CASE WHEN p.kind = 'refund' THEN -p.amount ELSE p.amount END) FROM payments p WHERE p.reservation_id = r.id), 0) AS paid, "
            "COALESCE((SELECT SUM(x.amount) FROM reservation_extras x WHERE x.reservation_id = r.id), 0) AS extras_total "
            "FROM reservations r JOIN rooms ro ON ro.id = r.room_id JOIN guests g ON g.id = r.guest_id ")

    def reservation(self, reservation_id: int) -> dict | None:
        return self._one(self._RES + "WHERE r.id = ? AND (r.owner = '' OR r.owner = ?)",
                         (reservation_id, self._vis()))

    def reservations_of(self, guest_id: int) -> list[dict]:
        return self._all(self._RES + "WHERE r.guest_id = ? AND (r.owner = '' OR r.owner = ?) "
                                      "ORDER BY r.check_in DESC", (guest_id, self._vis()))

    def reservations_window(self, start: str, end: str) -> list[dict]:
        return self._all(self._RES + "WHERE r.status <> 'cancelled' AND r.check_in < ? AND r.check_out > ? "
                                     "AND (r.owner = '' OR r.owner = ?) ORDER BY r.check_in",
                         (end, start, self._vis()))

    def reservations_on(self, day: str, kind: str) -> list[dict]:
        if kind == "arrivals":
            where, params = "r.status = 'booked' AND r.check_in = ?", (day,)
        elif kind == "departures":
            where, params = "r.status = 'checked_in' AND r.check_out = ?", (day,)
        elif kind == "overdue":
            where, params = "r.status = 'checked_in' AND r.check_out < ?", (day,)
        elif kind == "late":
            where, params = "r.status = 'booked' AND r.check_in < ?", (day,)
        else:
            where, params = "r.status = 'checked_in' AND r.check_in <= ? AND r.check_out > ?", (day, day)
        return self._all(self._RES + "WHERE " + where + " AND (r.owner = '' OR r.owner = ?) ORDER BY ro.number",
                         tuple(params) + (self._vis(),))

    def search_reservations(self, text: str) -> list[dict]:
        like = f"%{text.strip()}%"
        return self._all(self._RES + "WHERE (g.name LIKE ? OR ro.number LIKE ? OR CAST(r.id AS TEXT) = ?) "
                                     "AND (r.owner = '' OR r.owner = ?) ORDER BY r.check_in DESC LIMIT 40",
                         (like, like, text.strip(), self._vis()))

    def update_reservation(self, reservation_id: int, fields: dict) -> None:
        allowed = ("total", "adults", "children", "source", "promo_code", "discount", "requests",
                   "plan_id", "plan_name", "plan_includes", "plan_total")
        sets = [k for k in fields if k in allowed]
        if sets:
            self._run("UPDATE reservations SET " + ", ".join(f"{k} = ?" for k in sets) + " WHERE id = ?",
                      tuple(fields[k] for k in sets) + (reservation_id,))

    def extras(self) -> list[dict]:
        return self._all("SELECT * FROM extras ORDER BY id")

    def extra(self, extra_id: int) -> dict | None:
        return self._one("SELECT * FROM extras WHERE id = ?", (extra_id,))

    def plans(self) -> list[dict]:
        return self._all("SELECT * FROM rate_plans ORDER BY per_night, id")

    def plan(self, plan_id: int) -> dict | None:
        return self._one("SELECT * FROM rate_plans WHERE id = ?", (plan_id,))

    def add_plan(self, name: str, includes: str, per_night: float) -> int:
        return self._run("INSERT INTO rate_plans (name, includes, per_night) VALUES (?,?,?)",
                         (name, includes, per_night))

    def add_extra_service(self, name: str, price: float, per: str, icon: str) -> int:
        return self._run("INSERT INTO extras (name, price, per, icon) VALUES (?,?,?,?)", (name, price, per, icon))

    def add_reservation_extra(self, reservation_id: int, extra_id: int, quantity: int, amount: float) -> int:
        return self._run("INSERT INTO reservation_extras (reservation_id, extra_id, quantity, amount) VALUES (?,?,?,?)",
                         (reservation_id, extra_id, quantity, amount))

    def reservation_extras(self, reservation_id: int) -> list[dict]:
        return self._all("SELECT x.*, e.name, e.icon FROM reservation_extras x JOIN extras e ON e.id = x.extra_id "
                         "WHERE x.reservation_id = ? ORDER BY x.id", (reservation_id,))

    def add_payment(self, reservation_id: int, amount: float, method: str, kind: str) -> int:
        return self._run("INSERT INTO payments (reservation_id, amount, method, kind) VALUES (?,?,?,?)",
                         (reservation_id, amount, method, kind))

    def payments(self, reservation_id: int) -> list[dict]:
        return self._all("SELECT * FROM payments WHERE reservation_id = ? ORDER BY id", (reservation_id,))

    def payments_between(self, start: str, end: str) -> list[dict]:
        return self._all("SELECT substr(paid_at, 1, 10) AS day, method, kind, amount FROM payments "
                         "WHERE substr(paid_at, 1, 10) >= ? AND substr(paid_at, 1, 10) < ?", (start, end))

    def seasons(self) -> list[dict]:
        return self._all("SELECT * FROM seasons ORDER BY start_day")

    def add_season(self, name: str, start: str, end: str, multiplier: float) -> int:
        return self._run("INSERT INTO seasons (name, start_day, end_day, multiplier) VALUES (?,?,?,?)", (name, start, end, multiplier))

    def delete_season(self, season_id: int) -> None:
        self._run("DELETE FROM seasons WHERE id = ?", (season_id,))

    def promo(self, code: str) -> dict | None:
        return self._one("SELECT * FROM promo_codes WHERE code = ?", (code.strip().upper(),))

    def promos(self) -> list[dict]:
        return self._all("SELECT * FROM promo_codes ORDER BY valid_to DESC")

    def add_promo(self, code: str, percent: int, start: str, end: str, min_nights: int, uses: int) -> None:
        self._run("INSERT INTO promo_codes (code, percent, valid_from, valid_to, min_nights, uses_left) VALUES (?,?,?,?,?,?)",
                  (code.strip().upper(), percent, start, end, min_nights, uses))

    def use_promo(self, code: str) -> None:
        self._run("UPDATE promo_codes SET uses_left = uses_left - 1 WHERE code = ? AND uses_left > 0", (code.strip().upper(),))

    def reviews(self, room_id: int | None = None, limit: int = 50) -> list[dict]:
        where, params = ("WHERE v.room_id = ? ", (room_id,)) if room_id else ("", ())
        scope = (" AND " if where else "WHERE ") + "(g.owner = '' OR g.owner = ?) "
        return self._all("SELECT v.*, g.name AS guest_name, g.country, ro.number AS room_number, ro.title AS room_title "
                         "FROM reviews v JOIN guests g ON g.id = v.guest_id JOIN rooms ro ON ro.id = v.room_id "
                         + where + scope + "ORDER BY v.created_at DESC, v.id DESC LIMIT " + str(int(limit)),
                         tuple(params) + (self._vis(),))

    def review_for(self, reservation_id: int) -> dict | None:
        return self._one("SELECT * FROM reviews WHERE reservation_id = ?", (reservation_id,))

    def add_review(self, reservation_id: int, room_id: int, guest_id: int, rating: int, comment: str, created: str | None = None) -> int:
        if created:
            return self._run("INSERT INTO reviews (reservation_id, room_id, guest_id, rating, comment, created_at) VALUES (?,?,?,?,?,?)",
                             (reservation_id, room_id, guest_id, rating, comment, created))
        return self._run("INSERT INTO reviews (reservation_id, room_id, guest_id, rating, comment) VALUES (?,?,?,?,?)",
                         (reservation_id, room_id, guest_id, rating, comment))

    def favorites(self, guest_id: int) -> set[int]:
        return {r["room_id"] for r in self._all("SELECT room_id FROM favorites WHERE guest_id = ?", (guest_id,))}

    def toggle_favorite(self, guest_id: int, room_id: int) -> bool:
        if room_id in self.favorites(guest_id):
            self._run("DELETE FROM favorites WHERE guest_id = ? AND room_id = ?", (guest_id, room_id))
            return False
        self._run("INSERT INTO favorites (guest_id, room_id) VALUES (?,?)", (guest_id, room_id))
        return True

    def tasks(self, status: str | None = None) -> list[dict]:
        where, params = ("WHERE t.status = ? ", (status,)) if status else ("", ())
        return self._all("SELECT t.*, ro.number AS room_number, ro.floor, ro.status AS room_status FROM housekeeping_tasks t "
                         "JOIN rooms ro ON ro.id = t.room_id " + where +
                         "ORDER BY CASE t.status WHEN 'doing' THEN 0 WHEN 'open' THEN 1 ELSE 2 END, t.id DESC", params)

    def task(self, task_id: int) -> dict | None:
        return self._one("SELECT * FROM housekeeping_tasks WHERE id = ?", (task_id,))

    def add_task(self, room_id: int, kind: str, assignee: str, note: str, status: str = "open") -> int:
        return self._run("INSERT INTO housekeeping_tasks (room_id, kind, assignee, note, status) VALUES (?,?,?,?,?)",
                         (room_id, kind, assignee, note, status))

    def set_task(self, task_id: int, status: str, assignee: str | None = None) -> None:
        done = "datetime('now')" if status == "done" else "NULL"
        if assignee is None:
            self._run(f"UPDATE housekeeping_tasks SET status = ?, done_at = {done} WHERE id = ?", (status, task_id))
        else:
            self._run(f"UPDATE housekeeping_tasks SET status = ?, assignee = ?, done_at = {done} WHERE id = ?",
                      (status, assignee, task_id))

    def open_tasks_for(self, room_id: int) -> int:
        row = self._one("SELECT COUNT(*) AS n FROM housekeeping_tasks WHERE room_id = ? AND status <> 'done' AND kind IN ('cleaning','repair')", (room_id,))
        return int(row["n"]) if row else 0

    def revenue_by_type(self, start: str, end: str) -> list[dict]:
        return self._all("SELECT ro.type AS label, COALESCE(SUM(r.total), 0) AS value, COUNT(*) AS n FROM reservations r "
                         "JOIN rooms ro ON ro.id = r.room_id WHERE r.status IN ('checked_in','checked_out') "
                         "AND r.check_in >= ? AND r.check_in < ? GROUP BY ro.type", (start, end))

    def bookings_by_source(self, start: str, end: str) -> list[dict]:
        return self._all("SELECT source AS label, COUNT(*) AS value FROM reservations WHERE status <> 'cancelled' "
                         "AND check_in >= ? AND check_in < ? GROUP BY source", (start, end))

    def status_counts(self) -> list[dict]:
        return self._all("SELECT status AS label, COUNT(*) AS value FROM reservations GROUP BY status")
