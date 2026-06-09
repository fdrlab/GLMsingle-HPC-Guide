#!/usr/bin/env python3
"""
Create run-specific condition-level design matrices for GLMsingle.

This is a generic template. Update the paths, subject list, task name, run list,
TR, and stimulus duration before use.

The script expects BIDS-style event files with at least:
    onset
    duration
    trial_type

If duration is missing or empty, the script fills it with STIM_DUR.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import nibabel as nib
import numpy as np
import pandas as pd
import seaborn as sns
from glmsingle.design.make_design_matrix import make_design
from numpy.linalg import matrix_rank


# ---------------------------------------------------------------------
# User settings
# ---------------------------------------------------------------------

PROJECT_ROOT = Path("/lustre/scratch/data/YOUR_WORKSPACE")
EVENTS_DIR = PROJECT_ROOT / "BIDS_data" / "derivatives" / "event_adjustments"
PREPROC_DIR = PROJECT_ROOT / "preprocessed"
GLMSINGLE_DIR = PROJECT_ROOT / "GLMsingle"

DESIGN_DIR = GLMSINGLE_DIR / "design_matrices"
PLOT_DIR = GLMSINGLE_DIR / "output" / "visualizations" / "design_matrix_checks_plots"

SUBJECTS = ["001", "002", "003"]
RUNS = ["01", "02"]

TASK = "TASK"
SPACE = "MNI152NLin2009cAsym"
RESOLUTION = "1.7"

TR = 1.9
STIM_DUR = 3.35


# ---------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------

def subject_label(subject):
    return subject if subject.startswith("sub-") else f"sub-{subject}"


def plot_design_matrix_checks(design_path, plot_dir, subject_id, run):
    design_matrix = np.load(design_path)

    if design_matrix.ndim != 2 or design_matrix.shape[0] == 0 or design_matrix.shape[1] == 0:
        raise ValueError(f"Invalid design matrix shape: {design_matrix.shape}")

    n_timepoints, n_regressors = design_matrix.shape
    rank = matrix_rank(design_matrix)

    print(f"Design matrix: {design_path}")
    print(f"Shape: {n_timepoints} time bins x {n_regressors} regressors")
    print(f"Rank: {rank} / {n_regressors}")

    if rank < n_regressors:
        print("WARNING: design matrix is not full rank.")

    plot_dir.mkdir(parents=True, exist_ok=True)

    plt.figure(figsize=(14, 6))
    plt.imshow(design_matrix, aspect="auto", cmap="gray_r", vmin=0, vmax=1)
    plt.title(f"Design matrix: {subject_id}, run-{run}")
    plt.xlabel("Regressors")
    plt.ylabel("Time bins")
    plt.colorbar(label="Regressor amplitude")
    plt.tight_layout()
    plt.savefig(plot_dir / f"{subject_id}_run-{run}_design_matrix.png", dpi=150)
    plt.close()

    if n_regressors > 1:
        corr = np.corrcoef(design_matrix.T)
        plt.figure(figsize=(9, 8))
        sns.heatmap(corr, cmap="coolwarm", center=0, cbar_kws={"label": "Correlation"})
        plt.title(f"Regressor correlation: {subject_id}, run-{run}")
        plt.tight_layout()
        plt.savefig(plot_dir / f"{subject_id}_run-{run}_regressor_correlation.png", dpi=150)
        plt.close()

    overlap = (design_matrix > 0).sum(axis=1)
    plt.figure(figsize=(10, 4))
    plt.plot(overlap)
    plt.title(f"Regressor overlap per bin: {subject_id}, run-{run}")
    plt.xlabel("Time bin")
    plt.ylabel("Number of active regressors")
    plt.tight_layout()
    plt.savefig(plot_dir / f"{subject_id}_run-{run}_regressor_overlap.png", dpi=150)
    plt.close()


# ---------------------------------------------------------------------
# Main workflow
# ---------------------------------------------------------------------

def main():
    DESIGN_DIR.mkdir(parents=True, exist_ok=True)
    PLOT_DIR.mkdir(parents=True, exist_ok=True)

    for subject in SUBJECTS:
        subject_id = subject_label(subject)

        for run in RUNS:
            events_tsv = (
                EVENTS_DIR
                / subject_id
                / "func"
                / f"{subject_id}_task-{TASK}_run-{run}_desc-timeadjusted_events.tsv"
            )

            bold_path = (
                PREPROC_DIR
                / subject_id
                / "func"
                / f"{subject_id}_task-{TASK}_run-{run}_space-{SPACE}_res-{RESOLUTION}_desc-preproc_bold.nii.gz"
            )

            if not events_tsv.exists():
                print(f"Missing events file, skipping: {events_tsv}")
                continue

            if not bold_path.exists():
                print(f"Missing BOLD file, skipping: {bold_path}")
                continue

            print(f"Processing {subject_id}, run-{run}")

            bold_img = nib.load(str(bold_path))
            n_volumes = bold_img.shape[3]

            events = pd.read_csv(events_tsv, sep="\t")

            if "duration" not in events.columns or events["duration"].isnull().all():
                events["duration"] = STIM_DUR
            else:
                events["duration"] = events["duration"].fillna(STIM_DUR)

            if "trial_type" not in events.columns:
                if "stimtype" in events.columns:
                    events["trial_type"] = events["stimtype"]
                else:
                    raise ValueError(f"No trial_type or stimtype column found in {events_tsv}")

            design_matrix = make_design(events, TR, n_volumes)

            if design_matrix.ndim != 2:
                raise ValueError(f"Expected 2D design matrix, got shape {design_matrix.shape}")

            save_path = DESIGN_DIR / f"{subject_id}_task-{TASK}_run-{run}_desc-conditionlevel_design_matrix.npy"
            np.save(save_path, design_matrix)

            plot_design_matrix_checks(save_path, PLOT_DIR, subject_id, run)

            print(f"Saved: {save_path}")


if __name__ == "__main__":
    main()
