#!/usr/bin/env bash
# Compiles medleyos-bridge.exe and the test programs with MinGW.
#
# Usage: build.sh FOLDER
set -euo pipefail
source=$(dirname "$(readlink -f "$0")")
mkdir -p "$1"
compile() {
    x86_64-w64-mingw32-gcc -std=gnu11 -O2 -s -Wall -Werror -mwindows "$source/$1.c" -o "$out/$2.exe" "${@:3}"
}
out=$1
# -municode: the start of the program gets its arguments in Unicode.
compile bridge medleyos-bridge -municode -lgdi32
for test in wallpaper bar widget; do
    compile "test-$test" "test-$test" -lgdi32
done
