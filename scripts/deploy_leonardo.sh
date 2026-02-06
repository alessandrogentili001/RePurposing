#!/bin/bash
set -e

echo "--- 🚀 Deploying to Leonardo ---"

# 0. Check SSH Connection & Auto-Fix
check_ssh() {
    ssh -q -o BatchMode=yes -o ConnectTimeout=5 leonardo exit
}

if ! check_ssh; then
    echo "⚠️  SSH Connection failed. Initializing authentication..."
    
    # 1. Start SSH Agent if missing
    if [ -z "$SSH_AUTH_SOCK" ]; then
        echo "   🔧 Starting ssh-agent..."
        eval "$(ssh-agent -s)"
    fi

    # 2. Run step login (Interactive)
    echo "   🔑 Please enter your password/OTP for Leonardo:"
    if step ssh login agentili@login.leonardo.cineca.it; then
        echo "   ✅ Authentication success."
    else
        echo "   ❌ Authentication failed."
        exit 1
    fi

    # 3. Verify again
    if ! check_ssh; then
         echo "   ❌ Still cannot connect to Leonardo after login. Check your VPN or Network."
         exit 1
    fi
fi

# 1. Sync Code
echo "Step 1: Syncing code (including local downloads)..."
# Uses absolute path on remote (Hardcoded from $WORK)
rsync -avz --exclude 'venv' --exclude '__pycache__' --exclude '.git' ./ leonardo:/leonardo_work/IscrC_VisLLMs/agentili/RePurposing/

# 2. Download Images (SKIPPED - Done Locally)
echo "Step 2: Remote Download Skipped (Using uploaded images)..."
# ssh leonardo "cd RePurposing && source venv/bin/activate && python main.py --download-only"

# 2.5 Clean Previous Results (Optional but recommended to avoid confusion)
echo "Step 2.5: Cleaning remote output directory..."
ssh leonardo "rm -rf /leonardo_work/IscrC_VisLLMs/agentili/RePurposing/final_clean_assets/*"

# 3. Submit Job
echo "Step 3: Submitting Batch Job..."
JOB_MSG=$(ssh leonardo "cd /leonardo_work/IscrC_VisLLMs/agentili/RePurposing && sbatch scripts/job.slurm")
echo "$JOB_MSG"

echo "--- ✅ Job Submitted! ---"
echo "To check status: ssh leonardo 'squeue -u \$USER'"
echo "When the job completes (check 'ST' column is empty), run: ./scripts/fetch_results.sh"
