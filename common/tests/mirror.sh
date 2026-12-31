# Tests that install packages source this and pass "${mirror[@]}" to docker run. The script sets $image.
# Ubuntu's own servers are sometimes too slow for GitHub's runners to finish within the time limits. They have a mirror
# nearby. Its packages have the same signatures.
mirror=()
if [[ ${GITHUB_ACTIONS:-} == true ]] &&
    sources=$(docker run --rm --entrypoint cat "$image" /etc/apt/sources.list.d/ubuntu.sources 2>/dev/null); then
    mirror_file=$(mktemp)
    sed -E 's#//(archive|security|ports)\.ubuntu\.com/#//azure.\1.ubuntu.com/#; s#//azure\.security\.#//azure.archive.#' \
        <<< "$sources" > "$mirror_file"
    chmod 644 "$mirror_file"
    mirror=(-v "$mirror_file:/etc/apt/sources.list.d/ubuntu.sources:ro")
fi
