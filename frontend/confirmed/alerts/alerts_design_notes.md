# Alerts — Notes (LOCKED 2026-11-25)
Flow: empty first -> list (danger/mismatch/reminder) -> detail (Open bond/Dismiss). Rulings: simplify to short clean cards; rename Rating Watch -> Rating Mismatch; positive rating changes also alert (green); negative keeps full advisory flow. Backend: alerts.py severity + notifications clear-watermark routes.

## RELOCK round (2026-11-30, developer "all good lock")

- **Nordic Mist 3-frame redesign** replaced the dark simplified board (chain 10269196362610404570 → 0904930cfe7a426d8eb4571853e9d643; import md5 f63b56f9b93ee303b8f63da50e15b6b6; dark v1 archived canvas_archive/10269196362610404570.html).
- **Research basis:** severity levels (high/medium/low attention) · Material notification anatomy (timestamp as secondary info) · M3 day-word copy rule · inbox-with-badge · never auto-dismiss critical.
- **Developer rulings:** danger card red outline (v2) → **rating downgrade = danger-level too** (v3: Rating Mismatch card identical 2px #9C3B44 red outline/bar/red prefix; detail pill red #FCE8E6/#9C3B44); payouts plain hairline (positive=good); upgrade alerts green; one-line cards + severity order + chips kept; day-word timestamps added.
- Verification before lock: both severity cards `border: 2px solid #9C3B44` in source, payout zero red tokens, Nordic/chips/timestamps intact.
