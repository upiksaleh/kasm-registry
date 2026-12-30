#!/bin/bash
profile <<'CHECK'
[[ $(php -r 'echo 6 * 7;') == 42 ]]
php -r 'foreach (["curl", "gd", "intl", "mbstring", "pdo_mysql", "pdo_pgsql", "pdo_sqlite", "dom", "zip"] as $name) extension_loaded($name) || exit(1);'
composer --version --no-ansi
CHECK
