#!/bin/bash
# The permissions of workspaces/kasm-core-ubuntu-noble-docker. Everything here runs as the desktop user.
allowed=(--cap-add SYS_ADMIN --security-opt apparmor=unconfined --device /dev/fuse --device /dev/net/tun)
# Docker and its containers do not need privileges to reach the images here.
docker pull -q alpine >/dev/null
docker save alpine > "$work/alpine.tar"
images=(-v "$work/alpine.tar:/images.tar:ro")
start='/opt/codeup-kasm/bin/session.sh
docker info >/dev/null || { cat /run/codeup-docker/{message,docker.log}; exit 1; }'

# Without a network: run, build and publish. A second session.sh changes nothing.
profile "${allowed[@]}" "${images[@]}" -e CODEUP_USERNAME=test-user -e CODEUP_SUDO=true <<CHECK
$start
[[ \$(docker info --format '{{.Driver}} {{.ServerVersion}}') == "fuse-overlayfs $(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["version"])' "$folder/feature.json")" ]]
[[ \$(docker info --format '{{.SecurityOptions}}') == *rootless* ]]
/opt/codeup-kasm/session/docker/session.sh
[[ \$(pgrep -c -x dockerd) == 1 && -z \$(pgrep -u 0 -d, 'docker|containerd|rootlesskit') ]]
docker load -q -i /images.tar
[[ \$(docker run --rm alpine id -u) == 0 && \$(docker run --rm --pid host --network host alpine echo ready) == ready ]]

mkdir ~/app && cd ~/app
printf '%s\n' 'FROM alpine' 'RUN adduser -D app && echo built > /home/app/page && chown app /home/app/page' 'USER app' \
    'CMD while true; do (printf "HTTP/1.0 200 OK\r\n\r\n"; cat ~/page) | nc -l -p 8000; done' > Dockerfile
cat > compose.yaml <<'COMPOSE'
services:
  web:
    build: .
    ports: ["80:8000"]
    volumes: ["data:/data"]
  client:
    image: alpine
    command: sh -c 'until wget -qO- http://web:8000; do sleep 0.2; done'
volumes:
  data:
COMPOSE
docker compose up -d web
[[ \$(timeout 60 docker compose run --rm -T client </dev/null) == built ]]
[[ \$(curl -s --retry 5 --retry-connrefused --max-time 5 http://localhost) == built ]]
# Only this session reaches the port.
ss -ltnH | grep -q '127.0.0.1:80 '
if ss -ltnH | grep -q '0.0.0.0:80 '; then exit 1; fi
docker compose down -v

# Containers that ask for every privilege still act as the desktop user.
if docker run --rm --privileged -v /:/session alpine sh -c 'echo x > /session/opt/codeup-kasm/bin/codeup-init' 2>/dev/null; then exit 1; fi
if docker run --rm --privileged alpine sh -c 'echo x > /proc/sys/kernel/core_pattern' 2>/dev/null; then exit 1; fi
if docker run --rm --privileged --pid host -v /:/session alpine chroot /session cat /etc/shadow 2>/dev/null; then exit 1; fi

# Root in this container could take over the server. No program leads there.
[[ -z \$(find / -xdev -type f -perm -4000 2>/dev/null) ]]
if sudo -n true 2>/dev/null; then exit 1; fi
for file in /etc/squid/start_squid.sh /etc/squid/squid.conf /etc/cups/start_cups.sh /etc/docker/daemon.json; do [[ ! -w \$file ]]; done
CHECK

# With a network: names from the DNS server of the session, a pull and packages. The user's settings are added.
# Tools that the user picks are installed as root, which must not open a way to root either.
source "$folder/../../common/tests/mirror.sh"
network=codeup-docker-test-$$
docker network create "$network" >/dev/null
trap 'docker network rm "$network" >/dev/null; rm -rf "$work"' EXIT
docker run --rm -i --network "$network" --entrypoint /opt/codeup-kasm/bin/codeup-init "${allowed[@]}" "${mirror[@]}" \
    -e CODEUP_INSTALL_KUBECTL=true -e CODEUP_INSTALL_NETBIRD=true -e CODEUP_INSTALL_VSCODIUM=true \
    -e CODEUP_INSTALL_EXTRA_PACKAGES=true -e CODEUP_EXTRA_PACKAGES=sudo "$image" \
    /dockerstartup/kasm_default_profile.sh bash -eu <<CHECK
mkdir -p ~/.config/docker
echo '{"features": {"example": true}, "registry-mirrors": ["https://mirror.gcr.io"]}' > ~/.config/docker/daemon.json
$start
[[ \$(< /var/lib/codeup-features/message) == "Ready to use: kubectl, NetBird, VSCodium." ]]
kubectl version --client=true
[[ ! -w /usr/local/bin/kubectl && ! -w /usr/local/lib/netbird/netbird && -z \$(pgrep -u 0 -f install-features) ]]
[[ -z \$(find / -xdev -type f -perm -4000 2>/dev/null) ]]
if sudo -n true 2>/dev/null; then exit 1; fi
docker info --format '{{.Driver}} {{.RegistryConfig.Mirrors}}' | grep -Fx 'fuse-overlayfs [https://mirror.gcr.io/]'
docker network create example
docker run --rm --network example alpine sh -c 'nslookup github.com >/dev/null'
printf '%s\n' 'FROM ubuntu:24.04' 'RUN apt-get update && apt-get install -y --no-install-recommends jq' | docker build -q -t packages -
docker run --rm packages jq --version
CHECK

# Without the permissions or with broken settings, the session starts and says what is wrong.
missing='
if /opt/codeup-kasm/session/docker/session.sh; then exit 1; fi
grep -q "Docker Run Config Override" /run/codeup-docker/message
if docker info &>/dev/null; then exit 1; fi'
profile <<< "$missing"
profile "${allowed[@]:0:4}" --device /dev/fuse <<< "$missing"
profile "${allowed[@]:2}" <<< "$missing"
! grep -qs Y /sys/module/apparmor/parameters/enabled ||
    profile "${allowed[@]:0:2}" "${allowed[@]:4}" <<< "$missing"
profile "${allowed[@]}" <<'CHECK'
mkdir -p ~/.config/docker
echo '{' > ~/.config/docker/daemon.json
if /opt/codeup-kasm/session/docker/session.sh; then exit 1; fi
grep -q 'not valid JSON' /run/codeup-docker/message
rm ~/.config/docker/daemon.json
/opt/codeup-kasm/session/docker/session.sh
[[ $(docker info --format '{{.Debug}}') == false ]]
echo '{"debug": true}' > ~/.config/docker/daemon.json
/opt/codeup-kasm/session/docker/session.sh restart
[[ $(docker info --format '{{.Debug}}') == true ]]
CHECK

# A volume keeps images for the next session and allows Linux's own overlay storage.
volume=$(docker volume create)
trap 'docker volume rm "$volume" >/dev/null; docker network rm "$network" >/dev/null; rm -rf "$work"' EXIT
for run in 1 2; do
    profile "${allowed[@]}" "${images[@]}" -v "$volume:/var/lib/docker" -e run=$run <<CHECK
$start
[[ \$(docker info --format '{{.Driver}} {{.Images}}') == "overlay2 \$((run - 1))" ]]
docker load -q -i /images.tar
docker run --rm alpine true
CHECK
done
