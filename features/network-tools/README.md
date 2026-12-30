# Network tools

Tools for finding out why something on the network does not answer.

## Use it

Choose **Everyday tools** in the launch form, then **Yes** for **Install Network tools**. A notification says when it is ready.

| Command | Purpose |
| --- | --- |
| `dig` | Ask a DNS server |
| `ping`, `traceroute`, `mtr` | Check whether a server answers, and the way to it |
| `nc -vz` | Try one port |
| `nmap -sT` | Find open ports |
| `openssl s_client` | Look at a TLS certificate |
| `ss -tlnp` | Show what listens in the session |
| `whois` | Owner of a domain or address |
| `tcpdump` | Record packets. Needs sudo |

```sh
dig +short example.com
nc -vz db.example.com 5432
nmap -sT -p 22,80,443 192.168.1.10
echo | openssl s_client -connect example.com:443 -servername example.com 2>/dev/null | openssl x509 -noout -enddate
```

## Limits

- **Without root**, `nmap` uses normal connections (`-sT`). `tcpdump`, and scans such as `-sS` and `-O`, need a session with
  [sudo](../sudo/README.md).
- **Private networks** behind [Tailscale](../tailscale/README.md) or [NetBird](../netbird/README.md) are only reachable through their proxy,
  which most of these tools cannot use.
- **Scan only networks that you may scan.** The packets come from the Kasm server.

They come from the package servers of Ubuntu or Debian. A session installs them again each time and adds about 40 MB.
