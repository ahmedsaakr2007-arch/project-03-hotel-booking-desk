# StayDesk: build notes

Repo: https://github.com/ahmedsaakr2007-arch/project-03-hotel-booking-desk
Built against: commit 9b94729 on main, read-only clone, nothing pushed
Change list: 00-02-booking-apps-034ae441.md, section 18, items 18.1, 18.2, 18.3 and 18.5
Built: 8 December 2026

## What is in this zip

Only the new and changed files, at their real paths under `02/project-03-hotel-booking-desk/`, plus `CHANGES.md`, `ISSUES.md` and `screenshots/`. It is not a copy of the whole repo: unzip it over a fresh clone of the repo above and the app runs as before. The app creates its demo database (`staydesk.db`) on first run, so that file and every `__pycache__` folder are left out, and there is no key, token or connection string in it.

## How the screenshots were taken

All eight apps in this batch are a pywebview window over a small stdlib HTTP server, so the shots come from that same server rather than from a browser stand-in. Clone the repo, start it headless with `PORT=8765 python3 app.py --no-window`, poll `/api/overview` until it answers, then drive Chrome through Playwright (node, `channel: 'chrome'`, `--hide-scrollbars`, `--force-device-scale-factor=1`, `colorScheme: 'light'`, an init script that writes the app's theme key `app_theme` as light before the first paint and this app's own session key `sd_session` as the front desk), open the screen at a 1280x800 viewport, wait for that screen's own selector and for networkidle, and screenshot. The reservation window is opened by the same call the grid bar makes (`SD.openReservation(id)`) on a seeded booking that carries a rate plan; the clash shot fills the new-reservation form, picks a guest and an occupied room, and clicks Create so the real refusal shows. Every PNG is opened and looked at before it is filed. A 390-wide shot is added only where the app really has a narrow layout; this is a desk screen, so this build has none.

## Changed files

### `web/app-boot.js` and `web/app.js`: the grid is the first screen (item 18.2)

The front desk now opens on the reservation grid. The desk landing route after signing in is `#/grid` instead of `#/dashboard`, the guard that sends a desk user away from a guest page sends them to the grid, and the sidebar lists the grid above the dashboard so the nav and the landing screen agree. The dashboard is untouched and still opens from its own nav item.

### `data/schema.sql`: a rate plan, and the plan a stay was sold on (item 18.3)

A new `rate_plans` table holds a plan's name, what it includes in plain words, and its charge per night. `reservations` gains `plan_id`, and also `plan_name`, `plan_includes` and `plan_total`: the stay keeps the plan it was sold on, so a later change to the plan does not rewrite an old booking.

### `data/extras.py`: plans in the data tier (item 18.3)

`plans()`, `plan(id)` and `add_plan()` read and write the plans, and `update_reservation` accepts the four plan fields.

### `logic/hub.py`: the plan is priced and carried (item 18.3)

`quote()` takes an optional plan, prices it at its per-night charge times the nights, and adds it to the grand total, so the deposit is 20% of a total that includes the plan. `book()` stores the plan on the stay, `reservation()` adds `plan_total` into the grand total and the balance, `rates()` returns the plans for the two forms that offer them, and the desk booking form passes its choice through. `move_room` and everything else is unchanged.

### `logic/models.py`: one place that formats a booking code (item 18.5)

`reservation_code()` returns the `SD-00042` form, used by the reservation view and by the clash message, so the code in an error is the code on the booking.

### `data/database.py`: which booking is in the way (item 18.5)

`overlapping_reservations()` returns the live bookings that already sit on the room and dates, with the guest name, oldest first. The old `has_overlap()` stays for the room-move check, which asks a different question.

### `logic/services.py`: the refusal names the booking (item 18.5)

`book()` raises "Dates overlap reservation SD-00042 (Amira Salem, 8 Dec to 10 Dec)" instead of "Dates overlap another booking". If more than one booking is in the way it adds "and N more". The rule code R1 is unchanged.

### `ui/api.py`: the plan on both booking paths (item 18.3)

`/api/quote`, `/api/book` and `/api/desk/book` accept `plan_id`.

### `data/seed.py`: three plans, and plans on the demo bookings (items 18.1 and 18.3)

Room only, Breakfast included (+9 a night) and Half board (+24 a night) are seeded, and each demo booking is sold on one of them in turn, so the screens have plans to show.

### `web/app.js`: the guest picks a plan (item 18.3)

The room page's booking box has a Rate plan select, with the chosen plan's inclusions under it; the quote and the confirmation carry the plan and its charge, and the booking is sent with it. The checkout page keeps the choice and shows the plan line in the summary. The confirmation ticket shows the plan and what it includes.

### `web/app-staff.js`: the desk picks and sees the plan (item 18.3)

The new-reservation form has a Rate plan select with the same inclusions line, priced live, and sends it with the booking. The reservation window shows the plan in its details, its inclusions under the guest line, and a "Rate plan: ..." line in the bill before the total.

### `web/app-staff2.js`: the plans are visible where rates live (item 18.3)

Rates and promos gains a Rate plans card listing each plan, what it includes and its nightly charge.

### `tests/test_hub.py` and `tests/test_console.py`: the new behaviour under test

- `test_rate_plan_rides_on_the_booking` checks the quote's plan line, the supplement on the total, the plan stored on the stay with its inclusions, a stay without a plan, and the refusal of a plan that does not exist.
- `test_overlapping_booking_is_rejected` now asserts the full message, including the booking code, the guest name and the dates.

### `README.md`: Screens (item 18.1)

A `## Screens` section with four images and captions: the reservation grid, a reservation with its rate plan, the dashboard's expected arrivals, and a booking refused because it clashes. The README had no image before.

## Checks run

- `python3 -m pytest tests -q`: 39 passed, 1 skipped (the desktop-window test needs a display). Two tests are new or changed.
- Live against the running app, freshly seeded: the desk landing lands on the grid; a reservation that overlaps another is refused with "Dates overlap reservation SD-00042 (Amira Salem, 8 Dec to 10 Dec)" (the booking in room 103 for 8 to 10 December); a quote for 2 nights on Breakfast included adds 18.00 to the room total; every seeded booking carries a plan name.
- The grid, the reservation with its plan, the arrivals list and the clash are in `screenshots/`.

## Judgment calls

- The three plans are seeded data, and the Rates page lists them; adding or editing plans from the page is not part of section 18, so it is not built. A plan that should change is changed in the data.
- A plan is a nightly charge on top of the room, so it flows into the grand total and the deposit. It is stored on the stay as a name, its inclusions and its amount, which is how a hotel keeps an old booking on the rate it was sold at.
- A booking with no plan reads "Room only" wherever a plan is shown, including the seeded bookings made before plans existed.
- The clash message names the first booking in the way and counts the rest, rather than listing every one; the desk needs the one that blocks the dates.
