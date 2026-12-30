# How to Fetch the facts of one ISIN

| | |
|---|---|
| Type | how-to |
| App version | 3.2.11 |
| Steps tested on | 3.2.11 |
| Owner | the Developer |
| Last checked | 2026-12-30 |

Fetch asks public bond websites about one bond. The app joins the answers and shows them in the form. You need internet.

## Steps

1. Open the app and unlock it with your phone's lock. The Dashboard shows.
2. Tap **Watchlist**, then **ADD FORM**. The form "Add Bond to Watchlist" shows.
3. Type the ISIN under **Quick ISIN Lookup**, for example INE002Z08143. The app writes capitals for you and counts the characters: "12 of 12".
4. After the 7th character the company name shows, with its bonds. If your bond is in the list, tap it. You need not type the rest.
5. Tap **Fetch**. The form reads "Checking", then "Found". The facts fill the form.
6. Read the signs under "Found" before you buy.

To start again, tap the cross in the ISIN field. It clears the ISIN and the facts.

## What the signs mean

| Sign | Meaning |
|---|---|
| Already ended | The last day of the bond is over. You cannot buy it any more. |
| Rating lowered | An agency gave the bond a lower rating, or it is below its first one. The red box under Rating says when. |
| Unrated | No agency has rated this bond. Treat it as high risk. |
| Not known | No website told the rating. Tap Fetch again before you decide. |
| A rating of BB+ or lower | The agency sees a high risk that you lose money. |
| Unsecured | No assets protect your money. |
| Low asset cover | The pledged assets are worth less than 75% of the money they have to cover. |
| At maturity | All interest comes when the bond ends. You get no early warning. |
| Can end early | The company may pay you back before the end. Then your interest stops. |
| Paid last | If the company fails, other lenders get their money first. |

## Read the rating and the security

- **Ratings:** one box names the three agencies with the newest ratings, with month and year. Orange means that they differ, grey means that they agree.
- **An orange line "watches this rating":** the agency may lower the rating soon.
- **A green box:** the agency raised the rating.
- **Extra support (CE):** a guarantee or similar support makes this rating higher.
- **Rating history:** tap **More** to see the latest day and every known change of each agency.
- **Security:** the tag says how much the assets cover. Tap **More** to read what they are.

## Can you sell it early?

The box **Liquidity** counts on how many of the last 30 trading days the bond was traded on NSE.

| You read | Meaning |
|---|---|
| Liquid | 15 days or more. You can usually sell it early. |
| Active | 5 to 14 days. |
| Thin | 1 to 4 days. It is hard to sell early. |
| No trades | Nobody traded it. Your money may be bound until the end. |

Tap **More** for the volume, the last price and how your planned quantity fits. The first time, the app reads 30 days one by one, slowly, and this takes about 7 minutes. You can go on and save the bond meanwhile. "12 of 30 days read" means that the reading stopped: tap Fetch or Sync to go on. The app never reads by itself. If NSE refuses, the app stops and keeps the last known values.

When websites disagree, the app shows the warning. A bond without a sign can still lose money.

## When you do not see "Found"

| You read | What to do |
|---|---|
| The ISIN is not complete. Enter all 12 characters. | Type the missing characters. |
| The last number does not fit. Check the ISIN, or tap Fetch. | Compare each character. I and 1, and O and 0, look alike. Tap a suggested ISIN if it is right. Tap Fetch if yours is right. |
| Not Found | No bond website knows this ISIN. Check each letter and number. |
| Offline | Turn on Wi-Fi or mobile data. Tap Try again. |
| Bond websites down. | The Fetch button counts 60 seconds down. Then tap Fetch again. |
| App error | Tap Fetch again. |
| A bond website asked us to wait. | The Fetch button counts the seconds down. Then tap Fetch again. |

## Good to know

- Fetch does not save the bond. See [How to save a bond to the Watchlist](save-a-bond-to-the-watchlist.md).
- "Default History" is not checked yet. It is COMING SOON.
- The same signs hold for every bond, also for a government bond.
- After "Found", a Fetch of another ISIN empties Expected Yield, Target Invested and Planned Quantity. The broker stays.
- A date with "estimated" is worked out by the app. Check it with your broker.

Feedback in the app is COMING SOON.
