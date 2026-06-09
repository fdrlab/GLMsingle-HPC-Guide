# Installation Notes

Create the environment using:

```bash
conda env create -f environment.yml
conda activate glmsingle_env
```

Manual installation:

```bash
module load Miniforge3
conda create -n glmsingle_env python=3.10 -c conda-forge
conda activate glmsingle_env

pip install --upgrade pip setuptools wheel
pip install numpy scipy matplotlib nibabel nilearn joblib pandas seaborn
pip install git+https://github.com/cvnlab/GLMsingle.git
pip install git+https://github.com/Charestlab/pyslicetime.git
```

Test:

```bash
python -c "from glmsingle.glmsingle import GLM_single; from slicetime.main import run_slicetime; import nilearn; import nibabel; print('All imports successful')"
```

Inside a SLURM job, activate the environment explicitly:

```bash
source /opt/software/easybuild-INTEL/software/Miniforge3/24.1.2-0/etc/profile.d/conda.sh
conda activate glmsingle_env
```

Adjust this path for the local HPC installation.
