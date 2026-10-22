# Receipt: the authors' band-pass filters

**Claim**: Document the authors' band-pass filters: in all 192 recordings the hippocampal channel and `CREF` are 70-180 Hz,
`IED` is 25-60 Hz (channels.tsv `low_cutoff`/`high_cutoff`, `SoftwareFilters`, README).

**Source**
- Computed against PR head `025face9798edbc9857ed59233ea034653b12459`; NEMAR files read at `origin/main`
  `1fa0280ccae47fc819dc294cdea02cfacaa35d18`. The sha256 of each of the 577 files read (192 `_ieeg.eeg`/`.vhdr`/`.vmrk`
  and `group/Ripple_detection/data/hippocampal_signal_for_ripple_detection.mat`) equals its SHA256E git-annex key at that
  commit.
- Upstream: Zenodo [10.5281/zenodo.3259369](https://doi.org/10.5281/zenodo.3259369) (FreeRecallSWRv1.0.0, the only
  version), zip md5 `6da005f0262e9c10b4de224a2cb6657b` (`sourcedata/zenodo-3259369/record.json`).
- Cut-offs stated by the authors in two places:
  - `filter_parameters` in `hippocampal_signal_for_ripple_detection.mat` (zip member `Ripple_detection/data/`, scrubbed
    copy in `group/`, md5 in `group/file_map.tsv`): `ripple_band` [70 180], `IED_frequency_band` [25 60], Hamming FIR of
    order 330 at 500 Hz. Printed by the script below.
  - `Ripple_detection/detect_SWR_events_in_hippocampus.m` (zip member, md5 `a8a93a8f048bdad16e79a452df4f730d`, identical
    in the original and scrubbed zip per `sourcedata/zenodo-3259369/member_md5.tsv`), lines 4-6: "(1) hippocampal
    (CA1/subiculum) ripple band (70-180 Hz) (2) common average of all iEEG cahnnels (filtered between 70-180 Hz for control
    detection) (3) hippocampal IED band (25-60 Hz)"; lines 48-50 map these to channels 1-3; lines 66-71 read
    `filter_parameters`.

**Method**
- `filter_parameters` read with `scipy.io.loadmat`.
- Each recording read with MNE `read_raw_brainvision` (the fractions do not depend on scaling); channel 2 is `CREF` and
  channel 3 is `IED` in all 192 files (asserted).
- PSD: `scipy.signal.welch` with 2 s segments (1000 samples at 500 Hz), Hann window, 50 % overlap, constant detrend, mean
  over segments. In-band fraction = sum of PSD bins with low <= f <= high divided by the sum over 0-250 Hz, with the bands
  taken from `filter_parameters`.

**Result** (script output, unedited)

| field | value |
|---|---|
| ripple_band | [ 70 180] |
| wtype | hamming |
| forder | 330 |
| Fs | 500 |
| IED_frequency_band | [25 60] |

| subject/session | files | min hippocampal (channel 1) 70-180 Hz | min CREF 70-180 Hz | min IED 25-60 Hz |
|---|---:|---:|---:|---:|
| sub-01 | 12 | 99.3% | 99.8% | 98.2% |
| sub-02 | 12 | 99.7% | 99.8% | 99.0% |
| sub-03 | 12 | 98.4% | 99.7% | 97.7% |
| sub-04 | 12 | 99.5% | 99.7% | 98.1% |
| sub-05 | 12 | 99.5% | 99.8% | 98.8% |
| sub-06 | 12 | 99.1% | 99.6% | 99.3% |
| sub-07 | 12 | 99.1% | 99.8% | 99.3% |
| sub-08 | 12 | 99.6% | 99.7% | 98.5% |
| sub-09 | 12 | 99.5% | 99.7% | 98.8% |
| sub-10 | 12 | 99.3% | 99.7% | 99.2% |
| sub-11 | 12 | 99.4% | 99.6% | 98.7% |
| sub-12 | 12 | 99.6% | 99.7% | 99.3% |
| sub-13_ses-implant1 | 12 | 99.4% | 99.6% | 99.0% |
| sub-13_ses-implant2 | 12 | 99.5% | 99.6% | 99.2% |
| sub-14 | 12 | 99.3% | 99.7% | 99.1% |
| sub-15 | 12 | 99.4% | 99.8% | 99.1% |
| all | 192 | 98.4% | 99.6% | 97.7% |
| median, all | | 99.5% | 99.8% | 99.2% |

These are the values the PR writes: `low_cutoff`/`high_cutoff` 70/180 for channel 1 and `CREF` and 25/60 for `IED` in all
192 channels.tsv (576 rows), and the README's "at least 98% and 97% of the power in-band" (minimum 98.4 % for the 70-180 Hz
channels, 97.7 % for `IED`).

**Coverage**: 192 of 192 recordings (all three channels each), plus the one `filter_parameters` file.

Reproduce: `python code/receipts/2026-10-22_band-pass-filters.py <nm000391 root>` (Python 3.12.15, MNE 1.13.2, numpy 2.5.4,
scipy 1.18.1).
