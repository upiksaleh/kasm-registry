# NetBird

Connects the session to your [NetBird](https://docs.netbird.io/) network, without sudo and without extra container permissions.

## Use it

1. Choose **Networks and tunnels** in the launch form, then **Yes** for **Install NetBird** and wait for the notification.
2. Run `netbird up` in a terminal, with `--management-url https://netbird.example.com` for your own server. It shows a link with a code.
3. Open the link in any browser and approve the session.
4. Send a program's traffic through the SOCKS5 proxy at `127.0.0.2:1080`. Use IP addresses, because NetBird names do not work here.

   ```sh
   netbird status --detail
   curl --proxy socks5h://127.0.0.2:1080 http://100.92.10.20:8080
   ```

## Good to know

- **Only programs that use the proxy** reach the private network. `ping` does not work.
- **Others cannot reach the session.** NetBird machines cannot open connections to it. For that, use [Tailscale](../tailscale/README.md).
- **With a persistent profile**, the next session with NetBird connects on its own. Use such a profile in one session at a time.
  Without one, run `netbird logout` before you end the session, or remove the machine in the dashboard.
- **Keep a key in a file** if you use one instead of the link: `netbird up --setup-key-file key.txt`.

The logs are in `/run/netbird`.

## For administrators

**Off** on the **New** page only removes the offer. Users can still download the program themselves, so enforce a ban in the firewall of the
network. The server downloads it from `github.com`.
