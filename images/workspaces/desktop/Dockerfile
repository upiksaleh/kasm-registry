ARG CORE=ubuntu-noble
ARG BASE_IMAGE=codeupid/kasm-core-${CORE}:local

# Keep other features and variants out of the setup layers' cache keys.
FROM ${BASE_IMAGE} AS inputs
ARG CORE
ARG WORKSPACE=desktop
ARG VARIANT=zsh
ARG FEATURE_VERSIONS
ARG APT_SNAPSHOT
RUN --mount=type=bind,target=/src \
    python3 /src/resolve_features.py "$WORKSPACE" "$CORE" "$VARIANT" --stage /plan

FROM ${BASE_IMAGE}
ENV HOME=/root
RUN --mount=type=bind,from=inputs,source=/plan/shared,target=/features \
    --mount=type=bind,from=inputs,source=/plan/apt.conf,target=/etc/apt/apt.conf.d/99release \
    set -eu; while read -r feature; do bash "/features/$feature/setup.sh" </dev/null; done < /features/order.txt
RUN --mount=type=bind,from=inputs,source=/plan/variant,target=/features \
    --mount=type=bind,from=inputs,source=/plan/apt.conf,target=/etc/apt/apt.conf.d/99release \
    set -eu; while read -r feature; do bash "/features/$feature/setup.sh" </dev/null; done < /features/order.txt

ENV HOME=/home/kasm-user CODEUP_SHELL=auto
