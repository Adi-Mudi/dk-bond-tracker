# The measuring tool for the start and the scrolls

Three questions, asked on the phone with invented bonds: does the faster start help (#600), why are some scrolls of the Watchlist late (#748), and does the first card come later with 100 bonds than with 12 (#749)? Nothing in the app changes, and nothing here is ever released.

| File | What it does |
|---|---|
| `prepare_scroll.py`, `old-start.patch` | Turn a checkout of our base into file A (faster start) or file B (the same without it) |
| `build_scroll.sh`, `build_reader.sh`, `reader-manifest.xml`, `invented_bonds.py` | Build A, B, the reader file and the invented bonds, on GitHub only |
| `check_file.py`, `content_sum.py`, `same_tree.py` | Refuse a wrong file; compare a signed file with the built one, and the final commit with the one that built |
| `prove_untouched.sh`, `on_github.sh` | Prove on the emulators that no file opens the saved bonds of the TEST app |
| `scroll-look.sh`, `on-phone-scroll.sh`, `judge-scroll.py` | The four visits on the phone, and the rules that stood before any number |

## Order

1. GitHub builds and proves the three files. The Developer signs them.
2. One folder holds `A.apk`, `B.apk`, `reader.apk`, `app-5212.apk`, `bonds-12.db` and `bonds-100.db`.
3. `scroll-look.sh <device> <that folder> <folder of the run>`. Visits that are missing are done by the same words later.
4. Was the cable gone until the end: the same words with `back` behind them bring the TEST app 5212 back.
