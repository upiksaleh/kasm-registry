# Remmina

[Remmina](https://remmina.org/), for Windows and other remote desktops.

## Use it

Choose **Desktop apps** in the launch form, then **Yes** for **Install Remmina**. A notification says when it is ready.

It appears in the applications menu under **Internet**.

Create a connection with the button at the top left, or type an address such as `server.example.com` next to **RDP**.

```sh
remmina -c rdp://me@windows.example.com
remmina -c vnc://192.168.1.20
```

Saved connections are in `~/.local/share/remmina`, which a persistent profile keeps, with their passwords. Leave the password empty to be asked each time.

It comes from the package servers of Ubuntu or Debian and is installed again each time.
