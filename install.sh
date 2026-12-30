#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
cd "$(dirname "$0")"
prefix=${PREFIX:-"$HOME/.local"}
case "$prefix" in /*) ;; *) echo "Use an absolute PREFIX" >&2; exit 2;; esac
bin="$prefix/bin/wayprism"
docs="$prefix/share/doc/wayprism"
python3 -I ./wayprism --version
for path in "$bin" "$docs/LICENSE" "$docs/NOTICE"; do
    if [ -e "$path" ] || [ -L "$path" ]; then
        echo "Already exists: $path. Choose another PREFIX or remove the old copy first." >&2
        exit 1
    fi
done
mkdir -p "$prefix/bin" "$docs"
set -C
cat LICENSE > "$docs/LICENSE"
cat NOTICE > "$docs/NOTICE"
cat wayprism > "$bin"
chmod 755 "$bin"
printf 'Installed %s\n' "$bin"
