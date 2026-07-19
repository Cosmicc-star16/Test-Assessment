# Notes

## 1. Explanation of one fix

**Task 1 — Double-booking bug**

The core issue was that `dates_overlap`, `find_conflicting_booking`, and 
`rental_days` were all unimplemented (they just raised `NotImplementedError`), 
so any booking attempt crashed the server with a 500 error.

I implemented `dates_overlap` using a strict comparison (`start_a < end_b and 
start_b < end_a`) instead of `<=`. This was important because of the 
same-day-turnover rule: if one booking ends on the same day another starts, 
that shouldn't count as a conflict. Using `<` instead of `<=` means that when 
`end_a == start_b`, the comparison evaluates to `False`, so it's correctly 
treated as non-overlapping.

`find_conflicting_booking` then loops through existing bookings, skips 
cancelled ones and bookings for other equipment, and uses `dates_overlap` to 
check each remaining candidate.

## 2. Example of the bug

There's an existing booking for the Canon DSLR Camera from **2026-01-10 to 
2026-01-15**.

Before the fix: a new booking for the same camera from **2026-01-12 to 
2026-01-14** was wrongly allowed (since `find_conflicting_booking` just raised 
`NotImplementedError`, and more importantly, before any real overlap check 
existed, nothing would have caught the overlap).

After the fix: that same booking (2026-01-12 to 2026-01-14) is correctly 
blocked with a 409 error, since it falls entirely inside the existing 
2026-01-10 to 2026-01-15 booking.

## 3. AI use

I used Claude (Anthropic) to help me understand the unfamiliar codebase, walk 
through the business rules in the comment block at the top of `app.py`, and 
implement the four missing functions (`rental_days`, `dates_overlap`, 
`find_conflicting_booking`, `calculate_total`), plus the maintenance-equipment 
filter and the missing frontend event listener for the end-date field.

To verify the output was correct, I didn't just trust the explanations — I 
ran the app after each change and manually tested it in the browser:
- Tried booking overlapping dates against the existing Jan 10–15 booking and 
  confirmed it was blocked with the correct error message.
- Tried a same-day turnover booking (starting exactly on Jan 15) to confirm 
  it was allowed.
- Checked the totals against manual math (e.g. 1500/day × 6 days = 9000, 
  no discount since under 7 days).
- Checked the equipment dropdown before and after the maintenance fix to 
  confirm the HD Projector disappeared.
- Watched the browser console and terminal output for errors after each change.