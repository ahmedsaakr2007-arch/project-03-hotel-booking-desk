# StayDesk: findings for the partner

Each line carries a status: fixed in this build, disputed with the reason, or out of scope with the reason.

## Fixed in this build

1. **The desk opened on the Dashboard, not on the room-by-date grid** (change list 18.2). Fixed: signing in as the desk now lands on the reservation grid, the nav lists the grid first, and the dashboard still opens from its own item.

2. **A stay could not carry a rate plan** (change list 18.3). Fixed: a plan is a named set of inclusions with a nightly charge (Room only, Breakfast included, Half board are seeded). The guest picks one on the room page, the desk picks one on the new-reservation form, and the reservation shows the plan's name, what it includes and its charge, with the charge in the total and the deposit. The stay keeps the plan it was sold on.

3. **The overlap refusal did not say which booking was in the way** (change list 18.5). Fixed: it now reads "Dates overlap reservation SD-00042 (Amira Salem, 8 Dec to 10 Dec)", and adds "and N more" if several bookings block the dates.

4. **The README had no screenshots** (change list 18.1). Fixed: four images with captions, the reservation grid, a reservation with its rate plan, the dashboard's expected arrivals, and a booking refused because it clashes.

## Out of scope, with the reason

5. **The repo ships `__pycache__` folders with committed `.pyc` files.** Out of scope: repository hygiene, unrelated to this change list. The zip leaves them out.

6. **No editor for rate plans.** Out of scope for this change list, and deliberately so: section 18 asks for a plan on the reservation, not for managing plans. The three plans are seeded data and the Rates page lists them; changing a plan means changing the data.

## Disputed

None.

## Checked and confirmed in this repo, nothing to change

7. **18.4 check-in and check-out, with today's arrivals and departures.** Confirmed: `logic/services.py:161` and `:176` implement check-in and check-out with their rules, the dashboard shows expected arrivals and departures (`web/app-staff.js:38,47-48`, visible in `screenshots/arrivals.png`), and the reservation window carries Check in and Check out actions (`web/app-staff.js:31-32`).

8. **18.6 a folio view per stay.** Confirmed: the reservation window shows the room charge, extras, every payment and the balance, and takes a payment and an extra on a live stay (`web/app-staff.js:26-30`), which is what the folio is for. Visible in `screenshots/reservation.png`.
