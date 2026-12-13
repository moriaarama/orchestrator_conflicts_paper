#!/usr/bin/env bash
#SBATCH --job-name=triage-orchestrator
#SBATCH --output=slurm-%j.out
#SBATCH --error=slurm-%j.err
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --gres=gpu:1
#SBATCH --time=12:00:00
##SBATCH --partition=gpu          # <- remove one '#' and set your cluster's GPU partition if it needs one
##SBATCH --account=my_account     # <- same, if your cluster needs an account
#
# Submit from INSIDE the unpacked gpu_bundle folder:
#
#   sbatch run_slurm.sbatch smoke     # 3 patients, 1 sample per prompt version (about a model load + a few answers)
#   sbatch run_slurm.sbatch full      # all cases x 2 prompt versions x 3 samples (default is smoke)
#
# Follow it:   squeue -u $USER      tail -f slurm-<jobid>.out      scancel <jobid>
#
# The 27B model in bf16 needs about 55 GB of GPU memory: one 80 GB GPU is enough, otherwise use two:
#   change '--gres=gpu:1' to '--gres=gpu:2' above (run_server.sh then sets tensor-parallel to 2 on its own).
# Re-submitting 'full' after a timeout or crash is safe: finished runs are skipped.
set -uo pipefail

MODE=${1:-smoke}
cd "${SLURM_SUBMIT_DIR:-$(dirname "$0")}"

# module load cuda python        # <- uncomment / adjust if your cluster uses environment modules
# export HF_HOME=/path/with/space/hf_cache   # <- where the Qwen weights are downloaded (tens of GB)

echo "job $SLURM_JOB_ID on $(hostname) | mode: $MODE | gpus: ${SLURM_GPUS_ON_NODE:-?} | dir: $(pwd)"
bash run_server.sh "$MODE"
code=$?
echo "run_server.sh finished with exit code $code"
exit "$code"
