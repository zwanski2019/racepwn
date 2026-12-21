# race-lab

A deliberately racy, single-use coupon endpoint for trying racepwn on your own machine. It is the lab behind the demo in the main README. Never expose it on a network.

`POST /redeem` checks whether the coupon was used, waits (a simulated session lookup with random 0-3 ms jitter, then a 0.5 ms database round trip) and only then marks it used, with no lock. `GET /reset` makes the coupon unused again.

```bash
cd examples/race-lab
pip install hypercorn          # HTTP/2 + TLS ASGI server
openssl req -x509 -newkey rsa:2048 -nodes -keyout key.pem -out cert.pem -days 7 \
  -subj "/CN=localhost" -addext "subjectAltName=DNS:localhost"
hypercorn --certfile cert.pem --keyfile key.pem -b 127.0.0.1:8443 app:app
```

In a second terminal:

```bash
cd examples/race-lab
curl --cacert cert.pem https://localhost:8443/reset
SSL_CERT_FILE=cert.pem racepwn --url https://localhost:8443/redeem \
  --data "code=PROMO50" --requests 20 --output race.json
```

`SSL_CERT_FILE` makes Python trust the self-signed certificate; racepwn itself always verifies TLS. A safe endpoint returns exactly one `200`. More than one `200` means the single-use coupon was redeemed several times. Tune the window with `RACE_WINDOW` and `AUTH_JITTER` (seconds) when you start hypercorn. Results vary from run to run.
