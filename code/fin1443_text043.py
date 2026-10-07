#!/usr/bin/env python3
"""FINISHER 014/043: text files of the IEEG043 derivative tree (dataset_description, README, .bidsignore, CHANGES, code/)."""
import os, json, shutil, glob, collections, re
ROOT = '/voyager/ceph/groups/sdp190/bpinto/ieeg-nemar-20261005'
W = f'{ROOT}/work/IEEG043'; T = f'{W}/bids'; FIN = f'{W}/finisher'
H = f'{ROOT}/harness'
bs = json.load(open(f'{FIN}/build_summary.json')); sr = json.load(open(f'{FIN}/scrub_report.json'))
paper = ('Norman Y, Yeagle EM, Khuvis S, Harel M, Mehta AD, Malach R. Hippocampal sharp-wave ripples linked to visual episodic '
         'recollection in humans. Science 365(6454):eaax1030 (2019). doi:10.1126/science.aax1030')
funding = 'Supported by U.S.-Israel Binational Foundation grant 2017015 (R.M. and A.D.M.) and a CIFAR Tanenbaum Fellowship (R.M.).'
ETHICS = os.environ.get('ETHICS_TEXT', '').strip()
ETHICS_CITE = os.environ.get('ETHICS_CITE', '').strip()
dd = {
    'Name': 'Hippocampal sharp-wave ripples and visual episodic recollection in humans (Norman et al. 2019): processed iEEG data and analysis results',
    'BIDSVersion': '1.10.0', 'DatasetType': 'derivative', 'License': 'CC-BY-4.0',
    'Authors': ['Yitzhak Norman', 'Erin M. Yeagle', 'Simon Khuvis', 'Michal Harel', 'Ashesh D. Mehta', 'Rafael Malach'],
    'GeneratedBy': [
        {'Name': 'Norman et al. 2019 analysis pipeline (MATLAB R2018b, EEGLAB 14.1.2, Mass Univariate ERP Toolbox)',
         'Description': 'Authors\' preprocessing of the intracranial recordings into EEGLAB structures (bipolar hippocampal montage, 500 Hz), ripple detection (folder name: hamming window, 2-4 SD thresholds, 70-180 Hz ripple band, 20/30 ms duration criteria), ripple-triggered averages, ripple rate/PSTH analyses and multivariate pattern analysis, as released with the article (Zenodo 3259369 readme).',
         'CodeURL': 'https://doi.org/10.5281/zenodo.3259369'},
        {'Name': 'ieeg-nemar repackaging', 'Version': '2026-10-07',
         'Description': 'Patient name codes removed from string fields of hippocampal_signal_for_ripple_detection.mat (and EEGLAB etc.T0 reduced to the year) with a structure-preserving MAT-v5 rewriter; hippocampal signals exported per subject/segment to BrainVision float32 (values unchanged) with events/channels; other files copied byte-for-byte. Scripts in code/.'}],
    'SourceDatasets': [{'DOI': 'doi:10.5281/zenodo.3259369', 'Version': 'FreeRecallSWRv1.0.0'}],
    'HowToAcknowledge': 'Please cite ' + paper + ', and the data/code release doi:10.5281/zenodo.3259369.',
    'ReferencesAndLinks': ['https://doi.org/10.1126/science.aax1030', 'https://doi.org/10.5281/zenodo.3259369',
                           'https://www.science.org/doi/suppl/10.1126/science.aax1030/suppl_file/aax1030_norman_sm.pdf'],
    'Keywords': ['intracranial EEG', 'hippocampus', 'sharp-wave ripples', 'episodic memory', 'free recall', 'visual cortex', 'derivative'],
    'Funding': [funding],
}
if ETHICS:
    dd['EthicsApprovals'] = [ETHICS + (f' ({ETHICS_CITE})' if ETHICS_CITE else '')]
json.dump(dd, open(f'{T}/dataset_description.json', 'w'), indent=2, ensure_ascii=False)
open(f'{T}/.bidsignore', 'w').write('group\ngroup/\ngroup/**\nsub-*/ripples\nsub-*/ripples/**\nsub-*/recall\nsub-*/recall/**\n'
                                    'sub-*/ses-*/ripples\nsub-*/ses-*/ripples/**\nsub-*/ses-*/recall\nsub-*/ses-*/recall/**\n')
os.makedirs(f'{T}/code', exist_ok=True)
for f in ('fin1443_build043.py', 'fin1443_matv5scrub.py', 'fin1443_text043.py', 'fin1443_electrodes043.py', 'fin1443_privacy043.py'):
    shutil.copyfile(f'{H}/{f}', f'{T}/code/{f}')
