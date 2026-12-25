#!/bin/bash
profile <<'CHECK'
kubectl version --client=true
CHECK
