# Docker

**Ubuntu 24 Docker** runs containers, builds images and uses Compose and Buildx inside a Kasm session. Docker runs
as the desktop user, never as root ([rootless mode](https://docs.docker.com/engine/security/rootless/)).

Its container needs more permissions on the server than the other desktops. Read [what that means](#what-the-permissions-mean)
before you install it.

## Use Docker

Docker starts with the desktop. Open a terminal and use it as usual.

```bash
docker run --rm hello-world
docker compose up -d
```

- **Published ports** open on `localhost` inside the session, below 1024 too. Other sessions cannot reach them. Use
  `-p 0.0.0.0:8080:80` to open one to the network of the session.
- **Images, containers and volumes** last as long as the session, unless the administrator [adds a volume](#keep-images-between-sessions).
- **Root** exists only inside your containers. The desktop has no `sudo`. To install a package, use a container.
- **Your own settings** go in `~/.config/docker/daemon.json`, for example a registry mirror. They are added to
  `/etc/docker/daemon.json`. Apply them with `/opt/codeup-kasm/session/docker/session.sh restart`, which stops your containers.

If Docker does not start, a notification gives the reason. The log is `/run/codeup-docker/docker.log`.

### Limits

- `--memory` and `--cpus` have no effect. The limits of the Kasm session apply to all its containers together.
- `--network host` uses the network of Docker, not that of the session. Publish ports instead.
- Containers cannot reach servers in the address range of one of Docker's own networks, `172.17.0.0/16` and up. Set
  `default-address-pools` in your settings to move them.
- Storage in the session uses `fuse-overlayfs`, which is slower than Docker on a server. A volume avoids that.

## What the permissions mean

The registry entry sets these in **Docker Run Config Override**. It does not use `privileged`, which
[Kasm's own guide](https://docs.kasm.com/docs/how-to/workspaces-sessions/container-workspace/docker-in-kasm/index.html) needs.

| Setting | Why Docker needs it |
| --- | --- |
| `"cap_add": ["SYS_ADMIN"]` | Prepares `/proc` and `/sys` as root before the desktop starts. The desktop user does not have this capability. Docker's filter for system calls stays on, but with this it allows mounts and namespaces |
| `"security_opt": ["apparmor=unconfined"]` | Docker's AppArmor profile blocks every mount, including those of containers |
| `/dev/net/tun` in `devices` | Network of the containers |
| `/dev/fuse` in `devices` | Storage of the containers |

**In a normal desktop, root inside the container is still locked in. Here it is not.** Whoever becomes root in this container
can take over the Kasm server and see every other session on it. The image therefore closes the ways to root:

- `sudo` is not available, whatever `CODEUP_SUDO` says, and no program can switch to root.
- [Extra packages](../extra-packages/README.md) are not available either, because root installs them.
- Docker and everything it starts have the rights of the desktop user, even with `docker run --privileged`.
- Scripts that Kasm runs as root for its printer and web filter no longer read files that users can change.

What remains is a flaw in Linux, in Docker or in what Kasm itself runs as root in the container. Users of this workspace
reach more of the Linux kernel than others, so a flaw is easier to use. For that reason:

- **Offer it only to people you would trust with the server**, through a Kasm group of their own.
- **Keep the server updated**, and use a separate Kasm agent for this workspace if other people's sessions matter.
- **Never mount `/var/run/docker.sock`** of the server into a session. It gives full control of the server without any flaw.
- **Do not add `privileged`**. Docker does not need it here.

## Prepare the server

Check these on each Kasm agent, not in a session.

| Check | Expected |
| --- | --- |
| `ls /dev/fuse /dev/net/tun` | Both exist. Without them, Kasm cannot start the session |
| `sysctl user.max_user_namespaces` | More than 0 |
| `sysctl kernel.apparmor_restrict_unprivileged_userns` | `0`, or `1` with the next check. Only Ubuntu 23.10 and later have it |
| `sudo aa-status \| grep rootlesskit` | Listed, when the previous value is `1`. Ubuntu 24.04 includes this profile |

Images fill the disk of the server until the session ends, and Kasm's memory and CPU limits do not cover disk space.

### Keep images between sessions

Map a folder of the server to `/var/lib/docker` in **Volume Mappings**. Give each user a separate folder and use it in one session at
a time. On ext4 or XFS, Docker then also uses the faster `overlay2`. NFS does not work. The files belong to the user IDs 1000
and 100000 to 165535, so `skip_check` keeps Kasm from changing their owner.

```json
{ "/mnt/kasm_docker/{user_id}": { "bind": "/var/lib/docker", "mode": "rw", "uid": 1000, "gid": 1000, "required": true, "skip_check": true } }
```

### Settings for everyone

Map a file to `/etc/docker/daemon.json` with **File Mapping**. Keep the content of [the one in the image](install.sh) and add yours.

## Maintain

`version` in [`feature.json`](feature.json) is the version of Docker Engine, and `sha256` belongs to the key that signs Docker's packages.
The versions of containerd, Buildx and Compose are in [`install.sh`](install.sh).
