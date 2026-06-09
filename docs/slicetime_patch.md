# Updating `pyslicetime/main.py`

This document describes the local `pyslicetime` patch.

## Why patch `pyslicetime`?

In the "Biomotion" workflow, `pyslicetime` was used for temporal upsampling of 4D BOLD data. The default behavior could create small mismatches between the expected number of output time points and the actual number of interpolated time points. This matters because GLMsingle requires the BOLD data and design matrix for each run to have exactly matching temporal dimensions.

The patch makes the output length robust by determining the actual new time dimension from the first interpolated slice and then forcing all later slices to match that length. If later slices differ slightly, they are truncated or padded.

## When should this patch be used?

Use this patch only when your workflow depends on `pyslicetime` upsampling and you observe length mismatches between the upsampled BOLD data and the upsampled design matrix.

If the standard `pyslicetime` installation works correctly for your data, no patch is needed.

## Where is the patched file?

A patched version is provided here:

```text
patches/main.py
```

## How to apply the patch

First, activate the GLMsingle environment:

```bash
module load Miniforge3
conda activate glmsingle_env
```

Find the installed `slicetime` package location:

```bash
python -c "import slicetime, os; print(os.path.dirname(slicetime.__file__))"
```

This will print a path such as:

```text
/home/[USER]/.conda/envs/glmsingle_env/lib/python3.10/site-packages/slicetime
```

Then copy the patched file into that folder:

```bash
cp patches/main.py /home/[USER]/.conda/envs/glmsingle_env/lib/python3.10/site-packages/slicetime/main.py
```

Replace the path above with the path printed by Python.

Remove cached bytecode:

```bash
rm -rf /home/[USER]/.conda/envs/glmsingle_env/lib/python3.10/site-packages/slicetime/__pycache__
```

Test the function:

```bash
python -c "from slicetime.main import run_slicetime; print(run_slicetime)"
```

## Important warning

Do not run `pip install pyslicetime --force-reinstall` after manually patching `main.py`, because reinstalling the package may overwrite the patched file. If you reinstall, apply the patch again afterward.

## Main behavioral change

The patched function dynamically allocates the output array after the first slice has been interpolated:

```python
actual_new_n_times = new_slice_ts.shape[time_dim]
epi_data_corr = np.zeros((x, y, z, actual_new_n_times))
```

It then enforces this same time dimension for all slices by truncating or padding when necessary.
