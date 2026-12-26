# SSH

A user pastes a public key in the launch form and can then log in to the running session with SSH, `scp` and `sftp`.
Without a key, no SSH server starts.

## Log in

1. Copy the line in your `.pub` file, such as `~/.ssh/id_ed25519.pub`. If you have no key, `ssh-keygen -t ed25519` makes one.
2. Start the workspace and paste the line in **SSH public key**.
3. Wait for the notification that SSH is on. It shows the user, the address inside the Docker network and the host key.
4. Connect with the address of the [way that your administrator chose](#reach-the-session-from-outside).

   ```sh
   ssh kasm-user@192.168.150.17
   ```

The user is the **Linux username** of the form, or `kasm-user`. The message is also in `/var/lib/codeup-ssh/message`, next to
the log `sshd.log`. Add a line to `authorized_keys` in that folder to let in another key until the session ends.

**Each session has a new host key**, so SSH warns when another session gets the same address. Compare the fingerprint with
the one in the notification, then remove the old entry with `ssh-keygen -R <address>`.

**SSH does not keep a session alive.** Kasm deletes, stops or pauses it when no browser has been connected for a while, by default one
hour. The group setting [`keepalive_expiration`](https://docs.kasm.com/docs/how-to/security/users-groups-mgmt/groups) changes that.

## Reach the session from outside

The server listens on port 22 of the session. A session normally has an address that only its Docker server can reach.

| Way | Reachable from | Good for | Setup |
| --- | --- | --- | --- |
| [Tailscale](#tailscale) | Your Tailscale network, over the internet too | A few people, no change on the server | The user, in the session |
| [IPVLAN](#ipvlan) | The local network or VLAN | Many sessions, each with its own address | The administrator, on every agent |
| [Fixed port](#fixed-port) | Everyone who reaches the server | One session at a time | The administrator, in the workspace |

### Tailscale

Choose **Yes** for **Install Tailscale** in the launch form, then [sign in](../../images/kasm-core-ubuntu-noble/README.md#tailscale)
with `tailscale up` in the session. From another machine in your tailnet, connect to the address that `tailscale ip -4` shows.

```sh
ssh kasm-user@100.101.102.103
```

`tailscale up --shields-up` blocks these connections.

### IPVLAN

Docker's [IPvlan driver](https://docs.docker.com/engine/network/drivers/ipvlan/) gives every session an address in your own network.
Follow [Kasm's guide](https://docs.kasm.com/docs/how-to/networking/ipvlan) for the network cards and VLANs of the agent. Then create the network on each agent.
This example is for a local network `192.168.150.0/24` on `eth0`.

```sh
docker network create -d ipvlan \
  --subnet=192.168.150.0/24 --gateway=192.168.150.1 --ip-range=192.168.150.64/27 \
  -o ipvlan_mode=l2 -o parent=eth0 workspaces
```

- **`--ip-range`** must lie inside `--subnet`. Leave these addresses out of your DHCP server, and give each agent a range of its own.
  Docker does not know which addresses are in use elsewhere.
- **`parent`** is the network card of the agent, or a VLAN on it such as `eth0.150`.

Set **Restrict Workspace to Docker Network** to `workspaces` in the workspace. New sessions get an address from the range, which
the notification shows and which can change with each session.

- The agent and its sessions cannot reach each other through this address, because
  [Linux filters it](https://docs.docker.com/engine/network/drivers/ipvlan/#ipvlan-l2-mode-example-usage). Test from another computer.
- Every port of the session is open to that network, not only SSH. Use a firewall if that is too much.

### Fixed port

Add `ports` to **Docker Run Config Override** and keep what is there. It takes the
[format of Docker's Python library](https://docker-py.readthedocs.io/en/stable/containers.html), with the port of the session first.

```json
{ "user": "root", "ports": { "22/tcp": 2222 }, "environment": { "CODEUP_FORM_SSH": "true" } }
```

```sh
ssh -p 2222 kasm-user@kasm-agent.example.com
```

**Only one session per agent can run**, because the next one cannot get the same port and fails to start. Use a workspace of its own for
this, limited to one person. Port 2222 is open to everyone who can reach the agent.

## For administrators

- **Turn it off** with **SSH Access** on the **New** page, or remove `CODEUP_FORM_SSH` from Docker Run Config Override and the field from
  **Launch Config**. Users can still install a server themselves if they have sudo, so enforce a ban in the firewall.
- **SSH goes around Kasm.** Files, text and forwarded ports pass even if the group may not upload, download or use the clipboard.
  Kasm only sees the desktop in the browser.
- **`CODEUP_SSH_KEY` in the workspace** lets one key into the sessions of all users who do not enter their own. Leave it out
  unless you want that.

## How it is secured

- **Keys only.** Passwords are off, and root cannot log in.
- **The server runs as the desktop user** without privileges, so it can start nothing as anyone else. A user with sudo has root
  inside the container through SSH too, as in the terminal of the desktop.
- **Only the key of the form counts.** A `~/.ssh/authorized_keys` in a persistent profile is not used.
- **No key is in the image.** The session makes its host key when SSH starts. A public key is not secret. A private key never belongs in
  the form, and the form refuses it.
- RSA keys need 2048 bits or more. An answer has room for 4096.

## What was tested

Every build logs in from a second container on Ubuntu 24.04, Ubuntu 26.04 and KasmOS, on amd64 and arm64. The fixed port and Tailscale
were tried by hand with Docker, with Headscale in place of Tailscale's own servers. **IPVLAN was not tried**, and none of the three on a real Kasm
server yet.
