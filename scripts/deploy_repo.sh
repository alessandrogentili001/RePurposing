#!/bin/bash
set -e

echo "--- 🚀 Syncing Repository to Leonardo ---"
echo "Target: /leonardo_work/IscrC_VisLLMs/agentili/RePurposing"

# 1. Sync Code (Using explicit absolute path on remote)
rsync -avz --exclude 'venv' --exclude '__pycache__' --exclude '.git' ./ leonardo:/leonardo_work/IscrC_VisLLMs/agentili/RePurposing/

echo "--- ✅ Sync Complete ---"
echo "Now run: ssh leonardo 'cd /leonardo_work/IscrC_VisLLMs/agentili/RePurposing && bash scripts/remote_setup.sh'"
