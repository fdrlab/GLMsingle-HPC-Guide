#!/bin/bash
#SBATCH --job-name=glmsingle
#SBATCH --output=glmsingle_output_%A_%a.txt
#SBATCH --error=glmsingle_error_%A_%a.txt
#SBATCH --time=2-00:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --nodes=1
#SBATCH --array=1-10
#SBATCH --partition=intelsr_long
#SBATCH --account=YOUR_ACCOUNT
#SBATCH --mail-type=END,FAIL,TIME_LIMIT
#SBATCH --mail-user=YOUR_EMAIL
#SBATCH --chdir=/lustre/scratch/data/YOUR_WORKSPACE/GLMsingle

set -euo pipefail

source /opt/software/easybuild-INTEL/software/Miniforge3/24.1.2-0/etc/profile.d/conda.sh
conda activate glmsingle_env

echo "Running on: $(hostname)"
echo "Date: $(date)"
echo "SLURM Job ID: ${SLURM_JOB_ID}"
echo "SLURM Task ID: ${SLURM_ARRAY_TASK_ID}"
echo "Conda Env: ${CONDA_DEFAULT_ENV}"
which python

python -c "from glmsingle.glmsingle import GLM_single; from slicetime.main import run_slicetime; print('GLMsingle and slicetime imports OK')"

SUBJECTS=(
  "sub-001"
  "sub-002"
  "sub-003"
  "sub-004"
  "sub-005"
  "sub-006"
  "sub-007"
  "sub-008"
  "sub-009"
  "sub-010"
)

if (( SLURM_ARRAY_TASK_ID < 1 || SLURM_ARRAY_TASK_ID > ${#SUBJECTS[@]} )); then
  echo "SLURM_ARRAY_TASK_ID ${SLURM_ARRAY_TASK_ID} out of range."
  exit 1
fi

SUBJECT_ID="${SUBJECTS[$((SLURM_ARRAY_TASK_ID - 1))]}"

echo "Processing subject: ${SUBJECT_ID}"

srun python scripts/run_glmsingle_template.py --subject "${SUBJECT_ID}" --datatype unsmoothed --headless
