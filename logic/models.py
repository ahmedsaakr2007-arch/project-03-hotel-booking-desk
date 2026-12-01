"""Logic tier: OOP models and the pricing policy (W5, W6)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

from .exceptions import ValidationError

ROOM_TYPES = ("Single", "Double", "Suite")
ROOM_STATUSES = ("available", "maintenance", "cleaning")
RESERVATION_STATUSES = ("booked", "checked_in", "checked_out", "cancelled")
WEEKEND_DAYS = (4, 5)          # Friday and Saturday (Egyptian weekend)
WEEKEND_SURCHARGE = 0.20       # R7
LONG_STAY_NIGHTS = 5           # R2: 10% off after 5 nights
LONG_STAY_DISCOUNT = 0.10
MAX_NIGHTS = 30                # R4
LATE_CANCEL_HOURS = 48         # R6


def parse_day(value: str) -> date:
    if not isinstance(value, str):
        raise ValidationError("Dates must look like 2026-12-01", "format")
    try:
        return datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except ValueError:
        raise ValidationError("Dates must look like 2026-12-01", "format") from None


@dataclass
class Room:
    id: int
    number: str
    type: str
    price_per_night: float
    status: str = "available"

    def validate(self) -> None:
        if not self.number or not str(self.number).strip():
            raise ValidationError("Room number is required", "format")
        if self.type not in ROOM_TYPES:
            raise ValidationError("Room type must be Single, Double or Suite", "format")
        if self.price_per_night is None or float(self.price_per_night) <= 0:
            raise ValidationError("Price per night must be above zero", "format")
        if self.status not in ROOM_STATUSES:
            raise ValidationError("Unknown room status", "format")

    def bookable(self) -> bool:
        """R8: only an available room can be booked."""
        return self.status == "available"

    @classmethod
    def from_row(cls, row) -> "Room":
        return cls(row["id"], row["number"], row["type"],
                   float(row["price_per_night"]), row["status"])


@dataclass
class Guest:
    id: int
    name: str
    phone: str
    id_number: str

    def validate(self) -> None:
        if not self.name or len(self.name.strip()) < 2:
            raise ValidationError("Guest name is required", "format")
        digits = "".join(ch for ch in (self.phone or "") if ch.isdigit())
        if not 8 <= len(digits) <= 15:
            raise ValidationError("Phone must be 8 to 15 digits", "format")
        if not self.id_number or len(str(self.id_number).strip()) < 5:
            raise ValidationError("ID number is required", "format")

    @classmethod
    def from_row(cls, row) -> "Guest":
        return cls(row["id"], row["name"], row["phone"], row["id_number"])


@dataclass
class Reservation:
    id: int
    room_id: int
    guest_id: int
    check_in: str
    check_out: str
    nights: int = 1
    total: float = 0.0
    status: str = "booked"

    def validate(self) -> None:
        start = parse_day(self.check_in)
        end = parse_day(self.check_out)
        if end <= start:                                  # R3
            raise ValidationError("Check-out must be after check-in", "R3")
        if not 1 <= self.nights <= MAX_NIGHTS:            # R4
            raise ValidationError("Stay must be 1-30 nights", "R4")
        if self.status not in RESERVATION_STATUSES:
            raise ValidationError("Unknown reservation status", "format")

    @classmethod
    def from_row(cls, row) -> "Reservation":
        return cls(row["id"], row["room_id"], row["guest_id"], row["check_in"],
                   row["check_out"], row["nights"], float(row["total"]), row["status"])


@dataclass
class PriceBreakdown:
    nights: int
    base: float
    weekend_extra: float
    discount: float
    total: float
    weekend_nights: int
    lines: list = field(default_factory=list)


class PricingPolicy:
    """R2 and R7: nights x price, weekend +20%, 10% off after 5 nights."""

    def __init__(self, price_per_night: float):
        self.price = float(price_per_night)

    def nights(self, check_in: str, check_out: str) -> int:
        return (parse_day(check_out) - parse_day(check_in)).days

    def quote(self, check_in: str, check_out: str) -> PriceBreakdown:
        start = parse_day(check_in)
        nights = self.nights(check_in, check_out)
        if nights < 1:
            raise ValidationError("Check-out must be after check-in", "R3")
        base = 0.0
        weekend_extra = 0.0
        weekend_nights = 0
        for offset in range(nights):
            day = start + timedelta(days=offset)
            if day.weekday() in WEEKEND_DAYS:             # R7
                base += self.price
                weekend_extra += self.price * WEEKEND_SURCHARGE
                weekend_nights += 1
            else:
                base += self.price
        discount = 0.0
        subtotal = base + weekend_extra
        if nights > LONG_STAY_NIGHTS:                     # R2
            discount = round(subtotal * LONG_STAY_DISCOUNT, 2)
        total = round(subtotal - discount, 2)
        lines = [f"{nights} nights x {self.price:g} = {base:g}"]
        if weekend_nights:
            lines.append(f"Weekend +20% ({weekend_nights} nights) = {weekend_extra:g}")
        if discount:
            lines.append(f"Long stay discount 10% = -{discount:g}")
        lines.append(f"Total = {total:g}")
        return PriceBreakdown(nights, base, weekend_extra, discount, total,
                              weekend_nights, lines)
