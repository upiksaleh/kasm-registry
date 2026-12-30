#!/bin/bash
profile <<'CHECK'
/opt/dbeaver/jre/bin/java -version
[[ -x $(command -v dbeaver) && -r /opt/dbeaver/dbeaver.png ]]
CHECK
