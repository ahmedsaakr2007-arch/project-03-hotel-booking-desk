"""Console tests (course requirement: 3 test cases including bad input).

    python tests/test_console.py
"""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.database import Database                    # noqa: E402
from logic.exceptions import ValidationError           # noqa: E402
from logic.services import ReservationService          # noqa: E402


class StayDeskTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.tmp.close()
        self.db = Database(self.tmp.name)
        self.db.reset()
        self.service = ReservationService(self.db)
        self.room = self.service.add_room("204", "Double", 90)
        self.room2 = self.service.add_room("305", "Double", 95)
        self.broken = self.service.add_room("103", "Single", 70, "maintenance")
        self.mona = self.service.add_guest("Mona Ali", "01012345678", "29001011234567")
        self.omar = self.service.add_guest("Omar Khaled", "01123456789", "29002022345678")
        self.start = date.today() + timedelta(days=10)

    def tearDown(self):
        self.db.close()
        os.unlink(self.tmp.name)

    def day(self, offset: int) -> str:
        return (self.start + timedelta(days=offset)).isoformat()

    # 1 ---------------------------------------------------------------- R1
    def test_overlapping_booking_is_rejected(self):
        self.service.book(self.room.id, self.mona.id, self.day(0), self.day(3))
        with self.assertRaises(ValidationError) as ctx:
            self.service.book(self.room.id, self.omar.id, self.day(2), self.day(5))
        self.assertEqual(ctx.exception.message, "Dates overlap another booking")
        # back-to-back is fine: checkout day is free
        self.service.book(self.room.id, self.omar.id, self.day(3), self.day(5))

    # 2 ---------------------------------------------------------------- R2
    def test_six_nights_get_ten_percent_off(self):
        quote = self.service.quote(self.room.id, self.day(0), self.day(6))
        self.assertEqual(quote.nights, 6)
        subtotal = quote.base + quote.weekend_extra
        self.assertAlmostEqual(quote.discount, round(subtotal * 0.10, 2), places=2)
        self.assertAlmostEqual(quote.total, round(subtotal - quote.discount, 2), places=2)
        short = self.service.quote(self.room.id, self.day(0), self.day(5))
        self.assertEqual(short.discount, 0.0)

    # 3 ---------------------------------------------------------------- R3
    def test_checkout_before_checkin_is_rejected(self):
        with self.assertRaises(ValidationError) as ctx:
            self.service.book(self.room.id, self.mona.id, self.day(4), self.day(2))
        self.assertEqual(ctx.exception.message, "Check-out must be after check-in")

    # 4 ---------------------------------------------------------------- R4
    def test_stay_longer_than_thirty_nights_is_rejected(self):
        with self.assertRaises(ValidationError) as ctx:
            self.service.book(self.room.id, self.mona.id, self.day(0), self.day(31))
        self.assertEqual(ctx.exception.message, "Stay must be 1-30 nights")

    # 5 ---------------------------------------------------------------- R5
    def test_check_in_before_the_check_in_date_is_rejected(self):
        reservation = self.service.book(self.room.id, self.mona.id, self.day(3), self.day(5))
        with self.assertRaises(ValidationError) as ctx:
            self.service.check_in(reservation.id, today=date.today())
        self.assertEqual(ctx.exception.message, "Too early to check in")
        checked = self.service.check_in(reservation.id,
                                        today=self.start + timedelta(days=3))
        self.assertEqual(checked.status, "checked_in")

    # 6 ---------------------------------------------------------------- R6
    def test_late_cancellation_charges_one_night(self):
        # check-in tomorrow: less than 48 hours away, so a night is charged
        soon_in = (date.today() + timedelta(days=1)).isoformat()
        soon_out = (date.today() + timedelta(days=3)).isoformat()
        reservation = self.service.book(self.room.id, self.mona.id, soon_in, soon_out)
        late = self.service.cancel(reservation.id, now=datetime.now())
        self.assertGreater(late["fee"], 0)
        self.assertEqual(late["message"], "Late cancellation: 1 night fee")

        early = self.service.book(self.room2.id, self.omar.id, self.day(20), self.day(22))
        free = self.service.cancel(early.id, now=datetime.now())
        self.assertEqual(free["fee"], 0.0)
        self.assertEqual(free["message"], "Cancelled free of charge")

    # 7 ---------------------------------------------------------------- R7
    def test_weekend_nights_cost_more(self):
        # find a Friday inside the stay and compare with a Sun-Thu stay
        quote = self.service.quote(self.room.id, self.day(0), self.day(7))
        self.assertGreater(quote.weekend_extra, 0)
        self.assertGreater(quote.weekend_nights, 0)

    # 8 ---------------------------------------------------------------- R8
    def test_room_under_maintenance_cannot_be_booked(self):
        with self.assertRaises(ValidationError) as ctx:
            self.service.book(self.broken.id, self.mona.id, self.day(0), self.day(2))
        self.assertEqual(ctx.exception.message, "Room not available")

    # 9 ------------------------------------------------------- check-out flow
    def test_check_out_marks_the_room_for_cleaning(self):
        reservation = self.service.book(self.room.id, self.mona.id,
                                        date.today().isoformat(),
                                        (date.today() + timedelta(days=2)).isoformat())
        self.service.check_in(reservation.id, today=date.today())
        self.service.check_out(reservation.id, today=date.today())
        self.assertEqual(self.service.room(self.room.id).status, "cleaning")

    # 10 ------------------------------------------------------------ search
    def test_search_hides_booked_and_broken_rooms(self):
        self.service.book(self.room.id, self.mona.id, self.day(0), self.day(3))
        free = [f["room"].number for f in self.service.search(self.day(0), self.day(3))]
        self.assertNotIn("204", free)
        self.assertNotIn("103", free)          # maintenance
        self.assertIn("305", free)

    # 11 --------------------------------------------------- occupancy report
    def test_occupancy_report_and_csv(self):
        self.service.book(self.room.id, self.mona.id, self.day(0), self.day(3))
        month = self.start.strftime("%Y-%m")
        rows = self.service.occupancy_report(month)
        self.assertTrue(28 <= len(rows) <= 31)          # one row per day of the month
        sold = sum(r["rooms_sold"] for r in rows)
        self.assertGreaterEqual(sold, 3)
        path = self.service.export_report_csv(month, folder=self.tmp.name + "_reports")
        self.assertTrue(os.path.exists(path))
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("date,rooms_sold,occupancy_pct,revenue", text)

    # 12 ------------------------------------------------------- guest rules
    def test_bad_phone_and_duplicate_id_are_rejected(self):
        with self.assertRaises(ValidationError) as ctx:
            self.service.add_guest("Bad Phone", "123", "11111222223333")
        self.assertEqual(ctx.exception.message, "Phone must be 8 to 15 digits")
        with self.assertRaises(ValidationError) as ctx2:
            self.service.add_guest("Copy Cat", "01099998888", "29001011234567")
        self.assertEqual(ctx2.exception.message, "That ID number is already registered")


if __name__ == "__main__":
    unittest.main(verbosity=2)
