# racepwn

HTTP/2 single-packet attack harness for race condition exploitation, implementing Kettle’s last-byte synchronization.

## How It Works

True single-packet timing requires frame-level HTTP/2 control — high-level clients (httpx, requests) send `END_STREAM` immediately per request, producing multiple TCP packets across random time windows that lose to network jitter.

racepwn uses the raw `h2` library over a manual TLS socket:

1. Open **one** HTTP/2 connection (ALPN-negotiated)
1. Open N streams — send HEADERS + body **minus the final byte**, `END_STREAM` withheld
1. Brief pause so the server buffers all partial requests
1. Concatenate every stream’s final byte + `END_STREAM` into **one buffer**, flush with a single `sendall()`
1. The final bytes for all N streams are queued into one client-side write; actual packetization and server-side processing timing depend on TLS, TCP, the network, and the server implementation

`TCP_NODELAY = 1` disables Nagle’s algorithm so the final blast leaves as one tight packet.

## Install

```bash
pip install h2
```

## Usage

```bash
# Promo code redemption race
python3 racepwn.py --url https://target.com/redeem \
  --data "code=PROMO50" \
  --headers "Cookie: session=abc123" \
  --requests 30

# Custom method + stream count
python3 racepwn.py --url https://target.com/api/withdraw \
  --method POST \
  --data "amount=100" \
  --requests 50 \
  --output withdraw_race.json
```

## Output

- **Response distribution table** — groups responses by `(status, body_length)` signature
- **OUTLIER CANDIDATE** flag on a minority response group (e.g. 29× “already used” + 1× “success”); investigate and validate before calling it a race condition
- **Arrival window metrics** — min/max/avg/spread timing across streams
- **Outlier body dump** — full differing response printed when a race hit is detected
- Per-request timing in JSON

## Reading Results

|Outcome                |Interpretation                                           |
|-----------------------|---------------------------------------------------------|
|All responses identical|No race window, or window too narrow — try more streams  |
|One minority response  |**Candidate signal** — investigate and validate with repeatable tests and server-side evidence|
|Multiple variants      |Inconsistent backend state — investigate each            |

## Requirements

- Target **must support HTTP/2** (verified via ALPN; tool aborts if not)
- HTTPS only (single-packet sync needs TLS+ALPN)
- For HTTP/1.1-only targets, the last-byte-sync variant requires N separate connections — out of scope for this h2-focused build

## Notes

- 30 streams is a good default; flow-control windows are respected for non-trivial bodies
- Timing spread reports the range between client-side response-header receipt times; it does not prove that requests shared one TCP packet
- Limit-overrun, double-spend, coupon reuse, and TOCTOU bugs are the classic targets

## Author

[zwanski](https://zwanski.bio) — Zwanski Tech / Tinosoft Informatique

## Responsible use and test safety

Use racepwn only against systems you own or are explicitly authorized to assess. Prefer a local test application with a deliberately vulnerable, resettable endpoint. Do not test payment, account, inventory, coupon, or other state-changing production workflows without written authorization and an agreed test plan. Keep concurrency and request volume within the approved limits.

A response outlier is a candidate signal, not proof of a race condition. Confirm results with repeatable tests, server-side evidence, and a control run. Timing varies with network, TLS, server scheduling, and HTTP/2 implementation; the tool cannot guarantee packet timing or a vulnerability verdict.

## Project discovery

**Suggested GitHub topics:** http2, race-conditions, concurrency-testing, application-security, security-research, python

For bug reports and feature requests, open a GitHub issue with a minimal reproduction and sanitized evidence. Contributions should include tests or a clear validation procedure. Please read the license before reusing or redistributing this project.
