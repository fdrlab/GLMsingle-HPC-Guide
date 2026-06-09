#!/usr/bin/env python3
"""
Run GLMsingle for one subject.

This is a generic template. Update paths, file naming, GLMsingle options,
TR, stimulus duration, and preprocessing assumptions before use.

The template supports:
    - loading run-wise fMRIPrep BOLD data
    - applying a run-wise brain mask
    - optional temporal upsampling with pyslicetime
    - upsampling design matrices to match BOLD
    - fitting GLMsingle
    - saving GLMsingle results and beta maps
"""

import argparse
from pathlib import Path

import matplotlib
import nibabel as nib
import numpy as np
from glmsingle.glmsingle import GLM_single
from nilearn import plotting
from nilearn.image import mean_img
from scipy.interpolate import interp1d
from slicetime.main import run_slicetime


# ---------------------------------------------------------------------
# User settings
# ---------------------------------------------------------------------

PROJECT_ROOT = Path("/lustre/scratch/data/YOUR_WORKSPACE")
PREPROC_DIR = PROJECT_ROOT / "preprocessed"
DESIGN_DIR = PROJECT_ROOT / "GLMsingle" / "design_matrices"
OUTPUT_DIR = PROJECT_ROOT / "GLMsingle" / "output"

TASK = "TASK"
SPACE = "MNI152NLin2009cAsym"
RESOLUTION = "1.7"

RUNS = ["01", "02"]

ORIG_TR = 1.9
UPSAMPLING_FACTOR = 3
NEW_TR = ORIG_TR / UPSAMPLING_FACTOR
STIM_DUR = 3.35

USE_TEMPORAL_UPSAMPLING = True


# ---------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------

def subject_label(subject):
    return subject if subject.startswith("sub-") else f"sub-{subject}"


def upsample_design_matrix(design_matrix, orig_tr, new_tr, target_timepoints):
    """Linearly upsample and binarize a design matrix to match BOLD length."""

    n_orig_timepoints, n_regressors = design_matrix.shape

    original_time_axis = np.linspace(0, (n_orig_timepoints - 1) * orig_tr, n_orig_timepoints)
    new_time_axis = np.linspace(0, (target_timepoints - 1) * new_tr, target_timepoints)

    upsampled = np.zeros((target_timepoints, n_regressors), dtype=np.float32)

    for regressor_idx in range(n_regressors):
        interp_func = interp1d(
            original_time_axis,
            design_matrix[:, regressor_idx],
            kind="linear",
            fill_value="extrapolate",
        )
        upsampled[:, regressor_idx] = interp_func(new_time_axis)

    upsampled = (upsampled > 1e-6).astype(np.float32)
    return upsampled


def load_masked_bold(bold_path, mask_path):
    bold_img = nib.load(str(bold_path))
    mask_img = nib.load(str(mask_path))

    bold_data = bold_img.get_fdata(dtype=np.float32)
    mask_data = mask_img.get_fdata().astype(bool)

    if bold_data.shape[:3] != mask_data.shape:
        raise ValueError(f"Mask shape {mask_data.shape} does not match BOLD shape {bold_data.shape[:3]}")

    bold_data[~mask_data, :] = 0

    return bold_img, bold_data, mask_data


def save_betas_as_nifti(results, mask_data, affine, output_path):
    """Save typed GLMsingle betas into a 4D NIfTI file."""

    typed = results["typed"]
    betas = typed["betasmd"]

    # GLMsingle betas are commonly voxels x trials/conditions after masking.
    # This function assumes the first dimension corresponds to in-mask voxels.
    xyz = mask_data.shape
    n_betas = betas.shape[1]

    betas_4d = np.full(xyz + (n_betas,), np.nan, dtype=np.float32)
    betas_4d[mask_data, :] = betas

    img = nib.Nifti1Image(betas_4d, affine)
    img.to_filename(str(output_path))

    return output_path


