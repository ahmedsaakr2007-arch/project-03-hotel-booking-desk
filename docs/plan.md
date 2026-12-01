# Step 1 - Analyze (StayDesk)

## Users
| User | What they do in the app |
| --- | --- |
| Receptionist | Searches free rooms, books, checks guests in and out, cancels, reads the front desk board |
| Guest | Arrives and departs (their details are registered at booking) |
| Manager | Manages rooms and rates, reads the occupancy report and its CSV |

## Three use cases
1. **Book room** - choose a room, a guest and a date range; the system checks the overlap, prices the stay and confirms.
2. **Check out guest** - close a checked-in stay and mark the room for cleaning.
3. **View occupancy report** - rooms sold, occupancy percentage and revenue per day for a month, exportable as CSV.

## Sample data
10 rooms in 3 types (4 Single, 5 Double, 2 Suite at 70/90-95/160-170 per night),
one room under maintenance and one being cleaned; 5 guests; 4 reservations
(one guest in house now, two arriving tomorrow, one 6-night stay later this
month that shows the long-stay discount).

## Business rules
| ID | Rule | Enforced in | Message |
| --- | --- | --- | --- |
| R1 | No overlapping dates for the same room | Data (NOT EXISTS) + Logic | Dates overlap another booking |
| R2 | Total = nights x price, 10% off after 5 nights | Logic (PricingPolicy) | long stay discount line |
| R3 | Check-out must be after check-in | Data CHECK + Logic | Check-out must be after check-in |
| R4 | Stay must be 1-30 nights | Logic | Stay must be 1-30 nights |
| R5 | Check-in only on or after the check-in date | Logic | Too early to check in |
| R6 | Cancel 48+ hours before is free, otherwise 1 night | Logic | Late cancellation: 1 night fee |
| R7 | Weekend nights cost 20% more (Fri, Sat) | Logic (PricingPolicy) | weekend line in the breakdown |
| R8 | A room under maintenance cannot be booked | Data (status) + Logic | Room not available |
