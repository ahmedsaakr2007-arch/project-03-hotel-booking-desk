"""Sample data for the StayDesk demo: 24 rooms on 4 floors, amenities, seasons, promo codes, extras,
16 guests, about 70 reservations around today with payments, reviews and housekeeping tasks.

    python data/seed.py
"""

from __future__ import annotations

import os
import random
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.database import Database                    # noqa: E402
from logic.exceptions import ValidationError           # noqa: E402
from logic.hub import StayHub                          # noqa: E402

AMENITIES = [("Free WiFi", "wifi"), ("Air conditioning", "snow"), ("Balcony", "sun"), ("Minibar", "coffee"), ("Smart TV", "tv"),
             ("Safe box", "lock"), ("Bathtub", "tub"), ("Coffee machine", "coffee"), ("Pool access", "pool"), ("Sea view", "wave"),
             ("Work desk", "file"), ("Kitchenette", "utensils")]

ROOMS = [
    ("101", "Single", 70, 1, 1, "1 single bed", 18, "Garden", "garden", "Cosy Garden Single"),
    ("102", "Single", 72, 1, 2, "1 double bed", 20, "Garden", "garden", "Garden Studio"),
    ("103", "Single", 75, 1, 1, "1 single bed", 19, "Courtyard", "city", "Courtyard Single"),
    ("104", "Single", 68, 1, 1, "1 single bed", 17, "City", "city", "City Nook"),
    ("201", "Double", 90, 2, 2, "1 queen bed", 28, "Pool", "pool", "Poolside Double"),
    ("202", "Double", 92, 2, 3, "1 queen + 1 sofa bed", 30, "Pool", "pool", "Pool Family Double"),
    ("203", "Double", 95, 2, 2, "1 queen bed", 28, "Sea", "sea", "Sea Breeze Double"),
    ("204", "Double", 90, 2, 2, "2 single beds", 27, "City", "city", "Twin City Room"),
    ("205", "Double", 95, 2, 3, "1 queen + 1 single", 32, "Sea", "sea", "Sea View Triple"),
    ("206", "Double", 88, 2, 2, "1 queen bed", 26, "Garden", "garden", "Garden Double"),
    ("301", "Double", 98, 3, 2, "1 king bed", 31, "Sea", "sea", "Deluxe King, Sea View"),
    ("302", "Double", 95, 3, 2, "1 queen bed", 29, "City", "desert", "Skyline Double"),
    ("303", "Double", 97, 3, 3, "1 queen + 1 sofa bed", 33, "Pool", "pool", "Pool View Family"),
    ("304", "Double", 93, 3, 2, "2 single beds", 28, "Garden", "garden", "Quiet Twin"),
    ("305", "Double", 99, 3, 2, "1 king bed", 32, "Sea", "sea", "Premier King"),
    ("306", "Double", 94, 3, 2, "1 queen bed", 29, "City", "desert", "Sunset Double"),
    ("401", "Single", 78, 4, 2, "1 double bed", 22, "Sea", "sea", "Top Floor Studio"),
    ("402", "Single", 76, 4, 1, "1 single bed", 20, "City", "city", "Sky Single"),
    ("410", "Suite", 160, 4, 4, "1 king + 2 single", 62, "Sea", "suite", "Royal Sea Suite"),
    ("411", "Suite", 170, 4, 4, "1 king + sofa bed", 66, "Sea", "suite", "Presidential Suite"),
    ("412", "Suite", 150, 4, 3, "1 king + 1 single", 55, "Pool", "suite", "Pool Junior Suite"),
    ("413", "Suite", 155, 4, 3, "1 king bed + lounge", 58, "City", "desert", "Skyline Suite"),
    ("414", "Suite", 145, 4, 3, "1 queen + 1 sofa bed", 52, "Garden", "garden", "Garden Suite"),
    ("415", "Suite", 185, 4, 5, "2 king beds", 78, "Sea", "suite", "Grand Family Suite"),
]
BY_TYPE = {"Single": [0, 1, 4, 5, 10], "Double": [0, 1, 2, 4, 5, 7, 10], "Suite": list(range(12))}

