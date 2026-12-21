# racepwn

**HTTP/2 single-packet race condition harness for web security testers.** racepwn opens one HTTP/2 connection, pre-stages N requests with their last byte withheld, then releases every last byte in one write (James Kettle's last-byte synchronization), so all N requests complete at the server at nearly the same moment. Use it to test limit-overrun, double-spend, coupon reuse and other TOCTOU bugs on targets you are authorised to test.

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](pyproject.toml)
[![CI](https://github.com/zwanski2019/racepwn/actions/workflows/ci.yml/badge.svg)](https://github.com/zwanski2019/racepwn/actions/workflows/ci.yml)
[![Last commit](https://img.shields.io/github/last-commit/zwanski2019/racepwn)](https://github.com/zwanski2019/racepwn/commits/main)
[![GitHub stars](https://img.shields.io/github/stars/zwanski2019/racepwn?style=social)](https://github.com/zwanski2019/racepwn/stargazers)

[Features](#features) • [Install](#install) • [Usage](#usage) • [How it works](#how-it-works) • [Contributing](#contributing)

![racepwn redeeming a single-use coupon 7 times out of 20 on a local lab endpoint](assets/demo.svg)

<sub>Real run against the deliberately racy endpoint in [`examples/race-lab`](examples/race-lab) on localhost. The coupon is single-use, yet 7 of 20 requests got `200 coupon applied`. Results vary from run to run.</sub>

## Features

- **True single-packet timing.** Frame-level HTTP/2 control with the raw [`h2`](https://github.com/python-hyper/h2) library over a manual TLS socket. High-level clients (httpx, requests) send `END_STREAM` per request and lose the race to network jitter.
- **One connection, N streams.** Headers and body minus the final byte go out first; all final bytes plus `END_STREAM` leave in a single `sendall()` with `TCP_NODELAY` set.
- **Flow-control aware.** Respects the stream's flow-control window for non-trivial bodies and acknowledges received data so the server keeps sending.
- **Response distribution table.** Groups responses by `(status, body length)`, flags every minority group as an outlier and prints the outlier body (first 400 characters).
- **Arrival-window metrics.** Min, max, average and spread of client-side response-header receipt times.
- **JSON report.** Per-stream id, status, body length, time in ms and body, for your notes or report.
- **One file, one dependency.** `racepwn.py` plus `h2`.

## Install

Python 3.9+. One-liner with [pipx](https://pipx.pypa.io) or [uv](https://docs.astral.sh/uv/):

```bash
pipx install git+https://github.com/zwanski2019/racepwn
# or
uv tool install git+https://github.com/zwanski2019/racepwn
```

Try it without installing:

```bash
uvx --from git+https://github.com/zwanski2019/racepwn racepwn --help
```

From source:

```bash
git clone https://github.com/zwanski2019/racepwn
cd racepwn
pip install h2
python3 racepwn.py --help
```

## Usage

```bash
# Promo code redemption race, 30 streams (default)
racepwn --url https://target.example/redeem \
  --data "code=PROMO50" \
  --headers "Cookie: session=abc123"

# More streams, custom output file
racepwn --url https://target.example/api/withdraw \
  --data "amount=100" --requests 50 --output withdraw_race.json

# Several headers: one per line ($'...' turns \n into a newline in bash/zsh)
racepwn --url https://target.example/api/vote \
  --data '{"id":7}' \
  --headers $'Cookie: session=abc123\nContent-Type: application/json\nX-CSRF-Token: t0k3n'

# Another method
racepwn --url https://target.example/api/cart/apply --method PUT --data "coupon=WELCOME"

# Try it safely on your own machine first (server setup in examples/race-lab)
SSL_CERT_FILE=cert.pem racepwn --url https://localhost:8443/redeem --data "code=PROMO50" --requests 20
```

| Flag | Default | Description |
|---|---|---|
| `--url URL` | required | Target URL. Must be `https://` and the server must negotiate HTTP/2 (ALPN `h2`). |
| `--method METHOD` | `POST` | HTTP method for every stream. |
| `--data DATA` | empty | Request body. An empty body is sent as a single space, because one byte must be withheld. |
| `--headers HEADERS` | none | Extra headers, newline-separated (`"Cookie: id=1"`). Split on the first colon, so commas in cookie values are kept. |
| `--requests N` | `30` | Number of parallel streams on the one connection. |
| `--output FILE` | `racepwn_results.json` | JSON report path. |

racepwn sends `content-length` and `user-agent: racepwn/2.0` on every stream. TLS certificates are verified; for a local lab with a self-signed certificate, point `SSL_CERT_FILE` at it.

### Reading results

| Outcome | Interpretation |
|---|---|
| All responses identical | No race window, or the window is too narrow. Try more streams. |
| One minority response | **Candidate signal.** Investigate and validate with repeatable tests and server-side evidence. |
| Multiple variants | Inconsistent backend state. Investigate each. |

racepwn labels every minority group `OUTLIER ← RACE HIT`. Whether that is a bug depends on the endpoint's rule: on a correctly working single-use action, one success and N-1 "already used" is the expected result, and two or more successes is the race. If every stream succeeds, the table shows one `MAJORITY` group; check the bodies and the server state before you conclude there was no race.

## How it works

1. Open **one** TLS connection and negotiate HTTP/2 via ALPN (abort if the server picks anything else). Set `TCP_NODELAY = 1` to disable Nagle.
2. Open N streams. For each, send HEADERS and the body **minus its final byte**, with `END_STREAM` withheld.
3. Sleep 50 ms so the server buffers all partial requests.
4. Concatenate every stream's final byte and `END_STREAM` into **one buffer** and flush it with a single `sendall()`.
5. Read responses for up to 8 s, group them by `(status, body length)` and write the JSON report.

The final bytes for all N streams are queued into one client-side write. Actual packetization and server-side processing timing still depend on TLS, TCP, the network and the server implementation. The timing spread is measured at the client: it does not prove that requests shared one TCP packet.

**Limits.** HTTPS with HTTP/2 only. For HTTP/1.1-only targets the last-byte-sync variant needs N separate connections, which is out of scope for this h2-focused build. 30 streams is a good default.

## Legal

Use racepwn only against systems you own or are explicitly authorised to test, within the agreed request volume. Do not race payment, account, inventory or coupon workflows in production without written authorisation and a test plan; prefer a resettable test endpoint like [`examples/race-lab`](examples/race-lab).

An outlier is a candidate signal, not proof. Confirm with repeatable tests, server-side evidence and a control run.

## Contributing

Bug reports, ideas and pull requests are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md). Report security issues in racepwn itself privately, as described in [SECURITY.md](SECURITY.md). Changes are listed in [CHANGELOG.md](CHANGELOG.md).

## License

[MIT](LICENSE) © Mohamed Zwanski ([zwanski.bio](https://zwanski.bio)), Zwanski Tech / Tinosoft Informatique

## More tools by [@zwanski2019](https://github.com/zwanski2019)

- [huntleash](https://github.com/zwanski2019/huntleash): scope firewall for AI hacking agents
- [forkgap](https://github.com/zwanski2019/forkgap): find the forks, branches and vendored copies a security fix never reached
- [patchsiblings](https://github.com/zwanski2019/patchsiblings): variant analysis from a repository's own security-fix history
- [racepwn](https://github.com/zwanski2019/racepwn): HTTP/2 single-packet race condition harness
- [ssrfmap](https://github.com/zwanski2019/ssrfmap): blind SSRF detection with Interactsh OAST correlation
- [subtak](https://github.com/zwanski2019/subtak): subdomain takeover verification scanner
- [routez](https://github.com/zwanski2019/routez): concurrent API route and method fuzzer
