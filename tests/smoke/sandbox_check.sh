#!/usr/bin/env bash
# Run nsjail inside the image the way the API does and check that
# sandboxed Python has its packages and no network.
set -euo pipefail
image=$1

run_sandbox() {
  docker run --rm --cap-add SYS_ADMIN --security-opt apparmor=unconfined "$image" \
    nsjail --mode o --really_quiet --time_limit 30 --chroot / \
      --disable_clone_newuser --disable_clone_newns --iface_no_lo --disable_proc \
      --user 60001 --group 60001 --cwd /tmp \
      --env PATH=/opt/sandbox-venv/bin:/usr/local/bin:/usr/bin:/bin --env HOME=/tmp \
      -- "$@"
}

echo "packages:"
run_sandbox /opt/sandbox-venv/bin/python -c \
  'import numpy, pandas, matplotlib, openpyxl, cloudpickle, polars, pyarrow, seaborn, plotnine, scipy, statsmodels, sklearn, tabulate; from compression import zstd; print("ok")'

echo "no network:"
if run_sandbox /opt/sandbox-venv/bin/python -c \
  'import socket; socket.create_connection(("1.1.1.1", 53), timeout=3)'; then
  echo "FAIL: sandbox reached the network"; exit 1
fi
echo "ok"

echo "bash:"
run_sandbox /bin/bash -c 'echo ok'
