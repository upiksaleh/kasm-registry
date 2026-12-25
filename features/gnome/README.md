# GNOME

**Ubuntu Resolute (GNOME)** runs the desktop that Ubuntu 26.04 installs by default, with systemd, inside a Kasm session.
It is experimental.

## How it works

GNOME 50 only has a Wayland session, and KasmVNC is an X11 server. GNOME Shell therefore draws to a virtual monitor.
`mutter-devkit`, the viewer that GNOME's developers use for testing, shows that monitor in a window that fills the KasmVNC display.
The desktop follows the size of the browser window, and the clipboard and sound reach the user.

Ubuntu's viewer draws the mouse pointer into the picture, so every movement would send the whole screen through the network.
[`build.sh`](files/viewer/build.sh) therefore builds the viewer from Ubuntu's source package with
[a patch](files/viewer/pointer.patch) that gives the X server a real pointer. The browser then draws it, as in the other desktops.
The viewer is part of [mutter](https://gitlab.gnome.org/GNOME/mutter), under the GNU General Public License.

systemd is the first process of the container, as in a normal installation. It starts Kasm's own startup script and then GNOME
for the desktop user. The other images do not use systemd.

## What the permissions mean

The registry entry sets these in **Docker Run Config Override**. The container gets no capability, no device and not
`privileged`.

```json
{ "user": "root", "security_opt": ["writable-cgroups=true"], "tmpfs": { "/run": "" } }
```

| Setting | Why GNOME needs it |
| --- | --- |
| `writable-cgroups=true` | systemd sorts the processes of the container into groups. Docker normally makes these read-only |
| `/run` in `tmpfs` | systemd keeps the state of the session in memory |

The container sees only its own groups. On a server that mounts cgroups with `nsdelegate`, as systemd does, its root user cannot
raise the memory and CPU limits that Kasm sets.

## Prepare the server

Check these on each Kasm agent, not in a session.

| Check | Expected |
| --- | --- |
| `docker version --format '{{.Server.Version}}'` | 28.0 or later. An older Docker refuses to start the session |
| `stat -f -c %T /sys/fs/cgroup` | `cgroup2fs` |
| `grep cgroup2 /proc/mounts` | The options include `nsdelegate` |

If the container lacks a permission, the session opens XFCE instead, a notification says so, and the log of the container names
what is missing.

## Limits

- **The viewer is a tool for developers.** A later GNOME may change or drop it. If the patch no longer fits, a rebuild of this image
  fails and the published one stays.
- **Snap packages do not run**, so the App Center and Ubuntu's Firefox and Chromium are not in the image.
- **There is no graphics acceleration.** Everything is drawn by the CPU, and GNOME uses about three times the memory of XFCE.
- **Settings for hardware**, such as displays, networks, Bluetooth and energy, have no effect in a container.
- **The screen does not lock**, because the desktop user has no password. Kasm signs people in.
- Stopping the container takes until Docker's timeout, 10 seconds by default.

GNOME is only prepared for Ubuntu 26.04.
