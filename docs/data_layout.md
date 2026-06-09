# Expected Data Layout

A typical GLMsingle workflow assumes preprocessed BOLD files, event files, masks, and design matrices.

```text
/lustre/scratch/data/[USER]_hpc-[WORKSPACE]/
├── BIDS_data/
│   └── derivatives/
│       └── event_adjustments/
│           └── sub-[ID]/
│               └── func/
│                   ├── sub-[ID]_task-[TASK]_run-01_desc-timeadjusted_events.tsv
│                   └── sub-[ID]_task-[TASK]_run-02_desc-timeadjusted_events.tsv
│
├── preprocessed/
│   └── sub-[ID]/
│       ├── func/
│       │   ├── sub-[ID]_task-[TASK]_run-01_space-[SPACE]_desc-preproc_bold.nii.gz
│       │   ├── sub-[ID]_task-[TASK]_run-01_space-[SPACE]_desc-brain_mask.nii.gz
│       │   ├── sub-[ID]_task-[TASK]_run-02_space-[SPACE]_desc-preproc_bold.nii.gz
│       │   └── sub-[ID]_task-[TASK]_run-02_space-[SPACE]_desc-brain_mask.nii.gz
│       └── smoothed/
│           ├── sub-[ID]_task-[TASK]_run-01_space-[SPACE]_desc-smoothed_bold.nii.gz
│           └── sub-[ID]_task-[TASK]_run-02_space-[SPACE]_desc-smoothed_bold.nii.gz
│
└── GLMsingle/
    ├── design_matrices/
    │   └── sub-[ID]_run-01_design_matrix.npy
    │   └── sub-[ID]_run-02_design_matrix.npy
    └── output/
        ├── data/
        └── visualizations/
```