segs = sorted({s[0] for s in bs['segments']})
nfiles = len(glob.glob(f'{T}/sub-*/**/*_ieeg.vhdr', recursive=True))
grp = sorted(os.path.relpath(p, T) for p in glob.glob(f'{T}/group/**/*', recursive=True) if os.path.isfile(p))
ethics_md = (f'Verbatim from {ETHICS_CITE}:\n> {ETHICS}\n' if ETHICS else
             'The ethics statement of the article is in the Materials and Methods of the main text, which is behind the Science '
             'paywall; it could not be read from an open copy (no PMC/bioRxiv version; the open Supplementary Materials contain '
             'figures and Table S1 only). It will be added here verbatim before publication is requested. The Zenodo readme states: '
             '"The data does not contain identifying details about the patients, nor voice recordings."\n')
readme = f"""# Hippocampal sharp-wave ripples and visual episodic recollection in humans (Norman et al. 2019): processed iEEG data

This is a **processed-data (derivative) dataset**. It repackages the data and analysis release of {paper}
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
- `sub-XX/ieeg/sub-XX_task-<segment>_run-<1|2>_desc-hippocampus_ieeg.vhdr|.vmrk|.eeg` ({nfiles} recordings): the hippocampal
  signals of each task segment, exported from the authors' EEGLAB structures (`hippocampal_signal_for_ripple_detection.mat`,
  variables `ALLEEG<k>R<run>`), 500 Hz, float32 values unchanged (round-trip exact), bipolar channel labels as given.
  Segments: {', '.join(segs)}. `_events.tsv` lists the EEGLAB events (picture onsets such as `Face010`/`Place060`,
  onset = (latency - 1)/500 s; `eeglab_latency` keeps the original sample latency). `_channels.tsv` marks the auxiliary channel.
  `_electrodes.tsv`/`_coordsystem.json`: coordinates of the contacts forming the bipolar channels, copied from the authors'
  EEGLAB channel-location content (coordinate space and units not stated in the release, so `Other` / `n/a`).
  Units: the release does not state them; EEGLAB data are conventionally microvolts.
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
- `sourcedata/zenodo-3259369/`: `{os.path.basename(glob.glob(T + '/sourcedata/zenodo-3259369/*.zip')[0])}` (all 637 zip members incl. the authors' code
  and figures), `member_md5.tsv`, the record's `readme.txt` and `record.json`.
- `code/`: the repackaging and scrubbing scripts.

## Scrubbing (why the original zip is not redistributed)
The original zip is **not redistributed** here because one member, `Ripple_detection/data/hippocampal_signal_for_ripple_detection.mat`,
carries patient name codes (initials-style codes in the authors' clinical file paths, in the EEGLAB fields `comments`,
`chaninfo.filename` and `history`) and the recording start date (`etc.T0`). In the zip under `sourcedata/` that member was rewritten:
each name code was replaced by the subject label (`sub-XX`; `sub-13b` = second implantation of patient 13) and `etc.T0` was reduced to the
year (`[YYYY 1 1 0 0 0]`); {sr['edits']} string/date fields changed. Everything else in that file is unchanged: a comparison of all
{sr['compared_leaves']:,} values found {sr['n_differences']} differences besides the scrubbed fields, and no code remains (case-insensitive check).
All other 636 members are byte-identical to the original release: `member_md5.tsv` gives the md5 of every member in the original zip and
in the scrubbed zip (original zip md5 6da005f0262e9c10b4de224a2cb6657b per Zenodo).

## How to load
```python
import mne
raw = mne.io.read_raw_brainvision("sub-01/ieeg/sub-01_task-faces_run-1_desc-hippocampus_ieeg.vhdr", preload=True)
```
MATLAB: `load('group/Ripple_detection/data/hippocampal_signal_for_ripple_detection.mat')` gives the ALLEEG structures used by the
authors' scripts (unzip the code from `sourcedata/` and set the paths in `startup_script.m`).

## Ethics approval
{ethics_md}
## Funding
"{funding}" (Norman et al. 2019, Acknowledgments).

## License and citation
CC-BY-4.0 (Zenodo record). Cite {paper} and doi:10.5281/zenodo.3259369. Third-party code inside the zip keeps its own licenses
(EEGLAB-dependent scripts, DRtoolbox, superbar, export_fig; see the record readme).
"""
open(f'{T}/README.md', 'w').write(readme)
open(f'{T}/CHANGES', 'w').write('1.0.0 2026-10-07\n  - Processed-data release of Zenodo 3259369 (FreeRecallSWRv1.0.0): name codes scrubbed, hippocampal signals as BrainVision, per-subject and group files.\n')
print('TEXT_OK ethics=' + ('yes' if ETHICS else 'pending'))
