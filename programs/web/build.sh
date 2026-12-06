#!/bin/sh
# Build "Nine programs, live" as a static page that simulates the GPU in the browser.
#
#   sh programs/web/build.sh [OUT]      (default OUT: programs/web/dist)
#   python3 -m http.server -d programs/web/dist 8000
#
# The same SystemVerilog (solutions/rtl + programs/tb.sv) is turned into C++ by Verilator,
# then into WebAssembly by Emscripten. Needs: brew install verilator emscripten.
set -e
WEB=$(cd "$(dirname "$0")" && pwd); PROG=$(dirname "$WEB"); REPO=$(dirname "$PROG")
OUT=${1:-$WEB/dist}; RTL=$REPO/solutions/rtl; OBJ=$(mktemp -d)
mkdir -p "$OUT"
VI=$(verilator --getenv VERILATOR_ROOT)/include
MODS="gpu_pkg dcr dispatcher mem_controller scheduler fetcher decoder registers alu lsu pc core icache sm gpu"
# $1 = output name, $2 = JS module name, rest = Verilator switches
wasm() {
  NAME=$1; MOD=$2; shift 2; rm -rf "$OBJ"; mkdir -p "$OBJ"
  verilator --cc --main --timing -O3 -Wno-fatal -Wno-lint -Wno-style --top-module tb -GDW=32 -GAW=16 -DBEYOND "$@" -Mdir "$OBJ" \
    $(for m in $MODS; do echo "$RTL/$m.sv"; done) "$PROG/tb.sv" > /dev/null
  em++ -O3 -std=c++20 -I"$OBJ" -I"$VI" -I"$VI/vltstd" -DVM_TIMING=1 -DVL_TIME_CONTEXT '-DVM_PREFIX_INCLUDE=<Vtb.h>' -Wno-everything \
    "$OBJ"/*.cpp "$VI/verilated.cpp" "$VI/verilated_timing.cpp" "$VI/verilated_threads.cpp" "$WEB/wasm_stubs.cpp" \
    -sMODULARIZE=1 -sEXPORT_NAME=$MOD -sINVOKE_RUN=0 -sEXIT_RUNTIME=1 -sALLOW_MEMORY_GROWTH=1 -sENVIRONMENT=worker,node \
    -sEXPORTED_RUNTIME_METHODS=FS,callMain -sFORCE_FILESYSTEM=1 -o "$OUT/$NAME.js"
}
wasm gpu GPU                                                    # tiny-gpu's design
wasm gpu-beyond GPUB -DEXTENDED -GWARPS=4 -GICL=64 -GDIV=1      # + instruction cache, divergence, 4 warps
rm -rf "$OBJ"
python3 "$WEB/export.py" "$OUT" "$(verilator --version | cut -d' ' -f1-2)"
echo "Built $OUT"
