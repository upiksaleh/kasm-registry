# Helpers for the image tests. The script that sources this file sets $image.
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
chmod 755 "$work"

# Run the real account, feature and profile setup, then the commands on standard input as the desktop
# user. Each call gets a fresh profile and no network. Arguments go to docker run.
profile() {
    docker run --rm -i --network none --hostname localhost --entrypoint /opt/codeup-kasm/bin/codeup-init \
        -e EXPECT_FEATURES="${features:-}" "$@" "$image" /dockerstartup/kasm_default_profile.sh bash -eu
}

# The same with a launch form. Usage: form '{"CODEUP_SHELL": "bash"}' [docker run arguments]
form() {
    printf '%s' "$1" > "$work/form.json"
    profile -v "$work/form.json:/dockerstartup/codeup_launch_form.json:ro" "${@:2}"
}

# Check that the workspace settings in the docker run arguments stop the session.
refuses() {
    if docker run --rm --network none --entrypoint /opt/codeup-kasm/bin/codeup-init "$@" "$image" /bin/true; then
        echo "Unexpectedly accepted $*" >&2
        return 1
    fi
}
