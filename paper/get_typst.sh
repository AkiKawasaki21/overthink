#!/bin/bash
# Downloads Typst from its official GitHub page into this folder and checks the checksum that
# GitHub publishes for it. Nothing is installed outside this folder. Usage: paper/get_typst.sh
set -euo pipefail
cd "$(dirname "$0")/.."

VERSION="v0.15.1"
NAME="typst-aarch64-apple-darwin"
SHA256="48f62ed034aa3a7978309579ac6ca00045e2ef0da73114e8af27cfd8e74dc05a"
URL="https://github.com/typst/typst/releases/download/$VERSION/$NAME.tar.xz"
FOLDER=".cache/typst/$VERSION"

if [ ! -x "$FOLDER/typst" ]; then
  mkdir -p "$FOLDER/download"
  curl -sSfL -o "$FOLDER/download/$NAME.tar.xz" "$URL"
  echo "$SHA256  $FOLDER/download/$NAME.tar.xz" | shasum -a 256 -c -
  tar -xJf "$FOLDER/download/$NAME.tar.xz" -C "$FOLDER/download"
  mv "$FOLDER/download/$NAME/typst" "$FOLDER/typst"
fi
"$FOLDER/typst" --version
