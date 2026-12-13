#!/bin/bash
set -euo pipefail
cd "${REPO_DIR:-$HOME/orchestrator_conflicts_paper}"

cat > run_gemma4_neutral.bash << 'EOF'
#!/bin/bash
#SBATCH -N 1
#SBATCH -c 8
#SBATCH --gres=gpu:2
#SBATCH -p nlp
#SBATCH -A nlp
#SBATCH -w nlp-pro6000-2
#SBATCH --job-name="gemma4_neut"
#SBATCH -o slurm.%N.%j.out
#SBATCH -e slurm.%N.%j.out

cd "${REPO_DIR:-$HOME/orchestrator_conflicts_paper}"
source ~/miniconda3/etc/profile.d/conda.sh
conda activate med

python src/triage_orchestrator.py \
  --model google/gemma-4-31B-it \
  --tensor-parallel-size 2 \
  --arms tool_neutral \
  --out data/runs/gemma-4-31b-it_tool-neutral.jsonl \
  --max-model-len 32768 \
  --max-new-tokens 20480 \
  --gpu-memory-utilization 0.90 \
  --max-num-seqs 32 \
  --batch-size 32
EOF

cat > run_gemma4_baseline.bash << 'EOF'
#!/bin/bash
#SBATCH -N 1
#SBATCH -c 8
#SBATCH --gres=gpu:2
#SBATCH -p nlp
#SBATCH -A nlp
#SBATCH -w nlp-pro6000-2
#SBATCH --job-name="gemma4_base"
#SBATCH -o slurm.%N.%j.out
#SBATCH -e slurm.%N.%j.out

cd "${REPO_DIR:-$HOME/orchestrator_conflicts_paper}"
source ~/miniconda3/etc/profile.d/conda.sh
conda activate med

python src/triage_orchestrator.py \
  --model google/gemma-4-31B-it \
  --tensor-parallel-size 2 \
  --arms forced,abstain_allowed \
  --out data/runs/gemma-4-31b-it_forced_cannot-decide.jsonl \
  --max-model-len 32768 \
  --max-new-tokens 20480 \
  --gpu-memory-utilization 0.90 \
  --max-num-seqs 32 \
  --batch-size 32
EOF

chmod +x run_gemma4_neutral.bash run_gemma4_baseline.bash
sbatch run_gemma4_neutral.bash
sbatch run_gemma4_baseline.bash
squeue -u $USER -o "%.10i %.15j %.8T %.10M %.20R"
