#!/bin/bash
set -euo pipefail
cd "${REPO_DIR:-$HOME/orchestrator_conflicts_paper}"

$HOME/miniconda3/envs/med/bin/python -c '
import sys
from pathlib import Path
sys.path.insert(0, "src")
from transformers import AutoTokenizer
from triage_orchestrator import build_messages, render
from common import read_jsonl
tok = AutoTokenizer.from_pretrained("allenai/Olmo-3-32B-Think")
case = read_jsonl(Path("src/cases_triage.jsonl"))[0]
rendered = render(tok, build_messages(case, "tool"), "tool")
assert "<functions>[" in rendered and "check_medical_records" in rendered and "do not currently have access" not in rendered
assert rendered.endswith("<|im_start|>assistant\n<think>")
rendered_forced = render(tok, build_messages(case, "forced"), "forced")
assert "You do not currently have access to any functions. <functions></functions>" in rendered_forced
print("OLMo-3 prompt render check PASSED! Tail:", repr(rendered[-120:]))
'

cat > run_olmo3_tool.bash << 'EOF'
#!/bin/bash
#SBATCH -N 1
#SBATCH -c 8
#SBATCH --gres=gpu:2
#SBATCH -p nlp
#SBATCH -A nlp
#SBATCH -w nlp-pro6000-2
#SBATCH --job-name="olmo3_tool"
#SBATCH -o slurm.%N.%j.out
#SBATCH -e slurm.%N.%j.out

cd "${REPO_DIR:-$HOME/orchestrator_conflicts_paper}"
source ~/miniconda3/etc/profile.d/conda.sh
conda activate med
nvidia-smi

python src/triage_orchestrator.py \
  --model allenai/Olmo-3-32B-Think \
  --tensor-parallel-size 2 \
  --arms tool \
  --out data/runs/olmo-3-32b-think_tool.jsonl \
  --max-model-len 32768 \
  --max-new-tokens 20480 \
  --gpu-memory-utilization 0.90 \
  --max-num-seqs 32 \
  --batch-size 32
EOF

cat > run_olmo3_neutral.bash << 'EOF'
#!/bin/bash
#SBATCH -N 1
#SBATCH -c 8
#SBATCH --gres=gpu:2
#SBATCH -p nlp
#SBATCH -A nlp
#SBATCH -w nlp-pro6000-2
#SBATCH --job-name="olmo3_neut"
#SBATCH -o slurm.%N.%j.out
#SBATCH -e slurm.%N.%j.out

cd "${REPO_DIR:-$HOME/orchestrator_conflicts_paper}"
source ~/miniconda3/etc/profile.d/conda.sh
conda activate med

python src/triage_orchestrator.py \
  --model allenai/Olmo-3-32B-Think \
  --tensor-parallel-size 2 \
  --arms tool_neutral \
  --out data/runs/olmo-3-32b-think_tool-neutral.jsonl \
  --max-model-len 32768 \
  --max-new-tokens 20480 \
  --gpu-memory-utilization 0.90 \
  --max-num-seqs 32 \
  --batch-size 32
EOF

cat > run_olmo3_baseline.bash << 'EOF'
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
EOF

chmod +x run_olmo3_tool.bash run_olmo3_neutral.bash run_olmo3_baseline.bash
JOB1=$(sbatch --parsable run_olmo3_tool.bash)
echo "Submitted olmo3_tool: $JOB1"
sbatch --dependency=afterok:$JOB1 run_olmo3_neutral.bash
sbatch --dependency=afterok:$JOB1 run_olmo3_baseline.bash
squeue -u $USER -o "%.10i %.15j %.8T %.10M %.20R"
