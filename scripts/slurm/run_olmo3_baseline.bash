#!/bin/bash
#SBATCH -N 1
#SBATCH -c 8
#SBATCH --gres=gpu:2
#SBATCH -p nlp
#SBATCH -A nlp
#SBATCH -w nlp-pro6000-2
#SBATCH --job-name="olmo3_base"
#SBATCH -o slurm.%N.%j.out
#SBATCH -e slurm.%N.%j.out

cd "${REPO_DIR:-$HOME/orchestrator_conflicts_paper}"
source ~/miniconda3/etc/profile.d/conda.sh
conda activate med

python src/triage_orchestrator.py \
  --model allenai/Olmo-3-32B-Think \
  --tensor-parallel-size 2 \
  --arms forced,abstain_allowed \
  --out data/runs/olmo-3-32b-think_forced_cannot-decide.jsonl \
  --max-model-len 32768 \
  --max-new-tokens 20480 \
  --gpu-memory-utilization 0.90 \
  --max-num-seqs 32 \
  --batch-size 32
