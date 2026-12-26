# Sudo

Root commands without a password inside the session, for example to install a package.

## Use it

Set **Sudo access** to **Enabled** in the launch form. It is off unless you turn it on.

```sh
sudo apt update
sudo apt install tree
```

What you install stays in the container and is gone after the session. Only the home folder can be kept, in a persistent profile.

## For administrators

**Sudo Access** on the **New** page has three choices.

| Choice | Effect |
| --- | --- |
| Off | Nobody has sudo, and the form does not ask |
| Users choose | Each user decides for their own session. The catalog entries start with this |
| Everyone | Every session has sudo |

Root is locked in the container, but it can change everything there, including the programs that Kasm runs in the session. Offer it only
to people you trust. [Ubuntu 24 Docker](../docker/README.md) never has sudo, because its container has more permissions on the server.
