# Leonardo Cluster Deployment Guide

This guide explains how to deploy and run the image repurposing pipeline on the Cineca Leonardo cluster.

## 1. Prerequisites
- **VPN**: Ensure you are connected to the Cineca VPN.
- **SSH Config**: Ensure you have SSH access to `login.leonardo.cineca.it`.

## 2. Directory Structure on Cluster
The deployment script syncs the codebase to:
`/leonardo_work/IscrC_VisLLMs/agentili/RePurposing`

## 3. Workflow

### Step 1: Deploy Code
Push your local code to the cluster using the deployment script. This script also cleans the `output` directory on the remote server to ensure a fresh run.

```bash
./scripts/deploy_leonardo.sh
```

### Step 2: Check Job Status
The deployment script automatically submits a SLURM job. You can check its status via SSH:

```bash
ssh leonardo "squeue -u agentili"
```
The job is finished when it no longer appears in the list.

### Step 3: Fetch Results
Download the processed images and CSV files to your local `output` directory.
**Note**: This script uses `rsync` to fetch only the necessary files and excludes debug masks.

```bash
./scripts/fetch_results.sh
```

## 4. Configuration
- **Job Script**: `scripts/job.slurm` defines the resources (nodes, GPU, time).
- **Offline Mode**: The cluster runs in offline mode (`TRANSFORMERS_OFFLINE=1`). Models are pre-downloaded in `downloads/models`.

## 5. Troubleshooting
- **Logs**: Job logs (`*.out`, `*.err`) are saved in the project root on the cluster. `deploy_leonardo.sh` does *not* fetch them automatically, but you can `scp` them if needed or view them via SSH.
