# Workflow Overview

## 1. Preprocessing

Preprocess fMRI data using a tool such as fMRIPrep. The resulting BOLD files and brain masks are the primary GLMsingle inputs.

## 2. Event timing and design matrices

Prepare event files with onsets, durations, and trial labels. Confirm whether dummy scans were removed, flagged, or already accounted for in the event timing (adjust timing accordingly).

Generate run-specific condition-level design matrices from these event files. GLMsingle does not require the user to manually create one regressor per individual trial at the beginning of the workflow. A condition-level design matrix can be passed to GLMsingle, which then estimates single-trial responses internally.

## 3. Temporal upsampling

If stimulus onsets are not well aligned with the TR grid, the BOLD time series and design matrices can be temporally upsampled before fitting GLMsingle. This can be done using `pyslicetime`.

## 4. GLMsingle fitting

Run GLMsingle with the desired configuration, typically including HRF library fitting, GLMdenoise, and fractional ridge regression. If external nuisance regressors are used, consider whether GLMdenoise should remain enabled.

## 5. Output handling

Important outputs include single-trial beta estimates, R² maps, HRF index maps, fractional ridge values, and QC visualizations.
