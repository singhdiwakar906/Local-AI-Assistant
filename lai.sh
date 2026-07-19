#!/usr/bin/env bash
# Determine the directory where this script resides dynamically
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "${SCRIPT_DIR}/lai.py" "$@"
