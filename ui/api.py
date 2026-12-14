"""UI tier: the JSON actions the web page calls. Each one is a thin wrapper over StayHub."""

from __future__ import annotations

from typing import Callable

from logic.hub import StayHub


def _int(value, default=None):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _float(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def build_routes(hub: StayHub) -> dict[str, Callable[[dict, dict], object]]:
    return {
        "/api/guests": lambda q, b: hub.guests(),
        "/api/login": lambda q, b: hub.guest_by_email(b.get("email", "")),
        "/api/register": lambda q, b: hub.register_guest(b.get("name", ""), b.get("phone", ""), b.get("id_number", ""),
                                                         b.get("email", ""), b.get("country", "Egypt")),
        "/api/profile": lambda q, b: hub.profile(int(q["gid"])),
        "/api/explore": lambda q, b: hub.explore(_int(q.get("gid")), q.get("ci", ""), q.get("co", ""), q.get("type", ""),
                                                 _int(q.get("guests"), 0) or 0, _float(q.get("max")), q.get("q", ""),
                                                 q.get("sort", "recommended"), _int(q.get("amenity"), 0) or 0, q.get("free") == "1"),
        "/api/room": lambda q, b: hub.room_detail(int(q["id"]), _int(q.get("gid")), q.get("ci", ""), q.get("co", "")),
        "/api/room/prices": lambda q, b: hub.calendar_prices(int(q["id"]), q["month"]),
        "/api/quote": lambda q, b: hub.quote(int(b["room_id"]), b["check_in"], b["check_out"], b.get("promo", ""), _int(b.get("guest_id")),
                                             b.get("extras", []), _int(b.get("adults"), 1) or 1, _int(b.get("children"), 0) or 0,
                                             _int(b.get("plan_id")), b.get("guest")),
        "/api/book": lambda q, b: hub.book(int(b["room_id"]), int(b["guest_id"]), b["check_in"], b["check_out"], _int(b.get("adults"), 1) or 1,
                                           _int(b.get("children"), 0) or 0, b.get("promo", ""), b.get("extras", []), b.get("method", "card"),
                                           "web", b.get("requests", ""), None, _int(b.get("plan_id")), b.get("guest")),
        "/api/reservation": lambda q, b: hub.reservation(int(q["id"])),
        "/api/cancel": lambda q, b: hub.cancel(int(b["id"])),
        "/api/review": lambda q, b: hub.add_review(int(b["id"]), b.get("rating"), b.get("comment", "")),
        "/api/favorite": lambda q, b: hub.toggle_favorite(int(b["gid"]), int(b["room_id"])),
        "/api/saved": lambda q, b: hub.saved(int(q["gid"])),
        "/api/overview": lambda q, b: hub.overview(),
        "/api/grid": lambda q, b: hub.grid(q.get("start", ""), _int(q.get("days"), 14) or 14),
        "/api/reservations": lambda q, b: hub.reservations(q.get("status", ""), q.get("q", "")),
        "/api/desk/book": lambda q, b: hub.desk_book(b),
        "/api/checkin": lambda q, b: hub.check_in(int(b["id"])),
        "/api/checkout": lambda q, b: hub.check_out(int(b["id"])),
        "/api/pay": lambda q, b: hub.pay(int(b["id"]), b.get("amount"), b.get("method", "cash")),
        "/api/extra": lambda q, b: hub.add_extra(int(b["id"]), int(b["extra_id"]), b.get("quantity", 1)),
        "/api/move": lambda q, b: hub.move_room(int(b["id"]), int(b["room_id"])),
        "/api/tasks": lambda q, b: hub.tasks(),
        "/api/task/add": lambda q, b: hub.add_task(int(b["room_id"]), b.get("kind", ""), b.get("assignee", ""), b.get("note", "")),
        "/api/task/set": lambda q, b: hub.advance_task(int(b["id"]), b.get("status", ""), b.get("assignee", "")),
        "/api/room/status": lambda q, b: hub.set_room_status(int(b["id"]), b.get("status", "")),
        "/api/room/update": lambda q, b: hub.update_room(int(b["id"]), b),
        "/api/room/add": lambda q, b: hub.add_room(b),
        "/api/rates": lambda q, b: hub.rates(),
        "/api/season/add": lambda q, b: hub.add_season(b.get("name", ""), b.get("start", ""), b.get("end", ""), b.get("multiplier")),
        "/api/season/delete": lambda q, b: hub.delete_season(int(b["id"])),
        "/api/promo/add": lambda q, b: hub.add_promo(b.get("code", ""), b.get("percent"), b.get("start", ""), b.get("end", ""),
                                                     b.get("min_nights", 1), b.get("uses", 100)),
        "/api/service/add": lambda q, b: hub.add_service(b.get("name", ""), b.get("price"), b.get("per", ""), b.get("icon", "star")),
        "/api/reviews": lambda q, b: hub.reviews(),
        "/api/report": lambda q, b: hub.report(q["month"]),
        "/api/search": lambda q, b: hub.search(q.get("q", "")),
    }
