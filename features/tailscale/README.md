# Tailscale

Connects the session to your [Tailscale](https://tailscale.com/kb) network, without sudo and without extra container permissions.

## Use it

1. Choose **Networks and tunnels** in the launch form, then **Yes** for **Install Tailscale** and wait for the notification.
2. Run `tailscale up` in a terminal. It shows a link.
3. Open the link in any browser, such as the one on your own computer, and approve the session.
4. Send a program's traffic through the proxy at `127.0.0.2:1055`, which accepts SOCKS5 and HTTP.

   ```sh
   tailscale status
   curl --proxy socks5h://127.0.0.2:1055 http://my-server:8080
   ssh -o ProxyCommand='tailscale nc %h %p' me@my-server
   ```

Add `--accept-routes` to `tailscale up` for networks behind a subnet router, and `--login-server` for your own server.

## Good to know

- **Only programs that use the proxy** reach the private network. `ping` does not work, so use `tailscale ping`.
- **Others can reach the session.** Machines that your access rules let in can open its ports, for example for [SSH](../ssh/README.md).
  `tailscale up --shields-up` blocks them.
- **With a persistent profile**, the next session with Tailscale connects on its own. Use such a profile in one session at a time.
  Without one, Tailscale removes the machine within about an hour after the session.
- **Keep a key in a file** if you use one instead of the link: `tailscale up --auth-key=file:key.txt`.

The log is in `/run/tailscale`.

## For administrators

A private network can open the session to people outside. **Off** on the **New** page only removes the offer. Users can still download the
program themselves, so enforce a ban in the firewall of the network. The server downloads it from `pkgs.tailscale.com`.
