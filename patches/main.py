import nibabel as nib
import numpy as np
from scipy.stats import rankdata
from slicetime.tseriesinterp import tseriesinterp


def run_slicetime(inpath, outpath, slicetimes=None, tr_old=2, tr_new=1, time_dim=2, offset=0):
    """
    Temporally upsample a 4D EPI time series using pyslicetime.

    This patched version dynamically determines the actual output time dimension
    from the first interpolated slice. It then forces all subsequent slices to
    match that same length by truncating or padding when needed.

    Parameters
    ----------
    inpath : str
        Path to input 4D NIfTI file.
    outpath : str
        Path where the upsampled NIfTI file should be saved.
    slicetimes : array-like or None
        Slice timing values. If None, a default descending order is generated.
    tr_old : float
        Original repetition time in seconds.
    tr_new : float
        New repetition time in seconds after temporal upsampling.
    time_dim : int
        Time dimension expected by tseriesinterp for each 2D slice time series.
        For arrays shaped as (x, y, time), this should be 2.
    offset : float
        Temporal offset passed to tseriesinterp.
    """

    data_pointer = nib.load(inpath)
    data = data_pointer.get_fdata()

    x, y, z, n_times = data.shape

    upscale = tr_old / tr_new
    new_n_times_header = int(np.ceil(n_times * upscale))

    epi_data_corr = None

    if slicetimes is None:
        slicetimes = np.flip(np.arange(0, tr_old, tr_old / z))

    sliceorder = rankdata(slicetimes, method="dense")
    numsamples = None

    for slice_i in range(z):
        this_slice_ts = data[:, :, slice_i, :]
        this_slice_order = sliceorder[slice_i]
        max_slice = np.max(sliceorder)

        fakeout = -(((1 - this_slice_order) / max_slice) * tr_old) - offset

        new_slice_ts = tseriesinterp(
            this_slice_ts,
            tr_old,
            tr_new,
            time_dim,
            numsamples,
            fakeout,
            wantreplicate=True,
            interpmethod="pchip",
        )

        if epi_data_corr is None:
            actual_new_n_times = new_slice_ts.shape[time_dim]
            epi_data_corr = np.zeros((x, y, z, actual_new_n_times), dtype=new_slice_ts.dtype)
            new_n_times_header = actual_new_n_times
            print(f"slicetime: determined actual new time dimension from first slice: {actual_new_n_times}")

        if new_slice_ts.shape[time_dim] != actual_new_n_times:
            current_slice_len = new_slice_ts.shape[time_dim]

            if current_slice_len > actual_new_n_times:
                print(f"slicetime: truncating slice {slice_i} from {current_slice_len} to {actual_new_n_times}")
                new_slice_ts = np.take(new_slice_ts, range(actual_new_n_times), axis=time_dim)

            elif current_slice_len < actual_new_n_times:
                print(f"slicetime: padding slice {slice_i} from {current_slice_len} to {actual_new_n_times}")
                pad_shape = list(new_slice_ts.shape)
                pad_shape[time_dim] = actual_new_n_times - current_slice_len
                padding = np.zeros(pad_shape, dtype=new_slice_ts.dtype)
                new_slice_ts = np.concatenate((new_slice_ts, padding), axis=time_dim)

        epi_data_corr[:, :, slice_i, :] = new_slice_ts

    hdr = data_pointer.header.copy()
    hdr["pixdim"][4] = tr_new
    hdr["dim"][4] = new_n_times_header

    corr_img = nib.Nifti1Image(epi_data_corr, data_pointer.affine, hdr)
    nib.save(corr_img, outpath)
