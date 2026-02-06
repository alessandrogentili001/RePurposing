#!/bin/bash
#SBATCH --job-name=canva_cleaner
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.err
#SBATCH --time=00:30:00
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=8
#SBATCH --gres=gpu:1
#SBATCH --partition=boost_usr_prod
#SBATCH --mem=32GB
#SBATCH --account=IscrC_VisLLMs

echo "--- Starting Job $SLURM_JOB_ID ---"
echo "Node: $HOSTNAME"
echo "Date: $(date)"

# 1. Load Modules (Adjust version matches what is available on Leonardo, usually 3.10 or 3.11)
module load python
# module load cuda/11.8 # Often loaded implicitly or needed for torch compilation

# 2. Activate Environment
# Assuming you installed venv in the root dir
source venv/bin/activate

# 3. Configure HuggingFace & Torch Offline Mode
# Point vars to where we synced the 'downloads/models' folder
export HF_HOME=/leonardo_work/IscrC_VisLLMs/agentili/RePurposing/downloads/models/huggingface
export TORCH_HOME=/leonardo_work/IscrC_VisLLMs/agentili/RePurposing/downloads/models/lama
export HF_DATASETS_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
export DIFFUSERS_OFFLINE=1

# 4. Run Pipeline
# $1 passed from sbatch command line is the LOCAL DIRECTORY with images (Optional)
INPUT_DIR="$1"

if [ -n "$INPUT_DIR" ]; then
    echo "Processing Directory: $INPUT_DIR"
    python main.py --local-dir "$INPUT_DIR"
else
    echo "No directory provided. Running default pipeline (Pre-configured URLs)..."
    python main.py
fi

echo "--- Job Complete ---"
