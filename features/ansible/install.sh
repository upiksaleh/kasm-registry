#!/bin/bash
# Ansible comes from PyPI, as its maker recommends. The packages of Ubuntu and Debian are years behind. It gets a Python
# environment of its own, because the images have no pip. See requirements.in to update the versions.
set -eu
# The images lack the package that adds pip to an environment, so unpack pip there.
pip=pip-26.3.1-py3-none-any.whl
curl -fsSL --retry 3 --connect-timeout 10 \
    "https://files.pythonhosted.org/packages/81/58/267b69da183283de67d6f1567dca30b7725f556a5a96451a096e426097e4/$pip" -o "$pip"
echo "5a08f47025d7d2502ca1434017098ba9ad26ab253cbfde8065aa4accc0d22afb  $pip" | sha256sum -c -
python3 -I -m venv --clear --without-pip /opt/ansible
python=/opt/ansible/bin/python
packages=$("$python" -I -c 'import sysconfig; print(sysconfig.get_path("purelib"))')
"$python" -I -m zipfile -e "$pip" "$packages"
# Compiling all collections would take longer than the installation. Ansible starts faster with its own files compiled.
"$python" -I -m pip install --no-cache-dir --no-compile --only-binary :all: --require-hashes -r "$(dirname "$0")/requirements.txt"
"$python" -I -m compileall -q -j 0 "$packages"/{ansible,cryptography,jinja2,yaml}
ln -sf /opt/ansible/bin/ansible* /usr/local/bin/
