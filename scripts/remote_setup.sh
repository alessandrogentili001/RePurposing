#!/bin/bash
# This script is intended to be run ON the Leonardo cluster

echo "--- 🛠️  Setting up Environment on Leonardo ---"
cd /leonardo_work/IscrC_VisLLMs/agentili/RePurposing || exit

# 1. Load Python Module
echo "Loading python..."
module load python

# 2. Setup/Activate Virtual Environment
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python -m venv venv
fi

echo "Activating venv..."
source venv/bin/activate

# 3. Install Dependencies
echo "Installing requirements..."
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

# 4. Download Models (Includes LaMa & SDXL)
echo "Downloading Models..."
python scripts/download_models.py

echo "--- ✅ Setup & Download Complete ---"
echo "You can now submit your job: sbatch scripts/job.slurm"
