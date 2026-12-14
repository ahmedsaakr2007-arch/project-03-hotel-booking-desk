"""Logic tier, part 2: StayHub. Pricing with seasons, promo codes and loyalty (R9-R17), online booking,
the folio (extras and payments), reviews, housekeeping and the views of every page.

No SQL here: the data tier answers every question.
"""

from __future__ import annotations

import csv
import os
import sys
from datetime import date, datetime, timedelta
from typing import Any

from data.database import Database
from data.extras import HotelStore
from .exceptions import ValidationError
from .models import (LATE_CANCEL_HOURS, LONG_STAY_DISCOUNT, LONG_STAY_NIGHTS, MAX_NIGHTS, WEEKEND_DAYS,
                     WEEKEND_SURCHARGE, parse_day, reservation_code)
from .services import ReservationService

DEPOSIT_RATE = 0.20
TIERS = (("Platinum", 1500, 10), ("Gold", 500, 5), ("Silver", 0, 0))
METHODS = ("cash", "card", "transfer")
SOURCES = ("desk", "web", "phone", "agency")
TASK_KINDS = ("cleaning", "inspection", "repair", "turndown")


def tier_of(points: int) -> dict:
    for name, need, pct in TIERS:
        if points >= need:
            higher = [t for t in TIERS if t[1] > need]
            nxt = min(higher, key=lambda t: t[1]) if higher else None
            return {"name": name, "percent": pct, "next": nxt[0] if nxt else "", "to_next": (nxt[1] - points) if nxt else 0}
    return {"name": "Silver", "percent": 0, "next": "Gold", "to_next": 500 - points}


