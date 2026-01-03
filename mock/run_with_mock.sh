#!/usr/bin/env bash
# 帮助程序，用于在PYTHONPATH上运行带有experiments/mock的Python命令
ROOT="$(cd "$(dirname "$0")" && pwd)"
export PYTHONPATH="$ROOT:$PYTHONPATH"
if [ "$#" -eq 0 ]; then
  echo "Usage: $0 <python-script> [args...]"
  exit 1
fi
python3 "$@"


