#!/bin/bash
profile <<'CHECK'
[[ $(sqlite3 :memory: 'select 6 * 7') == 42 ]]
psql --version
pg_dump --version
mariadb --version
mysql --version
redis-cli --version
CHECK