EXTRAS = [("Breakfast buffet", 9, "person", "utensils"), ("Airport transfer", 35, "stay", "car"), ("Spa session", 45, "person", "spa"),
          ("Late check-out", 25, "stay", "clock"), ("Extra bed", 15, "night", "bed"), ("Dinner for two", 60, "stay", "utensils"),
          ("Laundry bag", 12, "stay", "box")]

PLANS = [("Room only", "The room and taxes. Breakfast is charged separately.", 0),
         ("Breakfast included", "The room, taxes and the breakfast buffet for every guest.", 9),
         ("Half board", "The room, taxes, breakfast and dinner for every guest.", 24)]

GUESTS = [("Mona Ali", "01012345678", "29001011234567", "mona.ali@mail.test", "Egypt"),
          ("Omar Khaled", "01123456789", "29002022345678", "omar.khaled@mail.test", "Egypt"),
          ("Sara Hassan", "01234567891", "29503033456789", "sara.hassan@mail.test", "Egypt"),
          ("Youssef Adel", "01555667788", "28804044567890", "youssef.adel@mail.test", "Egypt"),
          ("Nada Fouad", "01098765432", "30005055678901", "nada.fouad@mail.test", "Egypt"),
          ("Lukas Meyer", "4915112345678", "P7723410", "lukas.meyer@mail.test", "Germany"),
          ("Emma Wilson", "447911123456", "P5530918", "emma.wilson@mail.test", "United Kingdom"),
          ("Hiro Tanaka", "819012345678", "P3381290", "hiro.tanaka@mail.test", "Japan"),
          ("Sofia Rossi", "393331234567", "P9012345", "sofia.rossi@mail.test", "Italy"),
          ("Karim Nasser", "971501234567", "P4455661", "karim.nasser@mail.test", "UAE"),
          ("Laila Haddad", "96279123456", "P1020304", "laila.haddad@mail.test", "Jordan"),
          ("Ivan Petrov", "79161234567", "P8877665", "ivan.petrov@mail.test", "Serbia"),
          ("Amira Salem", "01277889900", "29206067890123", "amira.salem@mail.test", "Egypt"),
          ("Tom Becker", "12025550143", "P6600123", "tom.becker@mail.test", "USA"),
          ("Noor Rahman", "923001234567", "P2299001", "noor.rahman@mail.test", "Pakistan"),
          ("Chloe Martin", "33612345678", "P1133557", "chloe.martin@mail.test", "France")]

REVIEWS = ["Spotless room and a lovely view. The staff were very helpful.", "Great value, quiet at night and the bed was very comfortable.",
           "Breakfast was excellent and check-in took two minutes.", "Nice stay overall, the air conditioning was a little loud.",
           "Perfect for a family trip. The kids loved the pool.", "Clean, modern and close to everything. Would book again.",
           "The balcony view at sunset was the highlight of our trip."]