class StayHub:
    def __init__(self, db: Database):
        self.db = db
        self.store = HotelStore(db)
        self.service = ReservationService(db)

    def today(self) -> date:
        return date.today()

    def _room(self, room_id: int) -> dict:
        room = self.store.room_row(room_id)
        if room is None:
            raise ValidationError("That room does not exist", "lookup")
        return room

    def _guest(self, guest_id: int) -> dict:
        guest = self.store.guest_row(guest_id)
        if guest is None:
            raise ValidationError("That guest does not exist", "lookup")
        return guest

    def ensure_guest(self, guest_id: int | None, guest: dict | None = None) -> dict:
        """The demo runs several instances and each has its own copy of the seed, so a
        guest registered by one request can be missing from the next. The browser
        keeps the guest it created and sends it with the quote and the booking, so
        the instance taking the booking registers that guest here instead of
        turning the visitor away."""
        row = self.store.guest_row(guest_id) if guest_id else None
        if row:
            return row
        g = guest or {}
        name = str(g.get("name") or "").strip()
        phone = str(g.get("phone") or "").strip()
        ident = str(g.get("id_number") or "").strip()
        if not (name and ident):
            raise ValidationError("That guest does not exist", "lookup")
        for row in self.store.guest_rows():
            if str(row.get("id_number") or "").strip() == ident:
                return row
        email = str(g.get("email") or "").strip()
        if email:
            by_mail = self.store.guest_by_email(email)
            if by_mail:
                return by_mail
        created = self.service.add_guest(name, phone, ident)
        country = str(g.get("country") or "").strip()
        if email or country:
            self.store.update_guest(created.id, {"email": email or None, "country": country or "Egypt"})
        return self._guest(created.id)

    def _res(self, reservation_id: int) -> dict:
        res = self.store.reservation(reservation_id)
        if res is None:
            raise ValidationError("That reservation does not exist", "lookup")
        return res

    def _season(self, day: str) -> dict | None:
        best = None
        for season in self.store.seasons():
            if season["start_day"] <= day <= season["end_day"]:
                if best is None or season["multiplier"] > best["multiplier"]:
                    best = season
        return best

    def check_promo(self, code: str, check_in: str, nights: int) -> dict:
        """R9: a promo code must exist, cover the check-in date, fit the stay and have uses left."""
        promo = self.store.promo(code or "")
        if promo is None:
            raise ValidationError("This promo code does not exist", "R9")
        if not promo["valid_from"] <= check_in <= promo["valid_to"]:
            raise ValidationError("This promo code is not valid for those dates", "R9")
        if nights < promo["min_nights"]:
            raise ValidationError("This promo code needs a longer stay", "R9")
        if promo["uses_left"] <= 0:
            raise ValidationError("This promo code has been used up", "R9")
        return promo

    def quote(self, room_id: int, check_in: str, check_out: str, promo: str = "", guest_id: int | None = None,
              extras: list | None = None, adults: int = 1, children: int = 0,
              plan_id: int | None = None, guest: dict | None = None) -> dict:
        room = self._room(room_id)
        start, end = parse_day(check_in), parse_day(check_out)
        if end <= start:
            raise ValidationError("Check-out must be after check-in", "R3")
        nights = (end - start).days
        if nights > MAX_NIGHTS:
            raise ValidationError("Stay must be 1-30 nights", "R4")
        base = float(room["price_per_night"])
        per_night, subtotal = [], 0.0
        for i in range(nights):
            day = start + timedelta(days=i)
            price, tags = base, []
            season = self._season(day.isoformat())
            if season:
                price *= float(season["multiplier"])
                tags.append(season["name"])
            if day.weekday() in WEEKEND_DAYS:
                price *= 1 + WEEKEND_SURCHARGE
                tags.append("Weekend")
            price = round(price, 2)
            per_night.append({"day": day.isoformat(), "price": price, "tags": tags})
            subtotal += price
        subtotal = round(subtotal, 2)
        long_stay = round(subtotal * LONG_STAY_DISCOUNT, 2) if nights > LONG_STAY_NIGHTS else 0.0
        after = subtotal - long_stay
        tier_pct, tier_name = 0, ""
        if guest_id:
            tier = tier_of(int(self.ensure_guest(guest_id, guest).get("points") or 0))
            tier_pct, tier_name = tier["percent"], tier["name"]
        tier_off = round(after * tier_pct / 100, 2)
        after -= tier_off
        promo_off, promo_pct = 0.0, 0
        if promo:
            row = self.check_promo(promo, check_in, nights)
            promo_pct = int(row["percent"])
            promo_off = round(after * promo_pct / 100, 2)
        rooms_total = round(after - promo_off, 2)
        plan, plan_total = None, 0.0
        if plan_id:
            plan = self.store.plan(int(plan_id))
            if plan is None:
                raise ValidationError("That rate plan does not exist", "lookup")
            plan_total = round(float(plan["per_night"]) * nights, 2)
        lines = []
        for item in (extras or []):
            extra = self.store.extra(int(item["id"]))
            if extra is None:
                raise ValidationError("That extra service does not exist", "lookup")
            qty = int(item.get("quantity", 1) or 1)
            if not 1 <= qty <= 20:
                raise ValidationError("Quantity must be between 1 and 20", "R12")
            mult = {"stay": 1, "night": nights, "person": max(1, adults + children)}[extra["per"]]
            lines.append({"id": extra["id"], "name": extra["name"], "icon": extra["icon"], "quantity": qty,
                          "amount": round(float(extra["price"]) * qty * mult, 2), "per": extra["per"]})
        extras_total = round(sum(x["amount"] for x in lines), 2)
        grand = round(rooms_total + extras_total + plan_total, 2)
        return {"room_id": room["id"], "nights": nights, "base_price": base, "per_night": per_night, "subtotal": subtotal,
                "long_stay": long_stay, "tier": tier_name, "tier_percent": tier_pct, "tier_off": tier_off,
                "promo": promo.strip().upper() if promo else "", "promo_percent": promo_pct, "promo_off": promo_off,
                "rooms_total": rooms_total, "extras": lines, "extras_total": extras_total, "grand": grand,
                "plan": ({"id": plan["id"], "name": plan["name"], "includes": plan["includes"],
                          "per_night": float(plan["per_night"])} if plan else None), "plan_total": plan_total,
                "deposit": round(grand * DEPOSIT_RATE, 2), "discount": round(long_stay + tier_off + promo_off, 2)}

    def _card(self, room: dict, amen: dict, favs: set, check_in: str, check_out: str, guest_id: int | None, free_ids: set | None) -> dict:
        card = {k: room[k] for k in ("id", "number", "type", "title", "description", "floor", "capacity", "beds", "size_m2",
                                      "view", "theme", "status")}
        card["price"] = float(room["price_per_night"])
        card["rating"] = round(float(room["rating"]), 1)
        card["reviews"] = int(room["reviews"])
        card["amenities"] = amen.get(room["id"], [])
        card["favorite"] = room["id"] in favs
        card["available"] = room["status"] == "available" and (free_ids is None or room["id"] in free_ids)
        if check_in and check_out and card["available"]:
            try:
                q = self.quote(room["id"], check_in, check_out, guest_id=guest_id)
                card["total"], card["nights"] = q["rooms_total"], q["nights"]
            except ValidationError:
                pass
        return card

    def explore(self, guest_id: int | None, check_in: str = "", check_out: str = "", room_type: str = "", guests: int = 0,
                max_price: float = 0, text: str = "", sort: str = "recommended", amenity: int = 0, only_free: bool = False) -> dict:
        free_ids: set | None = None
        if check_in or check_out:
            if not (check_in and check_out):
                raise ValidationError("Choose both a check-in and a check-out date", "format")
            self.service._check_dates(check_in, check_out)
            free_ids = {r["id"] for r in self.db.free_rooms(check_in, check_out)}
        amen = self.store.room_amenities()
        favs = self.store.favorites(guest_id) if guest_id else set()
        cards = []
        for room in self.store.room_rows():
            if room_type and room["type"] != room_type:
                continue
            if guests and room["capacity"] < guests:
                continue
            if max_price and room["price_per_night"] > max_price:
                continue
            if text and text.lower() not in (room["title"] + " " + room["number"] + " " + room["view"] + " " + room["type"]).lower():
                continue
            if amenity and amenity not in [a["id"] for a in amen.get(room["id"], [])]:
                continue
            card = self._card(room, amen, favs, check_in, check_out, guest_id, free_ids)
            if only_free and not card["available"]:
                continue
            cards.append(card)
        keys = {"price_low": lambda c: c["price"], "price_high": lambda c: -c["price"], "rating": lambda c: -c["rating"],
                "size": lambda c: -c["size_m2"]}
        cards.sort(key=keys.get(sort, lambda c: (not c["available"], -c["rating"], c["price"])))
        prices = [c["price"] for c in cards] or [0]
        return {"rooms": cards, "count": len(cards), "min_price": min(prices), "max_price": max(prices),
                "amenities": self.store.amenities(), "types": ["Single", "Double", "Suite"]}

    def room_detail(self, room_id: int, guest_id: int | None, check_in: str = "", check_out: str = "") -> dict:
        room = self._room(room_id)
        amen = self.store.room_amenities()
        favs = self.store.favorites(guest_id) if guest_id else set()
        free = None
        if check_in and check_out:
            free = {r["id"] for r in self.db.free_rooms(check_in, check_out)}
        card = self._card(room, amen, favs, check_in, check_out, guest_id, free)
        reviews = self.store.reviews(room_id, 12)
        dist = {str(n): 0 for n in range(1, 11)}
        for r in self.store.reviews(room_id, 500):
            dist[str(r["rating"])] += 1
        return {"room": card, "reviews": reviews, "distribution": dist, "extras": self.store.extras(),
                "seasons": self.store.seasons()}

    def calendar_prices(self, room_id: int, month: str) -> list[dict]:
        """Price of every night of a month, with a free/busy flag (used by the date picker)."""
        try:
            first = datetime.strptime(month, "%Y-%m").date()
        except ValueError:
            raise ValidationError("Month must look like 2026-12", "format") from None
        room = self._room(room_id)
        out = []
        for i in range(31):
            day = first + timedelta(days=i)
            if day.month != first.month:
                break
            text = day.isoformat()
            busy = self.db.has_overlap(room_id, text, (day + timedelta(days=1)).isoformat())
            price = float(room["price_per_night"])
            season = self._season(text)
            if season:
                price *= season["multiplier"]
            if day.weekday() in WEEKEND_DAYS:
                price *= 1 + WEEKEND_SURCHARGE
            out.append({"day": text, "price": round(price), "busy": busy, "season": season["name"] if season else ""})
        return out

    def _check_capacity(self, room: dict, adults: int, children: int) -> None:
        if adults < 1:
            raise ValidationError("At least one adult is needed", "R10")
        if adults + children > room["capacity"]:
            raise ValidationError("This room sleeps fewer guests", "R10")

    def book(self, room_id: int, guest_id: int, check_in: str, check_out: str, adults: int = 1, children: int = 0,
             promo: str = "", extras: list | None = None, method: str = "card", source: str = "web",
             requests: str = "", deposit: float | None = None, plan_id: int | None = None,
             guest: dict | None = None) -> dict:
        room = self._room(room_id)
        guest_id = self.ensure_guest(guest_id, guest)["id"]
        if source not in SOURCES:
            raise ValidationError("Unknown booking source", "format")
        if method not in METHODS:
            raise ValidationError("Choose how the deposit is paid", "R13")
        self._check_capacity(room, adults, children)
        q = self.quote(room_id, check_in, check_out, promo, guest_id, extras, adults, children, plan_id)
        reservation = self.service.book(room_id, guest_id, check_in, check_out)
        self.store.update_reservation(reservation.id, {"total": q["rooms_total"], "adults": adults, "children": children,
                                                       "source": source, "promo_code": q["promo"], "discount": q["discount"],
                                                       "requests": (requests or "").strip()[:300],
                                                       "plan_id": q["plan"]["id"] if q["plan"] else None,
                                                       "plan_name": q["plan"]["name"] if q["plan"] else "",
                                                       "plan_includes": q["plan"]["includes"] if q["plan"] else "",
                                                       "plan_total": q["plan_total"]})
        if q["promo"]:
            self.store.use_promo(q["promo"])
        for line in q["extras"]:
            self.store.add_reservation_extra(reservation.id, line["id"], line["quantity"], line["amount"])
        pay = q["deposit"] if deposit is None else float(deposit)
        if pay > 0:
            self.pay(reservation.id, pay, method, "deposit")
        return self.reservation(reservation.id)

    def reservation(self, reservation_id: int) -> dict:
        res = self._res(reservation_id)
        res["extras"] = self.store.reservation_extras(reservation_id)
        res["payments"] = self.store.payments(reservation_id)
        res["grand"] = round(float(res["total"]) + float(res["extras_total"]) + float(res.get("plan_total") or 0), 2)
        res["balance"] = round(res["grand"] - float(res["paid"]), 2)
        res["review"] = self.store.review_for(reservation_id)
        res["code"] = reservation_code(res["id"])
        return res

    def add_extra(self, reservation_id: int, extra_id: int, quantity: int = 1) -> dict:
        res = self._res(reservation_id)
        if res["status"] not in ("booked", "checked_in"):
            raise ValidationError("Extras can only be added to a live stay", "R12")
        extra = self.store.extra(extra_id)
        if extra is None:
            raise ValidationError("That extra service does not exist", "lookup")
        try:
            qty = int(quantity)
        except (TypeError, ValueError):
            raise ValidationError("Quantity must be between 1 and 20", "R12") from None
        if not 1 <= qty <= 20:
            raise ValidationError("Quantity must be between 1 and 20", "R12")
        mult = {"stay": 1, "night": res["nights"], "person": max(1, res["adults"] + res["children"])}[extra["per"]]
        self.store.add_reservation_extra(reservation_id, extra_id, qty, round(float(extra["price"]) * qty * mult, 2))
        return self.reservation(reservation_id)

    def pay(self, reservation_id: int, amount: Any, method: str, kind: str = "payment") -> dict:
        res = self.reservation(reservation_id)
        try:
            value = round(float(amount), 2)
        except (TypeError, ValueError):
            raise ValidationError("Enter an amount above zero", "R13") from None
        if value <= 0:
            raise ValidationError("Enter an amount above zero", "R13")
        if method not in METHODS:
            raise ValidationError("Choose how it is paid", "R13")
        if res["status"] == "cancelled":
            raise ValidationError("A cancelled reservation cannot take payments", "R13")
        if value > res["balance"] + 0.001:
            raise ValidationError("The payment is more than the balance", "R13")
        self.store.add_payment(reservation_id, value, method, kind if kind in ("deposit", "payment") else "payment")
        return self.reservation(reservation_id)

    def cancel(self, reservation_id: int) -> dict:
        res = self.reservation(reservation_id)
        result = self.service.cancel(reservation_id)
        fee = float(result["fee"])
        refund = round(float(res["paid"]) - fee, 2)
        if refund > 0:
            self.store.add_payment(reservation_id, refund, "card", "refund")
        out = self.reservation(reservation_id)
        out["fee"] = fee
        out["refund"] = max(refund, 0.0)
        out["message"] = result["message"]
        return out

    def check_in(self, reservation_id: int) -> dict:
        res = self._res(reservation_id)
        room = self._room(res["room_id"])
        if res["status"] == "booked" and self.today() >= parse_day(res["check_in"]) and room["status"] != "available":
            raise ValidationError("Room is not ready yet", "R15")
        self.service.check_in(reservation_id, today=self.today())
        return self.reservation(reservation_id)

    def check_out(self, reservation_id: int) -> dict:
        res = self.reservation(reservation_id)
        if res["status"] == "checked_in" and res["balance"] > 0.009:
            raise ValidationError("Settle the balance before check-out", "R14")
        self.service.check_out(reservation_id, today=self.today())
        self.store.add_task(res["room_id"], "cleaning", "", "Check-out clean, room " + res["room_number"])
        self.store.add_points(res["guest_id"], int(res["grand"]))
        return self.reservation(reservation_id)

    def move_room(self, reservation_id: int, room_id: int) -> dict:
        res = self._res(reservation_id)
        room = self._room(room_id)
        if res["status"] not in ("booked", "checked_in"):
            raise ValidationError("Only a live reservation can change room", "R18")
        if not room["status"] == "available" or self.db.has_overlap(room_id, res["check_in"], res["check_out"], reservation_id):
            raise ValidationError("That room is not free for those dates", "R1")
        self._check_capacity(room, res["adults"], res["children"])
        self.db.connect().execute("UPDATE reservations SET room_id = ? WHERE id = ?", (room_id, reservation_id))
        self.db.connect().commit()
        return self.reservation(reservation_id)

    def add_review(self, reservation_id: int, rating: Any, comment: str) -> dict:
        res = self._res(reservation_id)
        if res["status"] != "checked_out":
            raise ValidationError("You can review a stay after check-out", "R11")
        if self.store.review_for(reservation_id):
            raise ValidationError("You already reviewed this stay", "R11")
        try:
            value = int(rating)
        except (TypeError, ValueError):
            raise ValidationError("Rating must be between 1 and 10", "R11") from None
        if not 1 <= value <= 10:
            raise ValidationError("Rating must be between 1 and 10", "R11")
        self.store.add_review(reservation_id, res["room_id"], res["guest_id"], value, (comment or "").strip()[:400])
        self.store.add_points(res["guest_id"], 25)
        return self.reservation(reservation_id)

    def toggle_favorite(self, guest_id: int, room_id: int) -> dict:
        self._guest(guest_id)
        self._room(room_id)
        return {"favorite": self.store.toggle_favorite(guest_id, room_id)}

    def guests(self) -> list[dict]:
        out = []
        for g in self.store.guest_rows():
            g["tier"] = tier_of(int(g["points"]))["name"]
            out.append(g)
        return out

    def guest_by_email(self, email: str) -> dict:
        row = self.store.guest_by_email(email or "")
        if row is None:
            raise ValidationError("No guest found with that email", "lookup")
        return row

    def register_guest(self, name: str, phone: str, id_number: str, email: str, country: str = "Egypt") -> dict:
        email = (email or "").strip()
        if "@" not in email or "." not in email.split("@")[-1]:
            raise ValidationError("Enter a valid email address", "format")
        if self.store.guest_by_email(email):
            raise ValidationError("This email is already registered", "format")
        guest = self.service.add_guest(name, phone, id_number)
        self.store.update_guest(guest.id, {"email": email, "country": (country or "Egypt").strip()})
        return self._guest(guest.id)

    def profile(self, guest_id: int) -> dict:
        guest = self._guest(guest_id)
        trips = [self.reservation(r["id"]) for r in self.store.reservations_of(guest_id)]
        stays = [t for t in trips if t["status"] == "checked_out"]
        return {"guest": guest, "tier": tier_of(int(guest["points"])), "trips": trips,
                "nights": sum(t["nights"] for t in stays), "spent": round(sum(t["grand"] for t in stays), 2),
                "reviews": [r for r in self.store.reviews(None, 500) if r["guest_id"] == guest_id],
                "favorites": sorted(self.store.favorites(guest_id))}

    def saved(self, guest_id: int) -> list[dict]:
        ids = self.store.favorites(guest_id)
        return [r for r in self.explore(guest_id)["rooms"] if r["id"] in ids]

    def tasks(self) -> dict:
        rows = self.store.tasks()
        rooms = self.store.room_rows()
        return {"tasks": rows, "rooms": [{"id": r["id"], "number": r["number"], "status": r["status"], "floor": r["floor"],
                                           "type": r["type"]} for r in rooms],
                "counts": {s: sum(1 for t in rows if t["status"] == s) for s in ("open", "doing", "done")}}

    def add_task(self, room_id: int, kind: str, assignee: str = "", note: str = "") -> dict:
        self._room(room_id)
        if kind not in TASK_KINDS:
            raise ValidationError("Unknown task type", "format")
        if kind == "repair":
            self.service.set_room_status(room_id, "maintenance")
        self.store.add_task(room_id, kind, (assignee or "").strip(), (note or "").strip()[:200])
        return self.tasks()

    def advance_task(self, task_id: int, status: str, assignee: str = "") -> dict:
        task = self.store.task(task_id)
        if task is None:
            raise ValidationError("That task does not exist", "lookup")
        if status not in ("open", "doing", "done"):
            raise ValidationError("Unknown task status", "format")
        if status == "doing" and not (assignee or task["assignee"]):
            raise ValidationError("Choose who does this task", "R15")
        self.store.set_task(task_id, status, assignee.strip() if assignee else None)
        if status == "done" and task["kind"] in ("cleaning", "repair") and self.store.open_tasks_for(task["room_id"]) == 0:
            if self._room(task["room_id"])["status"] in ("cleaning", "maintenance"):
                self.service.set_room_status(task["room_id"], "available")
        return self.tasks()

    def set_room_status(self, room_id: int, status: str) -> dict:
        self.service.set_room_status(room_id, status)
        return self.store.room_row(room_id) or {}

    def update_room(self, room_id: int, fields: dict) -> dict:
        self._room(room_id)
        if "price" in fields and fields["price"] not in ("", None):
            self.service.update_price(room_id, float(fields["price"]))
        clean = {k: fields[k] for k in ("title", "description", "view", "theme", "beds") if k in fields}
        for key in ("floor", "capacity", "size_m2"):
            if key in fields and fields[key] not in ("", None):
                try:
                    clean[key] = int(fields[key])
                except (TypeError, ValueError):
                    raise ValidationError("Use whole numbers for floor, capacity and size", "format") from None
        if "capacity" in clean and not 1 <= clean["capacity"] <= 8:
            raise ValidationError("Capacity must be between 1 and 8", "R10")
        self.store.update_room(room_id, clean)
        return self.store.room_row(room_id) or {}

    def add_room(self, f: dict) -> dict:
        room = self.service.add_room(str(f.get("number", "")), str(f.get("type", "")), float(f.get("price") or 0))
        self.update_room(room.id, {k: f[k] for k in ("title", "description", "view", "theme", "beds", "floor", "capacity", "size_m2") if k in f})
        for aid in f.get("amenities", []):
            self.store.link_amenity(room.id, int(aid))
        return self.store.room_row(room.id) or {}

    def rates(self) -> dict:
        return {"seasons": self.store.seasons(), "promos": self.store.promos(), "extras": self.store.extras(),
                "plans": self.store.plans(),
                "weekend": WEEKEND_SURCHARGE, "long_stay_nights": LONG_STAY_NIGHTS, "long_stay": LONG_STAY_DISCOUNT,
                "tiers": [{"name": n, "points": p, "percent": pc} for n, p, pc in reversed(TIERS)],
                "deposit": DEPOSIT_RATE, "late_cancel_hours": LATE_CANCEL_HOURS}

    def add_season(self, name: str, start: str, end: str, multiplier: Any) -> dict:
        if not (name or "").strip():
            raise ValidationError("Name the season", "R17")
        a, b = parse_day(start), parse_day(end)
        if b < a:
            raise ValidationError("The season must end after it starts", "R17")
        try:
            mult = float(multiplier)
        except (TypeError, ValueError):
            raise ValidationError("The price factor must be between 0.5 and 3", "R17") from None
        if not 0.5 <= mult <= 3:
            raise ValidationError("The price factor must be between 0.5 and 3", "R17")
        self.store.add_season(name.strip(), start, end, mult)
        return self.rates()

    def delete_season(self, season_id: int) -> dict:
        self.store.delete_season(season_id)
        return self.rates()

    def add_promo(self, code: str, percent: Any, start: str, end: str, min_nights: Any = 1, uses: Any = 100) -> dict:
        code = (code or "").strip().upper()
        if len(code) < 3 or not code.isalnum():
            raise ValidationError("A promo code has 3 or more letters and digits", "R9")
        if self.store.promo(code):
            raise ValidationError("This promo code already exists", "R9")
        try:
            pct, mn, us = int(percent), int(min_nights or 1), int(uses or 100)
        except (TypeError, ValueError):
            raise ValidationError("Use whole numbers for percent, nights and uses", "R9") from None
        if not 1 <= pct <= 60:
            raise ValidationError("A promo gives 1 to 60 percent", "R9")
        if parse_day(end) < parse_day(start):
            raise ValidationError("The promo must end after it starts", "R9")
        self.store.add_promo(code, pct, start, end, max(1, mn), max(0, us))
        return self.rates()

    def add_service(self, name: str, price: Any, per: str, icon: str = "star") -> dict:
        if not (name or "").strip():
            raise ValidationError("Name the service", "R12")
        try:
            value = float(price)
        except (TypeError, ValueError):
            raise ValidationError("Enter a price", "R12") from None
        if value < 0 or per not in ("stay", "night", "person"):
            raise ValidationError("Enter a price", "R12")
        self.store.add_extra_service(name.strip(), value, per, icon or "star")
        return self.rates()

    def desk_book(self, f: dict) -> dict:
        gid = f.get("guest_id")
        if not gid:
            g = self.register_guest(str(f.get("name", "")), str(f.get("phone", "")), str(f.get("id_number", "")),
                                    str(f.get("email", "")), str(f.get("country", "Egypt")))
            gid = g["id"]
        extras = [{"id": int(i), "quantity": 1} for i in f.get("extras", [])]
        dep = f.get("deposit")
        plan = f.get("plan_id")
        return self.book(int(f["room_id"]), int(gid), f["check_in"], f["check_out"], int(f.get("adults", 1) or 1),
                         int(f.get("children", 0) or 0), f.get("promo", ""), extras, f.get("method", "cash"),
                         f.get("source", "desk"), f.get("requests", ""), float(dep) if dep not in (None, "") else 0.0,
                         int(plan) if plan not in (None, "", 0, "0") else None)

    def desk_search(self, text: str) -> list[dict]:
        if not (text or "").strip():
            return []
        return [self.reservation(r["id"]) for r in self.store.search_reservations(text)]

    def reservations(self, status: str = "", text: str = "") -> list[dict]:
        today = self.today()
        rows = self.store.reservations_window((today - timedelta(days=120)).isoformat(), (today + timedelta(days=200)).isoformat())
        rows += [r for r in self.store.reservations_on(today.isoformat(), "late")]
        out, seen = [], set()
        for r in rows:
            if r["id"] in seen:
                continue
            seen.add(r["id"])
            if status and r["status"] != status:
                continue
            if text and text.lower() not in (r["guest_name"] + r["room_number"]).lower():
                continue
            # the rate plan is part of what the guest pays (breakfast included, half board),
            # so the desk list must not total the stay without it
            r["grand"] = round(float(r["total"]) + float(r["extras_total"]) + float(r.get("plan_total") or 0), 2)
            r["balance"] = round(r["grand"] - float(r["paid"]), 2)
            r["code"] = reservation_code(r["id"])
            out.append(r)
        return sorted(out, key=lambda r: r["check_in"], reverse=True)

    def grid(self, start: str = "", days: int = 14) -> dict:
        first = parse_day(start) if start else self.today() - timedelta(days=2)
        days = max(7, min(31, int(days)))
        end = first + timedelta(days=days)
        rows = self.store.reservations_window(first.isoformat(), end.isoformat())
        rooms = []
        for room in self.store.room_rows():
            bars = []
            for r in rows:
                if r["room_id"] != room["id"]:
                    continue
                a = max(0, (parse_day(r["check_in"]) - first).days)
                b = min(days, (parse_day(r["check_out"]) - first).days)
                bars.append({"id": r["id"], "guest": r["guest_name"], "from": a, "to": b, "status": r["status"],
                             "check_in": r["check_in"], "check_out": r["check_out"], "nights": r["nights"],
                             "open_left": parse_day(r["check_in"]) < first, "open_right": parse_day(r["check_out"]) > end})
            rooms.append({"id": room["id"], "number": room["number"], "type": room["type"], "floor": room["floor"],
                          "status": room["status"], "bars": bars})
        heads = []
        total = len(rooms) or 1
        for i in range(days):
            day = first + timedelta(days=i)
            sold = self.db.occupied_rooms_on(day.isoformat())
            heads.append({"day": day.isoformat(), "weekend": day.weekday() in WEEKEND_DAYS, "today": day == self.today(),
                          "sold": sold, "pct": round(sold / total * 100)})
        return {"start": first.isoformat(), "days": days, "heads": heads, "rooms": rooms}

    def overview(self) -> dict:
        today = self.today()
        day = today.isoformat()
        board = self.service.board(today)
        rooms = self.store.room_rows()
        pays = self.store.payments_between((today - timedelta(days=13)).isoformat(), (today + timedelta(days=1)).isoformat())
        by_day: dict[str, float] = {}
        for p in pays:
            by_day[p["day"]] = by_day.get(p["day"], 0.0) + (-p["amount"] if p["kind"] == "refund" else p["amount"])
        revenue = [{"label": (today - timedelta(days=13 - i)).isoformat()[5:],
                    "value": round(by_day.get((today - timedelta(days=13 - i)).isoformat(), 0.0))} for i in range(14)]
        total = len(rooms) or 1
        trend = []
        for i in range(-6, 8):
            d = today + timedelta(days=i)
            trend.append({"label": d.isoformat()[5:], "value": round(self.db.occupied_rooms_on(d.isoformat()) / total * 100)})
        month_start = today.replace(day=1)
        month_end = (month_start + timedelta(days=32)).replace(day=1)
        scores = [r for r in rooms if r["reviews"]]
        owing = [self.reservation(r["id"]) for r in self.store.reservations_on(day, "in_house")]
        return {
            "day": day, "rooms": board["rooms"], "occupied": board["occupied"], "free": board["free"], "occupancy": board["occupancy"],
            "by_status": board["by_status"],
            "arrivals": [self._brief(r) for r in self.store.reservations_on(day, "arrivals")],
            "departures": [self._brief(r) for r in self.store.reservations_on(day, "departures")],
            "in_house": [self._brief(r) for r in self.store.reservations_on(day, "in_house")],
            "overdue": [self._brief(r) for r in self.store.reservations_on(day, "overdue") + self.store.reservations_on(day, "late")],
            "revenue": revenue, "revenue_today": revenue[-1]["value"], "revenue_14": sum(x["value"] for x in revenue),
            "trend": trend, "open_tasks": len([t for t in self.store.tasks() if t["status"] != "done"]),
            "owed": round(sum(max(0.0, r["balance"]) for r in owing), 2),
            "month_by_type": self.store.revenue_by_type(month_start.isoformat(), month_end.isoformat()),
            "sources": self.store.bookings_by_source(month_start.isoformat(), month_end.isoformat()),
            "statuses": self.store.status_counts(),
            "rating": round(sum(r["rating"] for r in scores) / len(scores), 1) if scores else 0,
            "reviews": self.store.reviews(None, 4),
        }

    def _brief(self, r: dict) -> dict:
        grand = round(float(r["total"]) + float(r["extras_total"]), 2)
        return {"id": r["id"], "code": "SD-%05d" % r["id"], "guest": r["guest_name"], "guest_id": r["guest_id"], "room": r["room_number"],
                "room_type": r["room_type"], "check_in": r["check_in"], "check_out": r["check_out"], "nights": r["nights"],
                "status": r["status"], "source": r["source"], "balance": round(grand - float(r["paid"]), 2), "adults": r["adults"],
                "children": r["children"]}

    def reviews(self) -> dict:
        rows = self.store.reviews(None, 200)
        avg = round(sum(r["rating"] for r in rows) / len(rows), 1) if rows else 0
        return {"reviews": rows, "average": avg, "count": len(rows)}

    def report(self, month: str) -> dict:
        rows = self.service.occupancy_report(month)
        first = datetime.strptime(month, "%Y-%m").date()
        nxt = (first + timedelta(days=32)).replace(day=1)
        sold = sum(r["rooms_sold"] for r in rows)
        total_rooms = (self.db.total_rooms() or 1) * len(rows)
        revenue = round(sum(r["revenue"] for r in rows), 2)
        return {"month": month, "days": rows, "occupancy": round(sold / total_rooms * 100, 1), "revenue": revenue,
                "adr": round(revenue / sold, 2) if sold else 0.0, "revpar": round(revenue / total_rooms, 2),
                "by_type": self.store.revenue_by_type(first.isoformat(), nxt.isoformat()),
                "sources": self.store.bookings_by_source(first.isoformat(), nxt.isoformat())}

    def export_csv(self, month: str, folder: str | None = None) -> str:
        data = self.report(month)
        folder = folder or (os.path.join(os.path.dirname(sys.executable), "reports") if getattr(sys, "frozen", False) else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "reports"))
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, f"staydesk_{month}.csv")
        with open(path, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["date", "rooms_sold", "occupancy_pct", "revenue"])
            for r in data["days"]:
                w.writerow([r["date"], r["rooms_sold"], r["occupancy"], r["revenue"]])
        return path

    def search(self, text: str) -> list[dict]:
        text = (text or "").strip()
        if len(text) < 2:
            return []
        out: list[dict] = []
        for g in self.store.guest_rows():
            if text.lower() in (g["name"] + g["email"] + g["phone"]).lower():
                out.append({"kind": "guest", "id": g["id"], "label": g["name"], "hint": g["email"]})
        for r in self.store.room_rows():
            if text.lower() in (r["number"] + r["title"] + r["type"]).lower():
                out.append({"kind": "room", "id": r["id"], "label": "Room " + r["number"], "hint": r["title"]})
        for r in self.store.search_reservations(text)[:6]:
            out.append({"kind": "reservation", "id": r["id"], "label": "SD-%05d" % r["id"], "hint": r["guest_name"] + " - " + r["room_number"]})
        return out[:12]
