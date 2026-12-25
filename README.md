# Data related to the article: Y. Norman et al., Science 365, eaax1030 (2019)

The original source files (sourcedata/) are not part of this NEMAR copy: they were removed on 2026-12-25. Statements below about sourcedata/ describe earlier versions.

## What this dataset is

BIDS (derivative) iEEG dataset: Data related to the article: Y. Norman et al., Science 365, eaax1030 (2019). This deposit contains 15 participants (`sub-01`..`sub-15`), 2 explicit session labels (`ses-implant1` and `ses-implant2` on `sub-13`, 16 implantations total), and 375 total recording and derivative objects (192 BrainVision `.vhdr` iEEG recordings at 500 Hz with 3 channels each, plus 183 MATLAB `.mat` ripple, recall, stimulus-list, and group analysis files); task(s): counting, faces, places, rest, restbaseline, stimuli. Source record: https://zenodo.org/records/3259369.
This is a **processed-data (derivative) dataset**. It repackages the data and analysis release of Norman Y, Yeagle EM, Khuvis S, Harel M, Mehta AD, Malach R. Hippocampal sharp-wave ripples linked to visual episodic recollection in humans. Science 365(6454):eaax1030 (2019). doi:10.1126/science.aax1030
(Zenodo [10.5281/zenodo.3259369](https://doi.org/10.5281/zenodo.3259369), version FreeRecallSWRv1.0.0, CC-BY-4.0).
**Raw recordings are not part of this release**: the release holds the authors' preprocessed hippocampal signals
(three channels per patient), ripple times, recall-event tables and group-level results, not the full intracranial recordings.

## Study (from the article and its Supplementary Materials)
15 patients with intracranial electrodes (Northwell Health / Feinstein Institutes) viewed photographs of famous faces and
places and then freely recalled them aloud. Hippocampal sharp-wave ripples were detected in a CA1/subicular recording site
(SM Fig. S1); ripple rate, ripple-triggered cortical activity and multivariate patterns of visual cortex were related to
viewing and recall. Patient 13 had two implantations; the experiment was run twice and the results were collapsed
(Table S1 note). Ages, sex, language and electrode counts per patient are in `participants.tsv` (Table S1).

## Layout
- `sub-XX/ieeg/sub-XX_task-<segment>_run-<1|2>_desc-hippocampus_ieeg.vhdr|.vmrk|.eeg` (192 recordings): the hippocampal
  signals of each task segment, exported from the authors' EEGLAB structures (`hippocampal_signal_for_ripple_detection.mat`,
  variables `ALLEEG<k>R<run>`), 500 Hz, float32 values unchanged (round-trip exact), bipolar channel labels as given.
  Segments: counting, faces, places, rest, rest_baseline, stimuli. `_events.tsv` lists the EEGLAB events (picture onsets such as `Face010`/`Place060`,
  onset = (latency - 1)/500 s; `eeglab_latency` keeps the original sample latency). `_channels.tsv` marks the auxiliary channel.
  `_electrodes.tsv`/`_coordsystem.json`: coordinates of the contacts forming the bipolar channels, copied from the authors'
  EEGLAB channel-location content (coordinate space and units not stated in the release, so `Other` / `n/a`).
  Units: the release does not state them; EEGLAB data are conventionally microvolts.
  Filters: the signals are band-passed, not broadband. The hippocampal channel and `CREF` (common average of all iEEG
  channels) carry the 70-180 Hz ripple band, `IED` the 25-60 Hz band used to detect interictal discharges (authors'
  `detect_SWR_events_in_hippocampus.m`; measured over all 192 recordings: at least 98% and 97% of the power in-band).
- Patient 13: `sub-13/ses-implant1` (authors' SUB13) and `sub-13/ses-implant2` (authors' SUB13b).
- `sub-XX/ripples/*_ripples.mat`: the authors' ripple-time tables per segment and run (MATLAB `table` objects, byte-identical;
  open in MATLAB R2018b or later) with ripple statistics (`ripples_stat`: fractions rejected as noise and as interictal discharges) and the time axis.
- `sub-XX/recall/*_RecallEvents.mat`, `*_stimulilistrun1.mat`, `*_stimulilistrun2.mat`: the authors' recall-event tables
  (struct `RecallEvents.run1|run2.faces|places`, cell arrays with 4 columns per recall event) and stimulus lists, byte-identical.
