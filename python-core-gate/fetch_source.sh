#!/usr/bin/env bash
set -euo pipefail
[[ $# == 2 ]]
pin="$1"
work="$2"
mkdir -p "$work"
version=3.11.7
sha=11e06f2ffe1f66888cb5b4e9f607de815294d6863a77eda6ec6d7c724ef158df9f51881f4a956d4a6fa973c2fb6fd031d495e3496e9b0bb53793fb1cc8434c63
grep -Fxq 'VERSION=3.11.7' "$pin"
grep -Fxq "SHA512=$sha" "$pin"
archive="$work/Python-$version.tar.xz"
if [[ ! -f "$archive" ]]; then
  curl --fail --location --retry 3 --silent --show-error "https://www.python.org/ftp/python/$version/Python-$version.tar.xz" -o "$archive.part"
  printf '%s  %s\n' "$sha" "$archive.part" | sha512sum -c -
  mv "$archive.part" "$archive"
fi
printf '%s  %s\n' "$sha" "$archive" | sha512sum -c -
[[ ! -e "$work/Python-$version" ]]
tar -xJf "$archive" -C "$work"
