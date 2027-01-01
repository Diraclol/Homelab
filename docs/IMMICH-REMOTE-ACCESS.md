# Immich remote access

Use the HTTPS root from `tailscale funnel status` on fx504 as the mobile server URL.
Leave off `/api`. The private fallback is `https://photos.fx504.duckdns.org` on the LAN or tailnet.

## Check the route

On fx504, confirm that the only public handler is `/` on HTTPS 443 pointing to
`http://127.0.0.1:2283`. Never target the shared Caddy listener. Funnel connections
arrive locally and could bypass Caddy's LAN restrictions.

```sh
tailscale funnel status
curl -fsS http://127.0.0.1:2283/api/server/ping
```

From a client with Tailscale off, use the server URL without a trailing slash.

```sh
url='https://<hostname-from-funnel-status>'
curl -fsS "$url/.well-known/immich"   # API endpoint /api
curl -fsS "$url/api/server/ping"     # pong
curl -s -o /dev/null -w '%{http_code}\n' "$url/api/users/me"  # 401
```

If local ping works but public requests fail, check Funnel status, DNS and certificate issuance
before restarting Immich. Anyone can reach the login page and API. Keep Immich updated and use
unique passwords. See the [access decision](DECISIONS.md#network).

## Disable or restore

To stop public access, run on fx504 and confirm the route disappears.

```sh
sudo tailscale funnel --https=443 off
tailscale funnel status
```

To restore the approved Immich route, first check `tailscale serve status` for other handlers
on 443. Stop if the port is shared. Funnel makes the entire port public.

```sh
sudo tailscale funnel --bg --https=443 http://127.0.0.1:2283
```

Repeat the checks above. The background configuration persists across reboots.

## Verification record

On 2027-01-01 the owner confirmed phone access. HTTPS, discovery, ping, WebSocket upgrade
and rejection of anonymous account requests passed from a client with Tailscale off.

Still to verify with synthetic files and the owner's account:

- Back up a photo and large videos (over 100 MB, 500 MB and 1 GB) on Wi-Fi and cellular.
  Check background operation and recovery after an interrupted upload.
- Check browser login, original downloads, playback and password-protected, expiring album links.
- Check URL switching, private fallback and access after reboot.

Keep personal media, database contents, credentials and private metadata out of agent tests.
