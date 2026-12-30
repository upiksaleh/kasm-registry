# cloudflared

The client of [Cloudflare Tunnel](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/). It opens a
port of the session to others, or an app behind Cloudflare Access to you.

## Use it

Choose **Networks and tunnels** in the launch form, then **Yes** for **Install cloudflared**. A notification says when it is ready.

- **Share a port.** The command prints a temporary public address. Anyone with that address can open it until you press Ctrl+C.

  ```sh
  cloudflared tunnel --url http://localhost:3000
  ```

- **Use your own tunnel.** Sign in with `cloudflared tunnel login`, then create and run it as in Cloudflare's guide.
- **Open an app behind Access** on a port of the session.

  ```sh
  cloudflared access tcp --hostname app.example.com --url localhost:5432
  ```

It needs no sudo and no extra container permissions.

## For administrators

A tunnel can open a session to people outside. **Off** on the **New** page only removes the offer. Users can still download the program
themselves, so enforce a ban in the firewall of the network. The server downloads it from `github.com`.
