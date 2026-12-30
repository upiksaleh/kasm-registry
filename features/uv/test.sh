#!/bin/bash
profile <<'CHECK'
uv --version
uvx --version
# The Python of the system is enough to start a project.
uv init --offline --no-workspace project
cd project
uv venv --offline
[[ $(.venv/bin/python -c 'print(6 * 7)') == 42 ]]
CHECK
