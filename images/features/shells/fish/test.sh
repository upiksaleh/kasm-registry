#!/bin/bash
profile <<'CHECK'
fish -c 'test "$USER" = kasm-user && test (id -u) = 1000'
CHECK
