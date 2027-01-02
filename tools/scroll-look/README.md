# The measuring app for the start and the scrolls

Never merged. Two questions: why are some scrolls of the Watchlist late, and why does the first card come later with 100 bonds?

1. `build_scroll.sh old <folder>` and `build_scroll.sh new <folder>`: the two files, number 5210, not signed by us.
2. The Developer signs both. `ONE_FILES` is a folder with `app/`, `twin/`, `old/` and `new/`, each with `app-signed.apk`.
3. `bonds-100.db`: `apps/backend/tests/phone_data.py <folder>`.
4. `scroll-look.sh <device> <bonds-100.db> <new folder>`: about 1 hour; the result stands in `<new folder>/result.txt`.
5. Was the cable gone until the end: the same words with `back` behind them bring the finished app back.

`invented/try.sh <new folder> <python>` tries all of it without a phone.
