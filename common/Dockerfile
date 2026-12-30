# Every image in images/ uses this file. bake.py passes the image's name and its parent as "base", which is
# Kasm's image or another one of ours. The steps before the features change nothing in an image that has them.
FROM base AS parent
USER root

# Keep other images and features out of the cache keys of the layers below.
FROM parent AS inputs
ARG IMAGE
ARG FEATURE_VERSIONS
ARG APT_SNAPSHOT
RUN --mount=type=bind,target=/src/common \
    --mount=type=bind,from=images,target=/src/images \
    --mount=type=bind,from=features,target=/src/features \
    python3 -B /src/common/resolve_features.py "$IMAGE" --stage /plan

FROM parent
ENV HOME=/root
WORKDIR /

RUN --mount=type=bind,source=configure-xfce.py,target=/tmp/configure-xfce.py \
    python3 /tmp/configure-xfce.py && \
    prompt='PS1="\u:\w$ "' && \
    { grep -Fxq "$prompt" /home/kasm-default-profile/.bashrc || printf '%s\n' "$prompt" >> /home/kasm-default-profile/.bashrc; }
COPY --chmod=755 entrypoint.sh /opt/codeup-kasm/bin/codeup-init
COPY --chmod=644 settings.py load-bashrc.sh /opt/codeup-kasm/bin/
COPY --chmod=755 install-features.sh install-packages.sh session.sh waiting-shell.sh /opt/codeup-kasm/bin/
COPY --chmod=644 session.desktop /etc/xdg/autostart/codeup-session.desktop
RUN sed -i 's|^\( *\)source $HOME/.bashrc$|\1source /opt/codeup-kasm/bin/load-bashrc.sh|' /dockerstartup/vnc_startup.sh && \
    grep -q '^ *source /opt/codeup-kasm/bin/load-bashrc.sh$' /dockerstartup/vnc_startup.sh

RUN --mount=type=bind,from=inputs,source=/plan/features,target=/features \
    --mount=type=bind,from=inputs,source=/plan/apt.conf,target=/etc/apt/apt.conf.d/99release \
    bash /features/install.sh
# The settings and scripts of the image's own features and the ones it inherits.
COPY --from=inputs /plan/session/ /opt/codeup-kasm/session/

# Each setting has its default in settings.json or in the feature.json of its feature.
ENV HOME=/home/kasm-user

# Only the account setup runs as root. Kasm starts as UID 1000.
ENTRYPOINT ["/opt/codeup-kasm/bin/codeup-init", "/dockerstartup/kasm_default_profile.sh", "/dockerstartup/vnc_startup.sh", "/dockerstartup/kasm_startup.sh"]
CMD ["--wait"]
