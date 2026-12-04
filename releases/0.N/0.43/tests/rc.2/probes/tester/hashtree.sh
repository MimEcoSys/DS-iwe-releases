#!/bin/bash
# usage: hashtree.sh <dir> — sha1 of every regular file and link target under <dir> (excluding .git object stores), sorted
cd "$1" || exit 1
find . \( -path '*/.git/objects' -o -path '*/.git/logs' \) -prune -o -type f -print0 | xargs -0 shasum 2>/dev/null | awk '{print $2" "$1}' | sort
find . -type l -exec sh -c 'printf "%s -> %s\n" "$1" "$(readlink "$1")"' _ {} \; | sort