- `group/`: group-level data of each analysis folder, byte-identical (`group/file_map.tsv` maps every file to its zip member and md5):
  ripple-triggered averages in hippocampus (`RTA_hippocampus.mat`, MATLAB v7.3), in category-selective and all visual channels,
  multivariate patterns of all visual channels (MVPA / recall decoder), ripple PSTH data, recall and memory-search periods,
  channels by ROI, colour maps, and the per-patient recall/search durations table. `group/Ripple_detection/data/hippocampal_signal_for_ripple_detection.mat`
  is the scrubbed version (see below), loadable as before in MATLAB/EEGLAB.
- `sourcedata/zenodo-3259369/`: `member_md5.tsv`, the record's `readme.txt` and `record.json`. The scrubbed source archive `Norman_et_al_2019_data_and_code_zenodo_scrubbed.zip` was removed from HEAD in version 1.0.5 (not included in this copy) because it bundled third-party `.DS_Store` tooling files and `.png`/`.pdf` figures; all unpacked per-subject BrainVision/MAT files and group MAT files remain in `sub-*/` and `group/`, and the original release stays at Zenodo `10.5281/zenodo.3259369`.
- `code/`: the repackaging and scrubbing scripts.

## Scrubbing (why the original zip is not redistributed)
The original zip is **not redistributed** here because one member, `Ripple_detection/data/hippocampal_signal_for_ripple_detection.mat`,
carries patient name codes (initials-style codes in the authors' clinical file paths, in the EEGLAB fields `comments`,
`chaninfo.filename` and `history`) and the recording start date (`etc.T0`). In this copy that member was rewritten (`group/Ripple_detection/data/hippocampal_signal_for_ripple_detection.mat`):
each name code was replaced by the subject label (`sub-XX`; `sub-13b` = second implantation of patient 13) and `etc.T0` was reduced to the
year (`[YYYY 1 1 0 0 0]`); 768 string/date fields changed. Everything else in that file is unchanged: a comparison of all
50,272 values found 0 differences besides the scrubbed fields, and no code remains (case-insensitive check).
All other 636 members are byte-identical to the original release: `member_md5.tsv` gives the md5 of every member in the original zip and
in the scrubbed zip (original zip md5 6da005f0262e9c10b4de224a2cb6657b per Zenodo).

## Known issues

