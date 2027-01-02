#!/usr/bin/env bash
# ./draw-part.sh <work folder> <part> <number of parts>: draws one part of the pictures with every core of this machine
set -euo pipefail
cd "$(dirname "$0")"
read -r a b < <(python3 -c "
import json, sys
n = round(json.load(open(sys.argv[1] + '/video.json'))['duration'] * 24)
k = int(sys.argv[3]); c = [round(n * i / k) for i in range(k + 1)]
print(c[int(sys.argv[2])], c[int(sys.argv[2]) + 1])" "$1" "$2" "$3")
echo "pictures $a to $b"
pids=()
for _ in $(seq "$(nproc)"); do THREADS=1 python3 draw.py "$1" frames "$a" "$b" > "$1/log$_.txt" 2>&1 & pids+=($!); done
ok=0; for p in "${pids[@]}"; do wait "$p" || ok=1; done
n=$(ls "$1/frames" | wc -l); echo "$n pictures drawn"
[ "$ok" = 0 ] && [ "$n" -ge $((b - a)) ] || { tail -n 25 "$1"/log*.txt; exit 1; }
