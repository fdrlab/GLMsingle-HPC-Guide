# GLMsingle Installation and HPC Usage Guide

This repository documents how to install and run GLMsingle for fMRI single-trial beta estimation on an HPC system.

It is intended as a practical installation and workflow guide with reusable code templates. The scripts included here are deliberately generic templates. For project-specific GLMsingle, RSA, and TFCE code, see the "Biomotion" repository.

---

## Purpose

GLMsingle is a framework for estimating reliable single-trial fMRI responses. This guide describes how to:

- create a Python/Conda environment for GLMsingle
- install GLMsingle and `pyslicetime`
- verify that the installation works
- organize fMRI inputs for GLMsingle
- create run-specific condition-level design matrices
- temporally upsample BOLD data and design matrices
- run GLMsingle from a SLURM job on an HPC cluster
- patch `pyslicetime/main.py` when robust output-length handling is needed

---

## Installation

### 1. Load Miniforge or Conda

Access Marvin via: ssh [USERNAME]_hpc@marvin.hpc.uni-bonn.de

On Marvin HPC, load Miniforge first (always):

```bash
module load Miniforge3
```

If this is the first time using Conda in your shell:

```bash
conda init
source ~/.bashrc
```

### 2. Create the environment

```bash
conda env create -f environment.yml
conda activate glmsingle_env
```

Alternatively, install manually:

```bash
conda create -n glmsingle_env python=3.10 -c conda-forge
conda activate glmsingle_env
pip install --upgrade pip setuptools wheel
pip install numpy scipy matplotlib nibabel nilearn joblib pandas seaborn
git clone https://github.com/cvnlab/GLMsingle.git
cd GLMsingle
pip install .
```

Then:

```bash
git clone https://github.com/Charestlab/pyslicetime
cd pyslicetime
pip install .
```

---

## Test the Installation

```bash
python -c "from glmsingle.glmsingle import GLM_single; from slicetime.main import run_slicetime; import nilearn; import nibabel; import numpy; print('All imports successful')"
```

---

## Expected Input Files

For each subject and run, the GLMsingle workflow generally requires:

- a 4D preprocessed BOLD NIfTI file (`.nii.gz`)
- a brain mask for the run
- an events file (`.tsv`) containing onset, duration, and trial-type information
- a design matrix generated from the events file

A typical directory layout is described in `docs/data_layout.md`.

---

## GLMsingle Workflow Summary

The usual workflow is:

1. Convert raw DICOM data to BIDS.
2. Preprocess fMRI data (e.g., using fMRIPrep).
3. Prepare event files and confirm dummy-scan handling.
4. Generate condition-level design matrices.
5. Temporally upsample BOLD data and design matrices if needed.
6. Run GLMsingle.
7. Save single-trial beta estimates and quality-control outputs.
8. Use beta estimates for downstream analyses such as RSA.

GLMsingle does not require manually creating one design-matrix column per trial from the beginning. A condition-level design matrix can be passed to GLMsingle, which then estimates single-trial responses internally.

---

## Code Templates

This repository includes two generic templates:

```text
scripts/make_design_matrix_template.py
scripts/glmsingle_analysis_template.py
```

The design-matrix template creates condition-level design matrices from BIDS-style event files. The GLMsingle template loads preprocessed BOLD data, applies a brain mask, optionally upsamples BOLD data and design matrices, runs GLMsingle, and saves the main outputs.

Before running these scripts, update the path variables, subject list, task name, run list, TR, stimulus duration, and filenames so that they match your own project.

---

## `pyslicetime` Patch

The original project ("Biomotion" repo) used `pyslicetime` to temporally upsample BOLD data. Here, a local patch was applied to make the output time dimension robustly match the actual interpolated data length.

A detailed explanation is provided in:

```text
docs/slicetime_patch.md
```

A patched template file is provided in:

```text
patches/main.py
```

Use this patch only if your analysis requires the same behavior. Otherwise, prefer the standard package installation.

---

## Running on SLURM

A template SLURM job script is provided in:

```text
scripts/glmsingle_template.slurm
```

Before using it, update:

- account name
- partition
- email address
- workspace path
- subject list
- script name
- requested memory/time

Submit with:

```bash
module load Miniforge3
conda activate glmsingle_env
cd lustre/scratch/data/[USER]_hpc-[WORKSPACE]/GLMsingle
sbatch glmsingle_template.slurm
```

---


## Relation to the Biomotion Repository

This repository is only a general installation and usage guide.

The current project-specific code for the Biomotion lorazepam analysis, including updated GLMsingle branches, design-matrix handling, RSA, reliability assessment, and TFCE inference, is maintained in the Biomotion repository.