**Faces/places labels of the recall segments (2026-11-26; identified during external review).** The BIDS task labels `faces` and `places` of the recall segments were taken from the authors' EEGLAB setnames (`SUBxx_freerecall_<faces|places>_<run>_...`). The picture identifiers in the `_events.tsv` files belong to the opposite category: over all 16 sessions (15 participants; sub-13 has two implantations), the 32 `task-faces` recall segments hold 167 `Place` and 9 `Face` picture events and the 32 `task-places` segments hold 189 `Face` and 26 `Place` picture events; in 60 of 64 segments the more frequent picture category is the opposite of the task label (the other 4 have no majority). The reporter further finds that the authors' `sub-XX/recall/*_RecallEvents.mat` tables and the label of the ripple tables `sub-XX/ripples/*_task-<faces|places>_*` show the same swap; that part was not re-checked for this note. The picture IDs (`trial_type`) are unaffected. The labels, file names and BrainVision headers are left as released (they match the authors' setnames and ripple-table names), so read `task-faces` as the segment the authors named "faces", whose picture events are places, and `task-places` as the segment named "places", whose events are faces, until the segments are relabelled.

## How to load
```python
import mne
raw = mne.io.read_raw_brainvision("sub-01/ieeg/sub-01_task-faces_run-1_desc-hippocampus_ieeg.vhdr", preload=True)
```
MATLAB: `load('group/Ripple_detection/data/hippocampal_signal_for_ripple_detection.mat')` gives the ALLEEG structures used by the
authors' scripts (the scripts are not in this copy; get them from the Zenodo record and set the paths in `startup_script.m`).

## Ethics

Norman et al. (2019), Materials and Methods (verbatim):

> The study was conducted according to the latest version of the Declaration of Helsinki, and all participants provided a fully informed consent according to NIH guidelines, as monitored by the institutional review board at the Feinstein Institute for Medical Research.

Norman Y, Yeagle EM, Khuvis S, Harel M, Mehta AD, Malach R (2019). Hippocampal sharp-wave ripples linked to visual episodic recollection in humans. Science 365(6454):eaax1030. https://doi.org/10.1126/science.aax1030.

The Zenodo readme (doi:10.5281/zenodo.3259369) states: "The data does not contain identifying details about the patients, nor voice recordings."

## Funding
"Supported by U.S.-Israel Binational Foundation grant 2017015 (R.M. and A.D.M.) and a CIFAR Tanenbaum Fellowship (R.M.)." (Norman et al. 2019, Acknowledgments).

## License and citation
CC-BY-4.0 (Zenodo record). Cite Norman Y, Yeagle EM, Khuvis S, Harel M, Mehta AD, Malach R. Hippocampal sharp-wave ripples linked to visual episodic recollection in humans. Science 365(6454):eaax1030 (2019). doi:10.1126/science.aax1030 and doi:10.5281/zenodo.3259369. Third-party code inside the zip keeps its own licenses
(EEGLAB-dependent scripts, DRtoolbox, superbar, export_fig; see the record readme).

## Channel types of the three signals
Each recording holds one hippocampal bipolar derivation (type SEEG) and two signals derived by the authors for ripple
detection, both typed MISC: `CREF` (common average of all iEEG channels, 70-180 Hz) and `IED` (the hippocampal signal in
the 25-60 Hz band, used to detect interictal discharges; authors' `detect_SWR_events_in_hippocampus.m`, lines 4-6). `IED`
was typed SEEG before; it is not a separate contact, so `SEEGChannelCount` is now 1 per recording. Values unchanged.

## Citation and contact

Yitzhak Norman, Erin M. Yeagle, Simon Khuvis, Michal Harel, Ashesh D. Mehta, Rafael Malach. "Data related to the article: Y. Norman et al., Science 365, eaax1030 (2019)". https://doi.org/10.5281/zenodo.3259369. This deposit is a signal-identical BIDS conversion of that release.

## Conversion

- Derivative BIDS packaging of Zenodo `10.5281/zenodo.3259369` (`FreeRecallSWRv1.0.0`): hippocampal bipolar signals (3 channels, 500 Hz) exported losslessly as float32 BrainVision runs (`sub-*/ieeg/`, 192 recordings across 15 participants / 16 implant sessions), alongside unpacked per-subject ripple/recall tables (`sub-*/ripples/`, `sub-*/recall/`) and scrubbed group MAT files (`group/`).

## Licence and ethics status

- Licence recorded for this deposit: CC-BY-4.0, matching Zenodo record 10.5281/zenodo.3259369 (CC-BY-4.0).
- Ethics approvals recorded in dataset_description.json: the sentence quoted under Ethics above (Norman et al. 2019, doi:10.1126/science.aax1030).

## At a glance

- 15 participant(s) (16 implant sessions); 192 BrainVision iEEG recording(s) (3 channels, 500 Hz); task(s): counting, faces, places, rest, restbaseline, stimuli (conversion is signal-identical; details in Conversion above).

## Exact source version

Converted from Zenodo record 3259369, version FreeRecallSWRv1.0.0 (DOI 10.5281/zenodo.3259369, https://zenodo.org/records/3259369). The all-versions (concept) DOI 10.5281/zenodo.3259368 is listed here only as a pointer to the other releases; the data in this deposit come from version FreeRecallSWRv1.0.0.

## Retained MATLAB objects (183 files) and identifier-screening documentation

All 183 MATLAB `.mat` objects retained alongside the 192 BrainVision `.vhdr` runs (375 total indexed data objects) are derivative analysis tables and group summaries from Zenodo `10.5281/zenodo.3259369` (`FreeRecallSWRv1.0.0`, `CC-BY-4.0`) verified against `sourcedata/zenodo-3259369/member_md5.tsv`:

1. `sub-*/ripples/*_ripples.mat` and `sub-13/ses-*/ripples/*_ripples.mat`: per-segment sharp-wave ripple onset/peak/offset tables (`ripples` MATLAB `table`, `ripples_stat` noise/IED rejection fractions, and numeric `time` vector in seconds; zero free-text or patient metadata fields).
2. `sub-*/recall/*_RecallEvents.mat` and `*_stimulilistrun1|2.mat`: the names of the famous faces and places that were recalled (free text, for example "Aladin"), stimulus picture labels (such as `Face040`), and recall onset and offset times per run; no voice audio.
3. `group/` analysis matrices (including `RTA_hippocampus.mat` HDF5/v7.3 ripple-triggered averages, category-selective/visual ROI response matrices, MVPA recall-decoder outputs, ripple PSTH arrays, and `group/Ripple_detection/data/hippocampal_signal_for_ripple_detection.mat`): all 768 clinical path/code string fields and full timestamps (`etc.T0`) in `hippocampal_signal_for_ripple_detection.mat` were rewritten in place to anonymous `sub-01`..`sub-15` labels and year-only `[YYYY 1 1 0 0 0]` via `code/fin1443_matv5scrub.py` and verified by `code/fin1443_privacy043.py` (0 remaining patient codes across all 50,272 leaves). The larger v7.3/MAT objects partially sampled by the automated scanner contain exclusively numeric float arrays (`single`/`double`) and published ROI/stimulus category labels.
