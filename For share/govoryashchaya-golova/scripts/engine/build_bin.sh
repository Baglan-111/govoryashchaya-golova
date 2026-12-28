#!/bin/zsh
# build_bin.sh: собрать из src/*.swift программы Apple Vision в bin/ (нужны Xcode Command Line Tools, macOS 12+, Apple Silicon).
# face_eyes_mid — центр лица и глаза по кадрам; face_mouth — плюс открытость рта; person_mask — маска человека по кадрам.
set -e
D=${0:a:h}; mkdir -p $D/bin
for f in face_eyes_mid face_mouth person_mask; do
  swiftc -O -target arm64-apple-macos12.0 $D/src/$f.swift -o $D/bin/$f
  echo "ok bin/$f"
done
