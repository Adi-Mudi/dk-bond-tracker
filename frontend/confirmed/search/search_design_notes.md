# Search — Notes (LOCKED 2026-11-25)
Empty-first; grouped results with mono ISIN + rating chips; tap row pushes to the target page (portfolio row -> bond detail per connection map). No-result state offers watchlist add.

## RELOCK round (2026-11-30, developer "search design was locked, import all")

- **Nordic Mist 3-frame redesign** replaced the dark board (chain 5427243593508114402 → 1609c0459ffc496c9f089885d08206cb; import md5 2cadba7e0a525bf3378bf39bedd5a1b2; dark v1 archived canvas_archive/5427243593508114402.html).
- **Research basis:** Apple HIG search fields (scope bar, clear X, Cancel exits) · WWDC recent-searches-inline · Algolia/Baymard empty-query = suggestion surface + never dead-end zero-result (show query + nearest match + one action) · Setproduct recents-first · screensdesign scope-change keeps query.
- **Developer rulings:** kept locked 11-25 behaviors (empty-first, grouped multi-entity results, masked amounts, ISIN quick + register, Discovery Capabilities, local-index footer) · clear X + Cancel added to field (only addition, research-backed).
- **Layout bug fix (user-reported):** scope pills row was clipped/overlapping under the search field → fixed as separate stacked blocks (field → pills → status line) with gaps; verified at full resolution (pills fully visible), not just downscaled screenshot.
