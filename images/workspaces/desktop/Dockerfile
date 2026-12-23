ARG CORE=ubuntu-noble
ARG BASE_IMAGE=codeupid/kasm-core-${CORE}:local

# Keep other features and variants out of the setup layers' cache keys.
FROM ${BASE_IMAGE} AS inputs
ARG CORE
ARG WORKSPACE=desktop
ARG VARIANT=zsh
RUN --mount=type=bind,target=/src \
    python3 /src/resolve_features.py "$WORKSPACE" "$CORE" "$VARIANT" --stage /plan

FROM ${BASE_IMAGE}
ENV HOME=/root
ARG OMZ_REVISION
ARG OMZ_SHA256
RUN --mount=type=bind,from=inputs,source=/plan/shared,target=/features \
    set -eu; while read -r feature; do bash "/features/$feature/setup.sh" </dev/null; done < /features/order.txt
RUN --mount=type=bind,from=inputs,source=/plan/variant,target=/features \
    set -eu; while read -r feature; do bash "/features/$feature/setup.sh" </dev/null; done < /features/order.txt

ENV HOME=/home/kasm-user CODEUP_SHELL=auto
