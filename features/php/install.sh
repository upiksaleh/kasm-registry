#!/bin/bash
set -eu
/opt/codeup-kasm/bin/install-packages.sh composer unzip php-cli php-curl php-gd php-intl php-mbstring \
    php-mysql php-pgsql php-sqlite3 php-xml php-zip
