"""Tests of the v2 rules R9-R17 (promo codes, capacity, reviews, extras, payments, check-out, housekeeping, loyalty, seasons)."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.database import Database          # noqa: E402
from logic.exceptions import ValidationError  # noqa: E402
from logic.hub import StayHub, tier_of       # noqa: E402


class HubTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.tmp.close()
        self.db = Database(self.tmp.name)
        self.db.reset()
        self.hub = StayHub(self.db)
        self.room = self.hub.service.add_room("201", "Double", 100)
        self.hub.update_room(self.room.id, {"capacity": 2, "title": "Test double"})
        self.guest = self.hub.register_guest("Mona Ali", "01012345678", "29001011234567", "mona@mail.test")["id"]
        self.today = date.today()
        self.ci = (self.today + timedelta(days=20)).isoformat()
        self.co = (self.today + timedelta(days=22)).isoformat()
        self.hub.add_promo("TEST10", 10, (self.today - timedelta(days=1)).isoformat(), (self.today + timedelta(days=60)).isoformat(), 2, 1)

    def tearDown(self):
        self.db.close()
        os.unlink(self.tmp.name)

    def book(self, **kw):
        args: dict = dict(room_id=self.room.id, guest_id=self.guest, check_in=self.ci, check_out=self.co, adults=2, children=0)
        args.update(kw)
        return self.hub.book(**args)

    def room_row(self) -> dict:
        return self.hub.store.room_row(self.room.id) or {}

    def rule(self, fn, text):
        with self.assertRaises(ValidationError) as ctx:
            fn()
        self.assertEqual(ctx.exception.message, text)

    def test_r9_promo_rules(self):
        self.rule(lambda: self.book(promo="NOPE"), "This promo code does not exist")
        self.rule(lambda: self.hub.quote(self.room.id, self.ci, (self.today + timedelta(days=21)).isoformat(), "TEST10"), "This promo code needs a longer stay")
        res = self.book(promo="TEST10")
        self.assertEqual(res["promo_code"], "TEST10")
        other = self.hub.register_guest("Omar", "01123456789", "29002022345678", "omar@mail.test")["id"]
        self.rule(lambda: self.book(promo="TEST10", guest_id=other, check_in=(self.today + timedelta(days=30)).isoformat(),
                                    check_out=(self.today + timedelta(days=32)).isoformat()), "This promo code has been used up")

    def test_rate_plan_rides_on_the_booking(self):
        self.hub.store.add_plan("Breakfast included", "The room, taxes and breakfast for every guest.", 9)
        plan = [p for p in self.hub.store.plans() if p["name"] == "Breakfast included"][0]
        quote = self.hub.quote(self.room.id, self.ci, self.co, "", self.guest, [], 2, 0, plan["id"])
        self.assertEqual(quote["plan"]["name"], "Breakfast included")
        self.assertEqual(quote["plan_total"], 18.0)                     # 2 nights x 9
        self.assertAlmostEqual(quote["grand"], round(quote["rooms_total"] + 18.0, 2), places=2)
        res = self.book(plan_id=plan["id"])
        self.assertEqual(res["plan_name"], "Breakfast included")
        self.assertEqual(res["plan_includes"], "The room, taxes and breakfast for every guest.")
        self.assertEqual(res["plan_total"], 18.0)
        self.assertAlmostEqual(res["grand"], round(res["total"] + res["extras_total"] + 18.0, 2), places=2)
        plain = self.book(check_in=(self.today + timedelta(days=40)).isoformat(),
                          check_out=(self.today + timedelta(days=41)).isoformat())
        self.assertEqual(plain["plan_name"], "")
        self.assertEqual(plain["plan_total"], 0.0)
        self.rule(lambda: self.book(plan_id=999, check_in=(self.today + timedelta(days=50)).isoformat(),
                                    check_out=(self.today + timedelta(days=51)).isoformat()),
                  "That rate plan does not exist")

    def test_r10_capacity(self):
        self.rule(lambda: self.book(adults=2, children=1), "This room sleeps fewer guests")

    def test_r13_deposit_and_payment_limit(self):
        res = self.book()
        self.assertAlmostEqual(res["paid"], round(res["grand"] * 0.2, 2), places=2)
        self.rule(lambda: self.hub.pay(res["id"], res["balance"] + 5, "cash"), "The payment is more than the balance")
        self.rule(lambda: self.hub.pay(res["id"], 0, "cash"), "Enter an amount above zero")
        done = self.hub.pay(res["id"], res["balance"], "card")
        self.assertAlmostEqual(done["balance"], 0.0, places=2)

    def test_r12_extras_add_to_the_bill(self):
        self.hub.store.add_extra_service("Breakfast", 10, "person", "utensils")
        res = self.book()
        res = self.hub.add_extra(res["id"], 1, 1)
        self.assertEqual(res["extras_total"], 20.0)
        self.rule(lambda: self.hub.add_extra(res["id"], 1, 99), "Quantity must be between 1 and 20")

    def test_r14_r15_checkout_needs_payment_and_creates_cleaning(self):
        ci = self.today.isoformat()
        co = (self.today + timedelta(days=1)).isoformat()
        res = self.book(check_in=ci, check_out=co)
        self.hub.check_in(res["id"])
        self.rule(lambda: self.hub.check_out(res["id"]), "Settle the balance before check-out")
        self.hub.pay(res["id"], res["balance"], "cash")
        out = self.hub.check_out(res["id"])
        self.assertEqual(out["status"], "checked_out")
        tasks = self.hub.tasks()
        self.assertEqual(tasks["counts"]["open"], 1)
        self.assertEqual(self.room_row()["status"], "cleaning")
        self.rule(lambda: self.hub.advance_task(tasks["tasks"][0]["id"], "doing"), "Choose who does this task")
        self.hub.advance_task(tasks["tasks"][0]["id"], "doing", "Hanan")
        self.hub.advance_task(tasks["tasks"][0]["id"], "done")
        self.assertEqual(self.room_row()["status"], "available")

    def test_r11_review_after_checkout_only_once(self):
        ci = self.today.isoformat()
        res = self.book(check_in=ci, check_out=(self.today + timedelta(days=1)).isoformat())
        self.rule(lambda: self.hub.add_review(res["id"], 9, "Nice"), "You can review a stay after check-out")
        self.hub.check_in(res["id"])
        self.hub.pay(res["id"], res["balance"], "cash")
        self.hub.check_out(res["id"])
        self.rule(lambda: self.hub.add_review(res["id"], 11, "x"), "Rating must be between 1 and 10")
        self.hub.add_review(res["id"], 9, "Great")
        self.rule(lambda: self.hub.add_review(res["id"], 9, "Again"), "You already reviewed this stay")
        self.assertEqual(self.room_row()["reviews"], 1)

    def test_r16_loyalty_discount_and_tier(self):
        self.assertEqual(tier_of(0)["name"], "Silver")
        self.assertEqual(tier_of(600)["name"], "Gold")
        self.assertEqual(tier_of(2000)["percent"], 10)
        plain = self.hub.quote(self.room.id, self.ci, self.co, "", self.guest)["rooms_total"]
        self.hub.store.add_points(self.guest, 600)
        gold = self.hub.quote(self.room.id, self.ci, self.co, "", self.guest)["rooms_total"]
        self.assertAlmostEqual(gold, round(plain * 0.95, 2), places=1)

    def test_r17_season_changes_the_price(self):
        base = self.hub.quote(self.room.id, self.ci, self.co)["rooms_total"]
        self.hub.add_season("Peak", self.ci, self.co, 1.5)
        peak = self.hub.quote(self.room.id, self.ci, self.co)["rooms_total"]
        self.assertGreater(peak, base * 1.4)
        self.rule(lambda: self.hub.add_season("Bad", self.ci, self.co, 5), "The price factor must be between 0.5 and 3")

    def test_cancel_refunds_deposit_minus_fee(self):
        res = self.book()
        out = self.hub.cancel(res["id"])
        self.assertEqual(out["fee"], 0.0)
        self.assertAlmostEqual(out["refund"], res["paid"], places=2)

    def test_grid_and_overview_answer(self):
        self.book()
        grid = self.hub.grid(self.ci, 7)
        self.assertEqual(len(grid["rooms"][0]["bars"]), 1)
        self.assertIn("occupancy", self.hub.overview())


if __name__ == "__main__":
    unittest.main(verbosity=2)
