ARG KASM_TAG=1.19.0
# description: Ubuntu Noble XFCE desktop and base image with Bash and configurable user settings.
FROM kasmweb/core-ubuntu-noble:${KASM_TAG} AS kasm
USER root

# Keep other features and variants out of the setup layers' cache keys.
FROM kasm AS inputs
ARG FEATURE_VERSIONS
ARG APT_SNAPSHOT
RUN --mount=type=bind,target=/src/images \
    --mount=type=bind,from=features,target=/src/features \
    python3 /src/images/resolve_features.py core ubuntu-noble --stage /plan

FROM kasm
ENV HOME=/root
WORKDIR /

RUN --mount=type=bind,source=common/configure-xfce.py,target=/tmp/configure-xfce.py \
    python3 /tmp/configure-xfce.py && \
    printf '%s\n' 'PS1="\u:\w$ "' >> /home/kasm-default-profile/.bashrc
COPY --chmod=755 common/entrypoint.sh /opt/codeup-kasm/bin/codeup-init
COPY --chmod=644 common/settings.py common/load-bashrc.sh /opt/codeup-kasm/bin/
COPY --chmod=755 common/install-features.sh common/session.sh /opt/codeup-kasm/bin/
COPY --chmod=644 common/session.desktop /etc/xdg/autostart/codeup-session.desktop
RUN sed -i 's|^\( *\)source $HOME/.bashrc$|\1source /opt/codeup-kasm/bin/load-bashrc.sh|' /dockerstartup/vnc_startup.sh && \
    grep -q '^ *source /opt/codeup-kasm/bin/load-bashrc.sh$' /dockerstartup/vnc_startup.sh

RUN --mount=type=bind,from=inputs,source=/plan/shared,target=/features \
    --mount=type=bind,from=inputs,source=/plan/apt.conf,target=/etc/apt/apt.conf.d/99release \
    bash /features/install.sh
COPY --from=inputs /plan/session/ /opt/codeup-kasm/session/

# Each setting has its default in common/settings.json or in the feature.json of its feature.
ENV HOME=/home/kasm-user

# Only the account setup runs as root. Kasm starts as UID 1000.
ENTRYPOINT ["/opt/codeup-kasm/bin/codeup-init", "/dockerstartup/kasm_default_profile.sh", "/dockerstartup/vnc_startup.sh", "/dockerstartup/kasm_startup.sh"]
CMD ["--wait"]
