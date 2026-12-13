#!/bin/bash

#SBATCH -N 1 # number of minimum nodes
#SBATCH -c 3 # number of cores
#SBATCH --gres=gpu:1 # Request 1 gpu
#SBATCH -p nlp
#SBATCH -A nlp
#SBATCH -w nlp-pro6000-2 # needs driver >=580 (torch cu130) and >54GB for Qwen3.8-27B bf16; nlp-l40-1 has driver 535
#SBATCH --job-name="medProj"
#SBATCH -o slurm.%N.%j.out # stdout goes here
#SBATCH -e slurm.%N.%j.out # stderr goes here
source ~/miniconda3/etc/profile.d/conda.sh
conda activate med
nvidia-smi

python src/triage_orchestrator.py "$@"