# ---------------------------------------------------------------------
# Main workflow
# ---------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--subject", required=True, help="Subject ID, e.g. 001 or sub-001")
    parser.add_argument("--datatype", choices=["unsmoothed", "smoothed"], default="unsmoothed")
    parser.add_argument("--headless", action="store_true", help="Use non-interactive plotting backend")
    args = parser.parse_args()

    if args.headless:
        matplotlib.use("Agg")

    subject_id = subject_label(args.subject)
    datatype = args.datatype

    data_output_dir = OUTPUT_DIR / "data" / subject_id / datatype
    vis_output_dir = OUTPUT_DIR / "visualizations" / subject_id / datatype

    data_output_dir.mkdir(parents=True, exist_ok=True)
    vis_output_dir.mkdir(parents=True, exist_ok=True)

    if datatype == "smoothed":
        bold_subdir = "smoothed"
        bold_desc = "smoothed"
    else:
        bold_subdir = "func"
        bold_desc = "preproc"

    bold_runs = []
    design_runs = []
    reference_affine = None
    reference_mask = None

    for run in RUNS:
        bold_path = (
            PREPROC_DIR
            / subject_id
            / bold_subdir
            / f"{subject_id}_task-{TASK}_run-{run}_space-{SPACE}_res-{RESOLUTION}_desc-{bold_desc}_bold.nii.gz"
        )

        mask_path = (
            PREPROC_DIR
            / subject_id
            / "func"
            / f"{subject_id}_task-{TASK}_run-{run}_space-{SPACE}_res-{RESOLUTION}_desc-brain_mask.nii.gz"
        )

        design_path = (
            DESIGN_DIR
            / f"{subject_id}_task-{TASK}_run-{run}_desc-conditionlevel_design_matrix.npy"
        )

        if not bold_path.exists():
            raise FileNotFoundError(bold_path)
        if not mask_path.exists():
            raise FileNotFoundError(mask_path)
        if not design_path.exists():
            raise FileNotFoundError(design_path)

        bold_img, bold_data, mask_data = load_masked_bold(bold_path, mask_path)

        if reference_affine is None:
            reference_affine = bold_img.affine
        if reference_mask is None:
            reference_mask = mask_data

        if USE_TEMPORAL_UPSAMPLING:
            masked_path = data_output_dir / f"{subject_id}_run-{run}_masked_bold.nii.gz"
            upsampled_bold_path = data_output_dir / f"{subject_id}_run-{run}_masked_bold_upsampled.nii.gz"

            nib.Nifti1Image(bold_data, bold_img.affine, bold_img.header).to_filename(str(masked_path))

            run_slicetime(
                inpath=str(masked_path),
                outpath=str(upsampled_bold_path),
                slicetimes=None,
                tr_old=ORIG_TR,
                tr_new=NEW_TR,
                time_dim=2,
                offset=0,
            )

            bold_data = nib.load(str(upsampled_bold_path)).get_fdata(dtype=np.float32)
            tr_for_glmsingle = NEW_TR
        else:
            tr_for_glmsingle = ORIG_TR

        design_matrix = np.load(design_path)

        if USE_TEMPORAL_UPSAMPLING:
            target_timepoints = bold_data.shape[3]
            design_matrix = upsample_design_matrix(design_matrix, ORIG_TR, NEW_TR, target_timepoints)

        if design_matrix.shape[0] != bold_data.shape[3]:
            raise ValueError(
                f"Run {run}: design matrix has {design_matrix.shape[0]} timepoints, "
                f"but BOLD has {bold_data.shape[3]}."
            )

        bold_runs.append(bold_data)
        design_runs.append(design_matrix)

    opt = {
        "wantlibrary": 1,
        "wantglmdenoise": 1,
        "wantfracridge": 1,
        "wantfileoutputs": [0, 0, 0, 0],
        "wantmemoryoutputs": [0, 0, 0, 1],
        "maxpolydeg": 2,
        "n_pcs": 5,
        "n_jobs": 4,
        "chunklen": 10000,
    }

    print(f"Running GLMsingle for {subject_id}, datatype={datatype}")
    glmsingle_obj = GLM_single(opt)

    results = glmsingle_obj.fit(
        design_runs,
        bold_runs,
        stimdur=STIM_DUR,
        tr=tr_for_glmsingle,
    )

    results_path = data_output_dir / f"{subject_id}_{datatype}_glmsingle_results.npy"
    np.save(results_path, results)

    betas_path = data_output_dir / f"{subject_id}_{datatype}_betas.nii.gz"
    save_betas_as_nifti(results, reference_mask, reference_affine, betas_path)

    mean_beta_img = mean_img(str(betas_path))
    plotting.plot_glass_brain(
        mean_beta_img,
        title=f"{subject_id} mean GLMsingle betas ({datatype})",
        output_file=str(vis_output_dir / f"{subject_id}_{datatype}_mean_betas_glass_brain.png"),
    )

    print(f"Saved results: {results_path}")
    print(f"Saved betas: {betas_path}")


if __name__ == "__main__":
    main()
