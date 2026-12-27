# Claude Desktop

`codeupid/claude-desktop` shows only Anthropic's Claude app on Ubuntu 24.04 for Kasm Workspaces 1.19. It has Firefox for signing in and
no panel or desktop icons. In the registry it appears as **Claude Desktop**.

**This image is experimental and unofficial.** It does not contain the app. Each session downloads it from Anthropic, which needs
internet access. The app is covered by [Anthropic's terms](https://www.anthropic.com/legal/consumer-terms).

## Try a local build

Run these commands from the [repository](https://github.com/upiksaleh/kasm-registry). Set a unique `VNC_PW` in your shell first.

```sh
python3 -B common/bake.py | docker buildx bake -f - --load claude-desktop
docker run --rm --shm-size=1g -p 127.0.0.1:6901:6901 \
  -e VNC_PW="${VNC_PW:?Set VNC_PW first}" \
  codeupid/claude-desktop:local
```

Open [KasmVNC](https://127.0.0.1:6901/) and sign in as `kasm_user` with that password.

## Configure Kasm

[Kasm needs `"user": "root"`](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/kasm-core-ubuntu-noble/README.md#configure-a-session) in **Docker Run Config Override**. The CodeUP registry entry includes it.
A persistent profile keeps the sign-in for the next session.

See the [Claude Desktop guide](https://github.com/upiksaleh/kasm-registry/blob/1.1/features/claude-desktop/README.md) for signing in, faster starts and isolation.
