#!/bin/bash
profile <<'CHECK'
CHECKPOINT_DISABLE=1 terraform version
CHECK
