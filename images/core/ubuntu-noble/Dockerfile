ARG KASM_TAG=1.19.0
# description: Ubuntu Noble XFCE desktop and base image with Bash and configurable user settings.
FROM kasmweb/core-ubuntu-noble:${KASM_TAG}

USER root
ENV HOME=/root
WORKDIR /

RUN --mount=type=bind,source=common/configure-xfce.py,target=/tmp/configure-xfce.py \
    python3 /tmp/configure-xfce.py && \
    printf '%s\n' 'PS1="\u:\w$ "' >> /home/kasm-default-profile/.bashrc
COPY --chmod=755 common/entrypoint.sh /opt/codeup-kasm/bin/codeup-init
COPY --chmod=644 common/launch-form.py /opt/codeup-kasm/bin/launch-form.py
COPY --chmod=644 common/load-bashrc.sh /opt/codeup-kasm/bin/load-bashrc.sh
COPY --chmod=755 common/dotfiles.sh /opt/codeup-kasm/bin/dotfiles.sh
COPY --chmod=644 common/dotfiles.desktop /etc/xdg/autostart/codeup-dotfiles.desktop
RUN sed -i 's|^\( *\)source $HOME/.bashrc$|\1source /opt/codeup-kasm/bin/load-bashrc.sh|' /dockerstartup/vnc_startup.sh && \
    grep -q '^ *source /opt/codeup-kasm/bin/load-bashrc.sh$' /dockerstartup/vnc_startup.sh

ENV HOME=/home/kasm-user \
    CODEUP_USERNAME=kasm-user \
    CODEUP_SHELL=bash \
    CODEUP_SUDO=false \
    CODEUP_FORM_SUDO=false \
    CODEUP_FORM_DOTFILES=false

# Only the account setup runs as root. Kasm starts as UID 1000.
ENTRYPOINT ["/opt/codeup-kasm/bin/codeup-init", "/dockerstartup/kasm_default_profile.sh", "/dockerstartup/vnc_startup.sh", "/dockerstartup/kasm_startup.sh"]
CMD ["--wait"]
