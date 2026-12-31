#!/bin/bash
# FEATURE_VERSION is the version of Docker Engine. The checksum belongs to the key that signs Docker's packages.
set -eu
key=/etc/apt/keyrings/docker.asc
source=/etc/apt/sources.list.d/docker.list
. /etc/os-release
release=ubuntu.$VERSION_ID~$VERSION_CODENAME
curl -fsSL --retry 3 --connect-timeout 10 https://download.docker.com/linux/ubuntu/gpg -o docker.asc
echo "$FEATURE_SHA256  docker.asc" | sha256sum -c -
install -Dm 0644 docker.asc "$key"
echo "deb [signed-by=$key] https://download.docker.com/linux/ubuntu $VERSION_CODENAME stable" > "$source"
apt-get update
apt-get install -y --no-install-recommends fuse-overlayfs slirp4netns uidmap \
    "docker-ce=5:$FEATURE_VERSION-1~$release" "docker-ce-cli=5:$FEATURE_VERSION-1~$release" \
    "docker-ce-rootless-extras=5:$FEATURE_VERSION-1~$release" "containerd.io=2.4.3-1~$release" \
    "docker-buildx-plugin=0.39.1-1~$release" "docker-compose-plugin=5.8.1-1~$release"
rm -rf /var/lib/apt/lists/* "$source" "$key"

# Root in a container with these permissions could take over the server, so the desktop user must never become root.
# No program may switch to root. The two that Docker needs get only the capability they use.
# That includes programs in the packages that sessions install.
harmless='find / -xdev -ignore_readdir_race -type f -perm -4000 -exec chmod u-s {} +'
echo "DPkg::Post-Invoke { \"$harmless\"; };" > /etc/apt/apt.conf.d/99codeup-docker
eval "$harmless"
setcap cap_setuid=ep /usr/bin/newuidmap
setcap cap_setgid=ep /usr/bin/newgidmap
# Kasm runs these as root for its printer and web filter. Users could edit them or the folder one of them works in.
chmod go-w /etc/cups/start_cups.sh /etc/cups/ppd/kasm.ppd /etc/squid/*
sed -i -e 's|/tmp/working_certs|/run/codeup-squid|g' -e '/^    for certDB in /,/^    done$/d' /etc/squid/start_squid.sh
if grep -Eq '/tmp/|find /' /etc/squid/start_squid.sh; then
    echo "Kasm changed start_squid.sh. Check it for files that users control." >&2
    exit 1
fi

# The IDs of users inside containers. The number still fits after the account gets another name.
echo 1000:100000:65536 | tee /etc/subuid > /etc/subgid
# Docker's default filter for system calls also covers this session. It blocks two calls that runc can do without.
install -d /usr/local/lib/codeup-docker
cat > /usr/local/lib/codeup-docker/runc <<'COMMAND'
#!/bin/bash
args=()
while (($#)); do
    args+=("$1")
    case $1 in
        create|run) shift; exec /usr/bin/runc "${args[@]}" --no-pivot --no-new-keyring "$@" ;;
    esac
    shift
done
exec /usr/bin/runc "${args[@]}"
COMMAND
chmod 0755 /usr/local/lib/codeup-docker/runc
# The files of the session are on overlayfs, which containerd's own storage cannot use. Docker's older drivers can.
# Other sessions on the same server cannot reach a published port, unless the user asks for 0.0.0.0.
install -d /etc/docker
cat > /etc/docker/daemon.json <<'CONFIG'
{
  "features": { "containerd-snapshotter": false },
  "ip": "127.0.0.1",
  "default-network-opts": { "bridge": { "com.docker.network.bridge.host_binding_ipv4": "127.0.0.1" } }
}
CONFIG
