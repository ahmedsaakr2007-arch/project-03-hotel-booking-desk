"""Logic tier: booking rules R1-R8 (StayDesk).

ReservationService is the only class the UI talks to.
"""

from __future__ import annotations

import csv
import os
import sys
from datetime import date, datetime, timedelta

from data.database import Database

from .exceptions import ValidationError
from .models import (LATE_CANCEL_HOURS, MAX_NIGHTS, WEEKEND_DAYS,
                     WEEKEND_SURCHARGE, Guest, PriceBreakdown, PricingPolicy,
                     Reservation, Room, parse_day, reservation_code)


class ReservationService:
    def __init__(self, db: Database):
        self.db = db

    def add_room(self, number: str, room_type: str, price_per_night: float,
                 status: str = "available") -> Room:
        room = Room(0, str(number or "").strip(), room_type,
                    float(price_per_night or 0), status)
        room.validate()
        if self.db.room_by_number(room.number) is not None:
            raise ValidationError("A room with that number already exists", "format")
        room.id = self.db.add_room(room.number, room.type, room.price_per_night, room.status)
        return room

    def rooms(self) -> list[Room]:
        return [Room.from_row(r) for r in self.db.list_rooms()]

    def room(self, room_id: int) -> Room:
        row = self.db.get_room(room_id)
        if row is None:
            raise ValidationError("That room does not exist", "lookup")
        return Room.from_row(row)

    def set_room_status(self, room_id: int, status: str) -> Room:
        room = self.room(room_id)
        if status not in ("available", "maintenance", "cleaning"):
            raise ValidationError("Unknown room status", "format")
        self.db.set_room_status(room_id, status)
        room.status = status
        return room

    def update_price(self, room_id: int, price: float) -> Room:
        room = self.room(room_id)
        if price is None or float(price) <= 0:
            raise ValidationError("Price per night must be above zero", "format")
        self.db.update_room_price(room_id, float(price))
        room.price_per_night = float(price)
        return room

    def add_guest(self, name: str, phone: str, id_number: str) -> Guest:
        guest = Guest(0, (name or "").strip(), (phone or "").strip(),
                      str(id_number or "").strip())
        guest.validate()
        if self.db.guest_by_id_number(guest.id_number) is not None:
            raise ValidationError("That ID number is already registered", "format")
        guest.id = self.db.add_guest(guest.name, guest.phone, guest.id_number)
        return guest

    def guests(self) -> list[Guest]:
        return [Guest.from_row(r) for r in self.db.list_guests()]

    def find_guest(self, text: str) -> list[Guest]:
        return [Guest.from_row(r) for r in self.db.find_guest(text)]

    def guest(self, guest_id: int) -> Guest:
        row = self.db.get_guest(guest_id)
        if row is None:
            raise ValidationError("That guest does not exist", "lookup")
        return Guest.from_row(row)

    def search(self, check_in: str, check_out: str,
               room_type: str | None = None) -> list[dict]:
        self._check_dates(check_in, check_out)
        rows = self.db.free_rooms(check_in, check_out, room_type or None)
        out = []
        for row in rows:
            room = Room.from_row(row)
            quote = PricingPolicy(room.price_per_night).quote(check_in, check_out)
            out.append({"room": room, "nights": quote.nights, "total": quote.total,
                        "breakdown": quote})
        return out

    @staticmethod
    def _clash_message(rows: list[dict]) -> str:
        """R1: say which booking the dates collide with, so the desk can find it."""
        first = rows[0]
        when = " to ".join(parse_day(first[k]).strftime("%d %b").lstrip("0")
                           for k in ("check_in", "check_out"))
        more = " and %d more" % (len(rows) - 1) if len(rows) > 1 else ""
        return ("Dates overlap reservation %s (%s, %s)%s"
                % (reservation_code(first["id"]), first["guest_name"], when, more))

    def _check_dates(self, check_in: str, check_out: str) -> int:
        start = parse_day(check_in)
        end = parse_day(check_out)
        if end <= start:
            raise ValidationError("Check-out must be after check-in", "R3")
        nights = (end - start).days
        if not 1 <= nights <= MAX_NIGHTS:
            raise ValidationError("Stay must be 1-30 nights", "R4")
        return nights

    def quote(self, room_id: int, check_in: str, check_out: str) -> PriceBreakdown:
        room = self.room(room_id)
        self._check_dates(check_in, check_out)
        return PricingPolicy(room.price_per_night).quote(check_in, check_out)

    def book(self, room_id: int, guest_id: int, check_in: str,
             check_out: str) -> Reservation:
        room = self.room(room_id)
        guest = self.guest(guest_id)
        guest.validate()
        nights = self._check_dates(check_in, check_out)

        if not room.bookable():
            raise ValidationError("Room not available", "R8")
        clash = self.db.overlapping_reservations(room.id, check_in, check_out)
        if clash:
            raise ValidationError(self._clash_message(clash), "R1")

        quote = PricingPolicy(room.price_per_night).quote(check_in, check_out)
        reservation = Reservation(0, room.id, guest.id, check_in, check_out,
                                  nights, quote.total, "booked")
        reservation.validate()
        reservation.id = self.db.add_reservation(room.id, guest.id, check_in,
                                                 check_out, nights, quote.total)
        return reservation

    def cancel(self, reservation_id: int, now: datetime | None = None) -> dict:
        """R6: free when 48+ hours before check-in, otherwise one night is charged."""
        now = now or datetime.now()
        row = self.db.get_reservation(reservation_id)
        if row is None:
            raise ValidationError("That reservation does not exist", "lookup")
        reservation = Reservation.from_row(row)
        if reservation.status in ("cancelled", "checked_out"):
            raise ValidationError("That reservation is already closed", "R6")

        start = datetime.combine(parse_day(reservation.check_in), datetime.min.time())
        room = self.room(reservation.room_id)
        if now <= start - timedelta(hours=LATE_CANCEL_HOURS):
            fee = 0.0
            message = "Cancelled free of charge"
        else:
            fee = round(room.price_per_night *
                        (1 + WEEKEND_SURCHARGE if start.weekday() in WEEKEND_DAYS else 1), 2)
            message = "Late cancellation: 1 night fee"
        self.db.set_reservation_status(reservation_id, "cancelled", fee)
        return {"reservation_id": reservation_id, "fee": fee, "message": message}

    def check_in(self, reservation_id: int, today: date | None = None) -> Reservation:
        """R5: check-in only on or after the check-in date."""
        today = today or date.today()
        row = self.db.get_reservation(reservation_id)
        if row is None:
            raise ValidationError("That reservation does not exist", "lookup")
        reservation = Reservation.from_row(row)
        if reservation.status != "booked":
            raise ValidationError("Only a booked reservation can check in", "R5")
        if today < parse_day(reservation.check_in):
            raise ValidationError("Too early to check in", "R5")
        self.db.set_reservation_status(reservation_id, "checked_in")
        reservation.status = "checked_in"
        return reservation

    def check_out(self, reservation_id: int, today: date | None = None) -> Reservation:
        today = today or date.today()
        row = self.db.get_reservation(reservation_id)
        if row is None:
            raise ValidationError("That reservation does not exist", "lookup")
        reservation = Reservation.from_row(row)
        if reservation.status != "checked_in":
            raise ValidationError("That guest is not checked in", "lookup")
        self.db.set_reservation_status(reservation_id, "checked_out")
        self.db.set_room_status(reservation.room_id, "cleaning")
        reservation.status = "checked_out"
        return reservation

    def board(self, day: date | None = None) -> dict:
        day = day or date.today()
        text = day.isoformat()
        rooms = self.rooms()
        occupied = self.db.occupied_rooms_on(text)
        return {
            "day": text,
            "rooms": len(rooms),
            "occupied": occupied,
            "free": len(rooms) - occupied,
            "occupancy": round(occupied / len(rooms) * 100, 1) if rooms else 0.0,
            "arrivals": [dict(r) for r in self.db.arrivals(text)],
            "departures": [dict(r) for r in self.db.departures(text)],
            "in_house": [dict(r) for r in self.db.in_house(text)],
            "by_status": {status: sum(1 for r in rooms if r.status == status)
                          for status in ("available", "cleaning", "maintenance")},
        }

    def occupancy_report(self, month: str) -> list[dict]:
        """One row per day of the month: rooms sold, occupancy %, revenue."""
        try:
            first = datetime.strptime(month, "%Y-%m").date()
        except ValueError:
            raise ValidationError("Month must look like 2026-12", "format") from None
        next_month = (first.replace(day=28) + timedelta(days=4)).replace(day=1)
        total_rooms = self.db.total_rooms() or 1
        rows = []
        day = first
        while day < next_month:
            text = day.isoformat()
            sold = self.db.occupied_rooms_on(text)
            revenue = self.db.revenue_between(text, (day + timedelta(days=1)).isoformat())
            rows.append({"date": text, "rooms_sold": sold,
                         "occupancy": round(sold / total_rooms * 100, 1),
                         "revenue": round(revenue, 2)})
            day += timedelta(days=1)
        return rows

    def export_report_csv(self, month: str, folder: str | None = None) -> str:
        rows = self.occupancy_report(month)
        folder = folder or (os.path.join(os.path.dirname(sys.executable), "reports") if getattr(sys, "frozen", False) else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "reports"))
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, f"occupancy_{month}.csv")
        with open(path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow(["date", "rooms_sold", "occupancy_pct", "revenue"])
            for row in rows:
                writer.writerow([row["date"], row["rooms_sold"], row["occupancy"],
                                 row["revenue"]])
        return path

    def export_reservations_csv(self, start: str, end: str,
                                folder: str | None = None) -> str:
        rows = self.db.reservations_between(start, end)
        folder = folder or (os.path.join(os.path.dirname(sys.executable), "reports") if getattr(sys, "frozen", False) else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "reports"))
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, f"reservations_{start}_{end}.csv")
        with open(path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow(["id", "room", "type", "guest", "check_in", "check_out",
                             "nights", "total", "status"])
            for row in rows:
                writer.writerow([row["id"], row["number"], row["type"], row["guest_name"],
                                 row["check_in"], row["check_out"], row["nights"],
                                 row["total"], row["status"]])
        return path
