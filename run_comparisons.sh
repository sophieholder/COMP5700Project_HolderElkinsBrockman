#!/bin/bash

set -euo pipefail

export PYTORCH_ENABLE_MPS_FALLBACK=1

mkdir -p outputs/final_comparisons

run_comparison() {
    local first="$1"
    local second="$2"
    local name="${first}_${second}"

    echo ""
    echo "========================================"
    echo "Starting comparison: $first vs. $second"
    echo "Started: $(date)"
    echo "========================================"

    mkdir -p "outputs/final_comparisons/$name"

    python -u main.py \
        "input/docker-cis-$first.pdf" \
        "input/docker-cis-$second.pdf" \
        dockerfiles.zip \
        --output-dir "outputs/final_comparisons/$name" \
        2>&1 | tee "outputs/final_comparisons/$name/run.log"

    echo "Finished: $(date)"
}

run_comparison v0 v1
run_comparison v0 v2
run_comparison v1 v2
run_comparison v1 v1
run_comparison v2 v2

echo ""
echo "ALL FIVE COMPARISONS COMPLETED"