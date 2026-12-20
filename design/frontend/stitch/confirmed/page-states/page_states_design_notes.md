# Empty, loading and error pages — design notes (FE-S-01)

Confirmed by the Developer on 2026-12-20. Board: `page_states_all_sections.html`. Pattern: the empty Watchlist (`watchlist/watchlist_all_sections.html`) and `app_essentials.html` §14 and §15.

- Empty pages (WL pattern, GL-05, GL-32): one title, one sentence, one button. A bond always starts on the Watchlist and moves to the Portfolio after it is bought, so "Add first bond" opens the Watchlist form.
- Loading (WL-H1, GL-12): grey shapes of the page's own cards; no spinner and no "Loading" text.
- Error strip (WL-H2, GL-31): one shared strip for every list and form. It says what failed and keeps the saved rows or the typed values. "Try again" repeats the action. "Dismiss" hides the strip; the red sync mark in the top bar stays.
- The Portfolio filter is "Maturing / Matured" (FE-S-20). The older Portfolio board still shows "Maturing / Redeemed" and is not edited; the builder uses the new label.
- When months are missed, the goal shows the missed months instead of "On track".
- Names, ISINs and amounts are sample data. Larger touch areas for the small top-bar buttons: FE-B-01.
