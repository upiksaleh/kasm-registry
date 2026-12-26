# KDE Plasma

**Ubuntu 26 KDE** has KDE Plasma in place of XFCE, with the file manager Dolphin, the terminal Konsole, the editor Kate, the viewers Okular and
Gwenview, and the system settings. It is experimental. Plasma belongs to the image, so sessions of other desktops cannot add it.

## Good to know

- It is Plasma's X11 session, because KasmVNC is an X11 server.
- **Window effects are off**, since they need a graphics card. File indexing is off too.
- **The screen does not lock**, because the desktop user has no password. Kasm signs people in.
- **There is no software center.** Install packages with `apt` when [sudo](../sudo/README.md) is on.
- **There is no browser.** Ubuntu offers Firefox and Chromium only as snap packages, and those do not run in a container.

It needs no extra container permissions. It is only prepared for Ubuntu 26.04.
