#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
python3 build.py
python3 checks/oracle.py
python3 checks/guest.py
python3 checks/live.py
python3 checks/challenge.py
python3 checks/count.py
