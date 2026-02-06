#!/bin/bash

echo "--- 📥 Fetching Results from Leonardo ---"

OUTPUT_DIR="./output"
mkdir -p "$OUTPUT_DIR"

echo "Downloading from ~/RePurposing/final_clean_assets/ ..."

# Using absolute path from $WORK
rsync -avz --exclude 'debug_mask_*.png' leonardo:/leonardo_work/IscrC_VisLLMs/agentili/RePurposing/final_clean_assets/ "$OUTPUT_DIR"

echo "--- ✅ Done ---"
echo "Results saved to: $OUTPUT_DIR"
