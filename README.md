# StayDesk - Hotel Booking Desk

## Hosted demo
Live at https://staydesk-seven-lilac.vercel.app/ - no install.
The hosted demo seeds its database per instance, so it shows the screens with made-up
data and keeps your own choices in your browser.
No card is charged; the booking is a demo reservation.
Running it locally gives the desktop window and a real SQLite file in the project folder.
Every name, room and price in the demo is invented.

Python app for hotels: room search with live prices, booking with loyalty points, and a front-desk view for arrivals, room grid and housekeeping.

## Run

    python app.py

Demo data is created on first run. All names and records in the demo data are made up.

## Screens

![Reservation grid](screenshots/reservation-grid.png)

The front desk opens on the reservation grid: every room down the side, every night across the top, each booking a bar. Click a bar to open the booking, click an empty day to book that room.

![A reservation](screenshots/reservation.png)

A reservation with its rate plan: the plan's name, what it includes and its charge on the bill, then extras, payments and the balance.

![Expected arrivals](screenshots/arrivals.png)

The dashboard: today's arrivals and departures, with the balance each guest still owes.

![A booking that clashes](screenshots/clash.png)

A booking that would overlap another is refused, and the message names the reservation it clashes with. The rate plan is chosen on the same form.

---

## Desktop window

`python app.py` opens the app in a window of its own, never in a browser tab:

1. **pywebview** - a real desktop window (WebView2 on Windows). Install it once with
   `pip install pywebview`. The app still runs without it.
2. **Microsoft Edge or Google Chrome in app mode** - a window with no tabs and no
   address bar, used when pywebview is not installed.
3. **Your default browser** - the last resort, so the app always opens.

The server picks a free port every time, so all the projects can run at the same
time. Closing the window stops the server.

| Switch | What it does |
|---|---|
| `python app.py` | open the app window (the normal way) |
| `python app.py --browser` | use the default browser instead of a window |
| `python app.py --no-window` | serve only, open nothing (tests, servers) |
| `python app.py --check` | build everything and exit |

Building the .exe with auto-py-to-exe: **One File**, **Window Based**, Script
Location `app.py`, Additional Files `web` -> `web` and `data` -> `data`, an icon of your own
(this repository does not ship one), and in Advanced -> Hidden Imports add `webview`,
`webview.platforms.winforms`, `webview.platforms.edgechromium`, `clr` and
`clr_loader`. PyInstaller's bundled hooks then copy the WebView2 and .NET files
by themselves.

## Repository history

A later commit in this repository, "Build from the change list", was made with a file set that left out the launcher (`app.py`), `requirements.txt`, the page in `web/`, the server and desktop modules in `ui/`, and the `__init__.py` files that let `logic/`, `ui/` and `data/` be imported, so the tree at that point could not run. Those files were restored from the earlier commit "Add README title, remove code comments"; nothing was rewritten. With them back, `python app.py --check` builds 37 actions and the test suite passes (40 tests).

`docs/` and `tools/` also exist in that earlier commit and were not restored, because the app does not need them.