def seed(db_path: str | None = None, today: date | None = None) -> Database:
    db = Database(db_path)
    db.reset()
    hub = StayHub(db)
    st = hub.store
    today = today or date.today()
    rng = random.Random(11)

    for name, icon in AMENITIES:
        st.add_amenity(name, icon)
    for number, kind, price, floor, cap, beds, size, view, theme, title in ROOMS:
        room = hub.service.add_room(number, kind, price)
        hub.update_room(room.id, {"floor": floor, "capacity": cap, "beds": beds, "size_m2": size, "view": view, "theme": theme, "title": title,
                                  "description": f"{title}: {size} m2 on floor {floor}, {beds}, {view.lower()} view. Quiet, bright and "
                                                 "freshly renovated, with a private bathroom and daily housekeeping."})
        picks = {0, 1, 4, 5} | set(rng.sample(BY_TYPE[kind], 3))
        if view == "Sea":
            picks.add(9)
        if view == "Pool":
            picks.add(8)
        if kind == "Suite":
            picks |= {2, 3, 6, 7, 11}
        for idx in picks:
            st.link_amenity(room.id, idx + 1)
    for name, price, per, icon in EXTRAS:
        st.add_extra_service(name, price, per, icon)
    for name, includes, per_night in PLANS:
        st.add_plan(name, includes, per_night)
    st.add_season("Winter holidays", f"{today.year}-12-15", f"{today.year + 1}-01-05", 1.35)
    st.add_season("Spring break", f"{today.year}-04-01", f"{today.year}-04-20", 1.15)
    st.add_season("Summer peak", f"{today.year}-07-01", f"{today.year}-08-31", 1.25)
    st.add_season("Low season", f"{today.year}-11-01", f"{today.year}-11-30", 0.9)
    hub.add_promo("WELCOME10", 10, (today - timedelta(days=60)).isoformat(), (today + timedelta(days=200)).isoformat(), 2, 100)
    hub.add_promo("WEEKLY15", 15, (today - timedelta(days=60)).isoformat(), (today + timedelta(days=200)).isoformat(), 6, 50)
    hub.add_promo("SPRING20", 20, (today + timedelta(days=100)).isoformat(), (today + timedelta(days=130)).isoformat(), 3, 30)

    for name, phone, ident, email, country in GUESTS:
        hub.register_guest(name, phone, ident, email, country)
    for gid in range(1, len(GUESTS) + 1):
        st.add_points(gid, rng.choice([0, 80, 160, 320, 560, 900, 1600]))

    rooms = [r["id"] for r in st.room_rows()]
    caps = {r["id"]: r["capacity"] for r in st.room_rows()}
    sources = ["web", "web", "web", "desk", "phone", "agency"]
    made: list[dict] = []

    plan_ids = [p["id"] for p in st.plans()]

    def place(room_id: int, guest_id: int, start: date, nights: int, source: str, extras: list | None = None, promo: str = "") -> dict | None:
        adults = min(caps[room_id], rng.choice([1, 2, 2, 2]))
        children = 1 if caps[room_id] - adults >= 1 and rng.random() < 0.3 else 0
        try:
            r = hub.book(room_id, guest_id, start.isoformat(), (start + timedelta(days=nights)).isoformat(), adults, children,
                         promo if nights >= 2 else "", extras or [], rng.choice(["card", "card", "cash", "transfer"]), source,
                         rng.choice(["", "", "Late arrival", "High floor please", "Quiet room", "Anniversary trip"]),
                         None, plan_ids[len(made) % len(plan_ids)])
        except ValidationError:
            return None
        made.append(r)
        return r

    for _ in range(34):
        room = rng.choice(rooms)
        start = today - timedelta(days=rng.randint(4, 70))
        nights = rng.randint(1, 5)
        if start + timedelta(days=nights) > today - timedelta(days=1):
            continue
        extras = [{"id": rng.randint(1, 7), "quantity": 1}] if rng.random() < 0.5 else []
        r = place(room, rng.randint(1, len(GUESTS)), start, nights, rng.choice(sources), extras, "WELCOME10" if rng.random() < 0.2 else "")
        if r is None:
            continue
        hub.service.check_in(r["id"], today=start)
        hub.pay(r["id"], r["balance"], rng.choice(["card", "cash"]))
        hub.service.check_out(r["id"], today=start + timedelta(days=nights))
        hub.service.set_room_status(room, "available")
        hub.store.add_points(r["guest_id"], int(r["grand"]))
        if rng.random() < 0.75:
            res = hub.store.add_review(r["id"], r["room_id"], r["guest_id"], rng.choice([6, 7, 8, 8, 9, 9, 10, 10]), rng.choice(REVIEWS),
                                       (start + timedelta(days=nights + 1)).isoformat() + " 10:00:00")
            _ = res
    for _ in range(4):
        r = place(rng.choice(rooms), rng.randint(1, len(GUESTS)), today + timedelta(days=rng.randint(5, 40)), 2, "web")
        if r:
            hub.cancel(r["id"])
    for i, (room, guest, back, nights) in enumerate([(rooms[0], 1, 1, 3), (rooms[4], 7, 2, 4), (rooms[8], 6, 1, 2), (rooms[10], 9, 0, 3),
                                                     (rooms[18], 10, 2, 5), (rooms[12], 4, 1, 3), (rooms[2], 13, 0, 2), (rooms[19], 14, 1, 4)]):
        start = today - timedelta(days=back)
        r = place(room, guest, start, nights, "web" if i % 2 else "desk", [{"id": 1, "quantity": 1}] if i % 3 == 0 else [])
        if r:
            hub.service.check_in(r["id"], today=start)
            if i % 2 == 0:
                hub.pay(r["id"], r["balance"], "card")
    for room, guest, nights in [(rooms[6], 3, 2), (rooms[14], 11, 3)]:
        start = today - timedelta(days=nights)
        r = place(room, guest, start, nights, "phone")
        if r:
            hub.service.check_in(r["id"], today=start)
            if guest == 3:
                hub.pay(r["id"], r["balance"], "cash")
    for room, guest, off, nights in [(rooms[1], 2, 0, 3), (rooms[5], 5, 0, 2), (rooms[16], 12, 0, 4), (rooms[20], 8, 0, 2), (rooms[3], 15, 1, 3),
                                     (rooms[21], 16, 1, 6), (rooms[11], 4, 1, 2)]:
        place(room, guest, today + timedelta(days=off), nights, rng.choice(sources), [{"id": 2, "quantity": 1}] if off == 0 else [])
    for _ in range(26):
        place(rng.choice(rooms), rng.randint(1, len(GUESTS)), today + timedelta(days=rng.randint(2, 45)), rng.randint(2, 7), rng.choice(sources),
              [{"id": rng.randint(1, 7), "quantity": 1}] if rng.random() < 0.4 else [], "WEEKLY15" if rng.random() < 0.15 else "")

    conn = db.connect()
    cap = today.isoformat()
    conn.execute("UPDATE payments SET paid_at = (CASE WHEN (SELECT check_in FROM reservations r WHERE r.id = reservation_id) < ? "
                 "THEN (SELECT check_in FROM reservations r WHERE r.id = reservation_id) ELSE ? END) || ' 12:00:00'", (cap, cap))
    conn.execute("UPDATE reservations SET created_at = date(check_in, '-' || (3 + id % 20) || ' days') || ' 09:30:00'")
    conn.commit()

    for gid in range(1, 9):
        for rid in rng.sample(rooms, 3):
            st.toggle_favorite(gid, rid)
    cleaning = [rooms[7], rooms[13]]
    for rid in cleaning:
        if not db.has_overlap(rid, today.isoformat(), (today + timedelta(days=1)).isoformat()):
            hub.service.set_room_status(rid, "cleaning")
            st.add_task(rid, "cleaning", "Hanan" if rid == cleaning[0] else "", "Guest left this morning", "doing" if rid == cleaning[0] else "open")
    for rid in reversed(rooms):
        if rid not in cleaning and not db.has_overlap(rid, today.isoformat(), (today + timedelta(days=30)).isoformat()):
            hub.service.set_room_status(rid, "maintenance")
            st.add_task(rid, "repair", "Maintenance", "Air conditioning leaks", "doing")
            break
    st.add_task(rooms[15], "inspection", "", "Weekly quality check")
    st.add_task(rooms[17], "turndown", "Hanan", "VIP turndown service", "done")
    print(f"Seeded {db.path}: {len(rooms)} rooms, {len(GUESTS)} guests, {len(made)} reservations.")
    return db


if __name__ == "__main__":
    seed()
