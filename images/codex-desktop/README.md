# Codex Desktop

`codeupid/codex-desktop` shows only OpenAI's Codex app on Ubuntu 24.04 for Kasm Workspaces 1.19. It has Firefox for signing in and
no panel or desktop icons. In the registry it appears as **Codex Desktop**.

**This image is experimental and unofficial.** It does not contain the app. Each session downloads it from OpenAI, which needs
internet access. The app is covered by [OpenAI's terms](https://openai.com/policies/).

## Try a local build

Run these commands from the [repository](https://github.com/upiksaleh/kasm-registry). Set a unique `VNC_PW` in your shell first.

```sh
python3 -B common/bake.py | docker buildx bake -f - --load codex-desktop
docker run --rm --shm-size=1g -p 127.0.0.1:6901:6901 \
  -e VNC_PW="${VNC_PW:?Set VNC_PW first}" \
  codeupid/codex-desktop:local
```

Open [KasmVNC](https://127.0.0.1:6901/) and sign in as `kasm_user` with that password.

## Configure Kasm

[Kasm needs `"user": "root"`](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/kasm-core-ubuntu-noble/README.md#configure-a-session) in **Docker Run Config Override**. The CodeUP registry entry includes it.
A persistent profile keeps the sign-in for the next session.

See the [Codex Desktop guide](https://github.com/upiksaleh/kasm-registry/blob/1.1/features/codex-desktop/README.md) for signing in, faster starts and isolation.
