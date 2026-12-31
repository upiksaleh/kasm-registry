#!/bin/bash
set -eu
/opt/codeup-kasm/bin/install-packages.sh libreoffice-calc libreoffice-gtk3 libreoffice-impress libreoffice-writer
# Kasm sets LD_LIBRARY_PATH for the whole desktop, and LibreOffice does not find its own libraries with it.
for name in libreoffice soffice; do
    printf '%s\n' '#!/bin/bash' "exec env -u LD_LIBRARY_PATH /usr/bin/$name \"\$@\"" > "/usr/local/bin/$name"
    chmod 0755 "/usr/local/bin/$name"
done
