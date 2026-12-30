# A desktop from plain Ubuntu. Only KasmVNC comes from Kasm, from the version that Kasm 1.19 uses itself.
ARG TARGETARCH

FROM scratch AS amd64
ADD --checksum=sha256:89a5d1fbe9e032b122202be158a2b25f15c97e0a5b8dcf92a5e6835c7b7b2acd \
    https://github.com/kasmtech/KasmVNC/releases/download/v1.5.2/kasmvncserver_ubuntu_noble_1.5.2_amd64.deb /kasmvnc.deb

FROM scratch AS arm64
ADD --checksum=sha256:4d680f3d1eb77fb155ae67af7f9fa25d7fbd38a7f69ae146784c7f738e2eed1a \
    https://github.com/kasmtech/KasmVNC/releases/download/v1.5.2/kasmvncserver_ubuntu_noble_1.5.2_arm64.deb /kasmvnc.deb

FROM ${TARGETARCH} AS kasmvnc

FROM base
RUN --mount=type=bind,from=kasmvnc,target=/kasmvnc \
    apt-get update && \
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        /kasmvnc/kasmvnc.deb ca-certificates curl dbus-x11 openssl tzdata xfce4 xfce4-terminal && \
    rm -rf /var/lib/apt/lists/*
# Kasm runs its sessions as UID 1000 and keeps a persistent profile in this home folder.
RUN usermod -l kasm-user -c '' -d /home/kasm-user -m -G '' ubuntu && groupmod -n kasm-user ubuntu
COPY kasmvnc.yaml /etc/kasmvnc/
COPY --chmod=755 start.sh /usr/local/bin/start-desktop

USER 1000
ENV HOME=/home/kasm-user LANG=C.UTF-8
WORKDIR /home/kasm-user
EXPOSE 6901
CMD ["start-desktop"]
