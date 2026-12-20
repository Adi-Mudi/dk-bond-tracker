# Complete payout schedule — design notes (FE-S-09, rule DB-C5)

Confirmed by the Developer on 2026-12-20. Board: `payout_schedule_all_sections.html`. Opened by "View Complete Schedule" on the Cashflow page.

- Upcoming payouts only, grouped by month; past payouts are not listed.
- The payout row is the row of `dashboard/dashboard_cashflow_tab.html`; the top and bottom bars are those of `app_frame/static_layout.html`, with the new app name.
- In the month header the inflow stands above the TDS, so that neither breaks onto a second line.
- The back arrow stands beside the page title. The round + button is not shown on this page.
- Hidden amounts: every amount is "₹ ••••"; no real number is in the page (SE-R6).
- Empty: "No payouts yet" and "Back to Cashflow".
- Bonds and amounts are sample data. Larger touch areas for the small top-bar buttons: FE-B-01.
