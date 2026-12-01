# 2-minute demo script (StayDesk)

**0:00 - What it is.** "StayDesk reserves hotel rooms by date range and prices
them automatically: web UI, a logic tier with the rules and the pricing
policy, SQLite."

**0:15 - Find a room.** *Find a room*: check-in tomorrow, check-out three days
later, type Double, press *Search rooms*. The table lists the free Double rooms
with the per-night rate and the total for the stay, weekend surcharge included.

**0:40 - Price breakdown.** *Book a room*: pick room 204, a 6-night range, press
*Show price*. The breakdown reads nights x price, the weekend +20% line, the
long-stay 10% discount and the total. Press *Confirm booking*: green toast with
the total and the reservation id.

**1:00 - Rules.** Book room 204 again over overlapping dates: red toast "Dates
overlap another booking". Put check-out before check-in: "Check-out must be
after check-in". Try 31 nights: "Stay must be 1-30 nights". Try the room under
maintenance (103): "Room not available". Add a guest with a 3-digit phone:
"Phone must be 8 to 15 digits".

**1:25 - Front desk.** *Reservations* lists the stays; press *Check in* on a
reservation that starts tomorrow: "Too early to check in". Check out a guest who
is in house: the room flips to cleaning. *Front desk board* shows occupied vs
free, arrivals, departures and the room status counts.

**1:45 - Cancel.** Cancel a stay that starts in two days: green "Cancelled free
of charge". Cancel one that starts tomorrow: warning "Late cancellation: 1 night
fee".

**1:55 - Report.** *Reports and admin*: build the month's occupancy report, then
*Export CSV* and open it.

**2:00 - Tests.** `python tests/test_console.py` - twelve cases, all green.
