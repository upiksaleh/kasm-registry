# Ubuntu Noble Plain

`codeupid/ubuntu-noble-plain` is a small XFCE desktop for Kasm Workspaces 1.19, built from the official `ubuntu:24.04` image. Only
[KasmVNC](https://github.com/kasmtech/KasmVNC), which shows the desktop in the browser, comes from Kasm. It is a short example for a
desktop of your own. In the registry it appears as **Ubuntu 24 Plain**.

**This image is experimental.** Kasm says that images without one of its core images are
[incompatible with some features](https://docs.kasm.com/docs/how-to/workspaces-sessions/container-workspace/customization/building-images/index.html).

## Try a local build

Run these commands from the [repository](https://github.com/upiksaleh/kasm-registry). Set a unique `VNC_PW` in your shell first.

```sh
python3 -B common/bake.py | docker buildx bake -f - --load ubuntu-noble-plain
docker run --rm --shm-size=512m -p 127.0.0.1:6901:6901 \
  -e VNC_PW="${VNC_PW:?Set VNC_PW first}" \
  codeupid/ubuntu-noble-plain:local
```

Open [KasmVNC](https://127.0.0.1:6901/) and sign in as `kasm_user` with that password.

## Configure Kasm

The workspace needs no **Docker Run Config Override**. Everything runs as `kasm-user` with UID 1000. A new persistent profile gets
Ubuntu's default files.

## Limits

- Sound, microphone, webcam, gamepad, printing, and upload and download in Kasm's panel need programs that only Kasm's own images have.
- Kasm's web filter, session recording and storage of profiles in S3 need them too.
- There is no session form, and none of the [features](https://github.com/upiksaleh/kasm-registry/blob/1.1/features/README.md) of the other images, such as sudo, SSH login and tools.
- There is no browser. Ubuntu offers Firefox and Chromium only as snap packages, and those do not run in a container.

## Make your own

Copy the [folder](https://github.com/upiksaleh/kasm-registry/tree/1.1/images/ubuntu-noble-plain) and add packages in its `Dockerfile`. See
[using your own Dockerfile](https://github.com/upiksaleh/kasm-registry/blob/1.1/docs/images.md#use-your-own-dockerfile).
