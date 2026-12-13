#!/usr/bin/env bash
# aseprite_export.sh — Repeatable Aseprite CLI sprite sheet export for Godot 4
# Usage:
#   bash aseprite_export.sh <input.aseprite|input_dir> <output_dir> [--split-tags] [--sheet-type rows|horizontal|packed] [--trim]

set -euo pipefail

if [[ $# -lt 2 ]]; then
    echo "Usage: $0 <input.aseprite|input_dir> <output_dir> [--split-tags] [--sheet-type rows|horizontal|packed] [--trim]"
    exit 1
fi

INPUT="$1"
OUT_DIR="$2"
shift 2

SHEET_TYPE="horizontal"
EXTRA_FLAGS=()

while [[ $# -gt 0 ]]; do
    case "$1" in
        --split-tags)
            EXTRA_FLAGS+=("--split-tags")
            SHEET_TYPE="rows"
            shift
            ;;
        --sheet-type)
            SHEET_TYPE="$2"
            shift 2
            ;;
        --trim)
            EXTRA_FLAGS+=("--trim")
            shift
            ;;
        *)
            echo "Unknown flag: $1"
            exit 1
            ;;
    esac
done

ASEPRITE_BIN="${ASEPRITE_BIN:-aseprite}"
if ! command -v "$ASEPRITE_BIN" >/dev/null 2>&1; then
    echo "Error: '$ASEPRITE_BIN' not found in PATH. Set ASEPRITE_BIN=/path/to/aseprite"
    exit 1
fi

mkdir -p "$OUT_DIR"

export_one() {
    local src="$1"
    local base
    base="$(basename "${src%.*}")"
    local png_out="${OUT_DIR}/${base}.png"
    local json_out="${OUT_DIR}/${base}.json"
    echo "[export] $src -> $png_out ($SHEET_TYPE)"
    "$ASEPRITE_BIN" -b "$src" \
        --sheet-type "$SHEET_TYPE" \
        --sheet "$png_out" \
        --data "$json_out" \
        "${EXTRA_FLAGS[@]}"
}

if [[ -d "$INPUT" ]]; then
    shopt -s nullglob
    for f in "$INPUT"/*.aseprite "$INPUT"/*.ase; do
        export_one "$f"
    done
else
    export_one "$INPUT"
fi
