#!/usr/bin/env python3
"""FINISHER 014/043 (2026-10-07): build the IEEG043 derivative tree (Norman et al. 2019, Science 365:eaax1030; Zenodo 3259369).
1. Read the de-identified members, prepared and verified beforehand outside the tree. That step is not part of this script.
2. Re-zip all members (same names/order) into sourcedata/zenodo-3259369/..._scrubbed.zip; per-member md5 table; the original
   zip is NOT placed in the tree.
3. Per subject: hippocampal signals of every task segment as BrainVision float32 (+ events/channels/ieeg.json), ripple-time
   MAT files and recall-event MAT files in per-subject folders.
4. Group-level analysis files under group/; participants from Table S1 (Science SM); README etc."""
import os, json, re, glob, zipfile, hashlib, shutil, io, collections, math
import numpy as np, scipy.io

ROOT = '<PATH_TO_DATA>'
W = f'{ROOT}<PATH_TO_DATA>'
ZIP = f'{W}/sourcedata/zenodo-3259369/Norman_et_al_2019_data_and_code_zenodo.zip'
FIN = f'{W}/finisher'; os.makedirs(FIN, exist_ok=True)
T = f'{W}/bids'
DEID = f'{FIN}/deidentified'  # de-identified members under their zip paths; not in this tree
P = ''  # zip members have no top folder
HIP = P + 'Ripple_detection/data/hippocampal_signal_for_ripple_detection.mat'
SZ = 'Norman_et_al_2019_data_and_code_zenodo_scrubbed.zip'

def md5(b): return hashlib.md5(b).hexdigest()
def wj(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w') as f: json.dump(o, f, indent=2, ensure_ascii=False); f.write('\n')
def wt(p, header, rows):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w') as f:
        f.write('\t'.join(header) + '\n')
        for r in rows: f.write('\t'.join('n/a' if v is None else str(v) for v in r) + '\n')

def fnum(x):
    try:
        return float(x)
    except Exception:
        return 0.0

def subj_label(s):  # SUB01 -> ('01', None); SUB13 -> ('13','implant1'); SUB13b -> ('13','implant2')
    m = re.fullmatch(r'SUB(\d+)(b?)', s)
    num = m.group(1)
    ses = None
    if num == '13': ses = 'implant2' if m.group(2) else 'implant1'
    return num, ses

def bids_prefix(s):
    num, ses = subj_label(s)
    d = f'sub-{num}' + (f'/ses-{ses}' if ses else '')
    pre = f'sub-{num}' + (f'_ses-{ses}' if ses else '')
    return d, pre

def main():
    zf = zipfile.ZipFile(ZIP)
    infos = zf.infolist()
    # ---------- 1. de-identified members ----------
    edited = {}
    for p in glob.glob(f'{DEID}/**/*', recursive=True):
        if os.path.isfile(p):
            with open(p, 'rb') as f: edited[os.path.relpath(p, DEID)] = f.read()
    d1 = scipy.io.loadmat(io.BytesIO(edited.get(HIP) or zf.read(HIP)), squeeze_me=True, struct_as_record=False)
    # ---------- 2. scrubbed zip + md5 table ----------
    sd = f'{T}/sourcedata/zenodo-3259369'; os.makedirs(sd, exist_ok=True)
    rows = []
    if os.path.exists(f'{sd}/{SZ}') and os.path.exists(f'{sd}/member_md5.tsv'):
        print('scrubbed zip already built; re-checking member md5 against the table', flush=True)
        tab = {l.split('\t')[0]: l.rstrip('\n').split('\t') for l in open(f'{sd}/member_md5.tsv').readlines()[1:]}
        with zipfile.ZipFile(f'{sd}/{SZ}') as zc:
            for zi in zc.infolist():
                if not zi.is_dir(): assert md5(zc.read(zi)) == tab[zi.filename][3], zi.filename
    else:
      with zipfile.ZipFile(f'{sd}/{SZ}.tmp', 'w', zipfile.ZIP_DEFLATED, allowZip64=True) as zo:
          for zi in infos:
              if zi.is_dir():
                  zo.writestr(zi, b''); rows.append([zi.filename, 0, '', '', 'directory']); continue
              b = zf.read(zi)
              nb = edited.get(zi.filename, b)
              zn = zipfile.ZipInfo(zi.filename, date_time=zi.date_time); zn.external_attr = zi.external_attr
              zn.compress_type = zipfile.ZIP_DEFLATED
              zo.writestr(zn, nb)
              rows.append([zi.filename, len(b), md5(b), md5(nb), 'identical' if nb is b else 'de-identified'])
      os.replace(f'{sd}/{SZ}.tmp', f'{sd}/{SZ}')
      with zipfile.ZipFile(f'{sd}/{SZ}') as zc:  # re-read check
          assert zc.testzip() is None
          assert [z.filename for z in zc.infolist()] == [z.filename for z in infos]
      wt(f'{sd}/member_md5.tsv', ['member', 'bytes_original', 'md5_original', 'md5_in_scrubbed_zip', 'status'], rows)
    shutil.copyfile(f'{W}/sourcedata/zenodo-3259369/readme.txt', f'{sd}/readme.txt')
    shutil.copyfile(f'{W}/sourcedata/zenodo-3259369/_repository_metadata/record.json', f'{sd}/record.json')
    # ---------- 3. per-subject ----------
    conds = {}
    ieeg_rows = collections.defaultdict(list); sub_runs = collections.defaultdict(list)
    rt = []  # round-trip results
    for k in sorted(d1):
        if not k.startswith('ALLEEG'): continue
        for e in np.atleast_1d(d1[k]):
            m = re.match(r'(SUB\d+b?)_freerecall_(.+)_(\d)_preprocessed_BP_montage$', str(e.setname))
            sub, cond, run = m.group(1), m.group(2), int(m.group(3))
            task = cond.replace('_', '')
            conds[k] = (cond, run)
            dd, pre = bids_prefix(sub)
            base = f'{T}/{dd}/ieeg/{pre}_task-{task}_run-{run}_desc-hippocampus'
            os.makedirs(os.path.dirname(base), exist_ok=True)
            data = np.asarray(e.data, dtype=np.float32)
            if data.ndim == 1: data = data[None, :]
            nch, npt = data.shape
            labels = [str(c.labels) for c in np.atleast_1d(e.chanlocs)]
            types = [getattr(c, 'type', '') if isinstance(getattr(c, 'type', ''), str) else '' for c in np.atleast_1d(e.chanlocs)]
            fs = float(e.srate)
            stem = os.path.basename(base) + '_ieeg'
            data.T.astype('<f4').tofile(base + '_ieeg.eeg')
            with open(base + '_ieeg.vhdr', 'w', encoding='utf-8') as f:
                f.write('Brain Vision Data Exchange Header File Version 1.0\n; ieeg-nemar repackaging of an EEGLAB structure (Norman et al. 2019)\n\n')
                f.write(f'[Common Infos]\nCodepage=UTF-8\nDataFile={stem}.eeg\nMarkerFile={stem}.vmrk\nDataFormat=BINARY\n'
                        f'DataOrientation=MULTIPLEXED\nNumberOfChannels={nch}\nSamplingInterval={1e6 / fs:g}\n\n'
                        '[Binary Infos]\nBinaryFormat=IEEE_FLOAT_32\n\n[Channel Infos]\n')
                for i, lab in enumerate(labels):
                    f.write(f'Ch{i + 1}={lab},,1,µV\n')
            evs = [ev for ev in np.atleast_1d(e.event)] if np.size(e.event) else []
            with open(base + '_ieeg.vmrk', 'w', encoding='utf-8') as f:
                f.write(f'Brain Vision Data Exchange Marker File Version 1.0\n\n[Common Infos]\nCodepage=UTF-8\nDataFile={stem}.eeg\n\n[Marker Infos]\n')
                f.write('Mk1=New Segment,,1,1,0\n')
                for i, ev in enumerate(evs):
                    lat = float(ev.latency); dur = fnum(getattr(ev, 'duration', 0))
                    f.write(f'Mk{i + 2}=Stimulus,{str(ev.type).replace(",", ";")},{int(round(lat))},{max(1, int(round(dur))) if dur else 1},0\n')
            erows = []
            for ev in evs:
                lat = float(ev.latency); dur = fnum(getattr(ev, 'duration', 0))
                erows.append([f'{(lat - 1) / fs:.6f}', f'{dur / fs:.6f}', str(ev.type), f'{lat:g}'])
            wt(base + '_events.tsv', ['onset', 'duration', 'trial_type', 'eeglab_latency'], erows)
            wt(base + '_channels.tsv', ['name', 'type', 'units', 'low_cutoff', 'high_cutoff', 'status', 'description'],
               # Oct 2026 (Julien-feedback; nm000391 PR #1 + jfb1030): authors' band-pass per channel
               # (detect_SWR_events_in_hippocampus.m: hippocampal and CREF 70-180 Hz, IED 25-60 Hz); IED is a derived
               # detection signal of the hippocampal channel, not a separate contact -> MISC.
               [[lab, 'MISC' if (ty == 'aux' or lab == 'IED') else 'SEEG', 'µV', 25 if lab == 'IED' else 70, 60 if lab == 'IED' else 180, 'good',
                 ('hippocampal signal in the 25-60 Hz IED band, used by the authors to detect interictal discharges' if lab == 'IED' else
                  'common average of all iEEG channels, 70-180 Hz ripple band (authors\' control signal for ripple detection; EEGLAB type aux)' if lab == 'CREF' else
                  'bipolar hippocampal (CA1/subiculum) derivation, 70-180 Hz ripple band, as provided by the authors' if ty != 'aux' else
                  f'auxiliary channel "{lab}" as provided by the authors (EEGLAB type aux)')]
                for lab, ty in zip(labels, types)])
            wj(base + '_ieeg.json', {
                'TaskName': task, 'TaskDescription': f'Segment "{cond}" (run {run}) of the free-recall experiment of Norman et al. 2019 (rest baseline, picture viewing, distractor/counting and free recall phases; see README).',
                'SamplingFrequency': fs, 'PowerLineFrequency': 60, 'SoftwareFilters': {'AuthorsBandpass': {'Description': "Authors' preprocessing (Ripple_detection/detect_SWR_events_in_hippocampus.m): the hippocampal channel and CREF (common average of all iEEG channels) are band-passed to the 70-180 Hz ripple band, IED to the 25-60 Hz IED band; per-channel cut-offs in channels.tsv."}}, 'iEEGReference': 'bipolar (hippocampal bipolar montage, authors\' preprocessing)',
                'SEEGChannelCount': sum(1 for l, t in zip(labels, types) if t != 'aux' and l != 'IED'), 'MiscChannelCount': sum(1 for l, t in zip(labels, types) if t == 'aux' or l == 'IED'),
                'RecordingDuration': npt / fs, 'RecordingType': 'continuous',
                'Description': 'Hippocampal signals used for ripple detection, exported from the authors\' EEGLAB structures (variable ' + k + ' of hippocampal_signal_for_ripple_detection.mat); float32 values unchanged.'})
            # round-trip: re-read the binary
            back = np.fromfile(base + '_ieeg.eeg', '<f4').reshape(npt, nch).T
            rt.append({'file': os.path.relpath(base + '_ieeg.eeg', T), 'exact': bool(np.array_equal(back, data, equal_nan=True)), 'shape': [nch, npt]})
            ieeg_rows[sub].append((task, run, npt / fs, len(evs)))
    # MNE read-back of a sample of files
    try:
        import mne
        mne.set_log_level('ERROR')
        for r in rt[::17]:
            raw_ = mne.io.read_raw_brainvision(os.path.join(T, r['file']).replace('_ieeg.eeg', '_ieeg.vhdr'), preload=True)
            arr = np.fromfile(os.path.join(T, r['file']), '<f4').reshape(-1, raw_.info['nchan']).T
            r['mne_max_abs_diff_V'] = float(np.max(np.abs(raw_.get_data() - arr.astype(np.float64) * 1e-6)))
    except Exception as ex:
        rt.append({'mne_error': repr(ex)[:300]})
    wj(f'{FIN}/roundtrip.json', rt)
    print('roundtrip exact', sum(r.get('exact', False) for r in rt), '/', sum(1 for r in rt if 'exact' in r), flush=True)
    # per-subject MAT files
    names = [zi.filename for zi in infos if not zi.is_dir()]
    copied = []
    def put(member, dst):
        b = zf.read(member); os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, 'wb') as f: f.write(b)
        copied.append([os.path.relpath(dst, T), member, md5(b)])
    for n in names:
        m = re.search(r'/ripple_times/[^/]+/(SUB\d+b?)/SUB\d+b? (\S+) RUN (\d) ripples\.mat$', n)
        if m:
            dd, pre = bids_prefix(m.group(1)); task = m.group(2).replace('_', '')
            put(n, f'{T}/{dd}/ripples/{pre}_task-{task}_run-{m.group(3)}_ripples.mat'); continue
        m = re.search(r'Ripple_rate_and_psth_analyses/data/Recall_events_data/(SUB\d+b?)/(.+)\.mat$', n)
        if m:
            dd, pre = bids_prefix(m.group(1)); stem = m.group(2).replace(m.group(1) + '_', '').replace('_', '')
            put(n, f'{T}/{dd}/recall/{pre}_{stem}.mat'); continue
    # group-level data
    for n in names:
        if '/data/' in n and n.endswith('.mat') and '/Recall_events_data/' not in n:
            dst = f'{T}/group/{n[len(P):]}'
            if n in edited:
                os.makedirs(os.path.dirname(dst), exist_ok=True); open(dst, 'wb').write(edited[n])
                copied.append([os.path.relpath(dst, T), n + ' (de-identified)', md5(edited[n])])
            else:
                put(n, dst)
        elif n.endswith('.csv'):
            put(n, f'{T}/group/{n[len(P):]}')
    wt(f'{T}/group/file_map.tsv', ['path_in_this_dataset', 'md5'], [(r[0], r[2]) for r in copied])
    print('copied', len(copied), flush=True)
    # ---------- participants (Table S1, Science SM p.15) ----------
    S1 = {1: ('M', 28, 'Eng', 1, 68, 14, 6, 0), 2: ('M', 50, 'Spa', 1, 55, 15, 0, 0), 3: ('M', 38, 'Eng', 1, 51, 10, 1, 3),
          4: ('F', 44, 'Eng', 1, 77, 10, 1, 0), 5: ('F', 29, 'Eng', 1, 57, 20, 3, 0), 6: ('F', 22, 'Eng', 1, 118, 7, 0, 0),
          7: ('F', 34, 'Eng', 1, 68, 19, 2, 2), 8: ('F', 30, 'Spa', 1, 95, 15, 3, 3), 9: ('F', 29, 'Eng', 1, 123, 27, 1, 6),
          10: ('F', 32, 'Eng', 1, 104, 7, 2, 1), 11: ('M', 41, 'Spa', 1, 37, 2, 0, 0), 12: ('F', 55, 'Eng', 1, 122, 6, 1, 1),
          13: ('F', 27, 'Eng', 2, 154, 40, 11, 3), 14: ('F', 33, 'Eng', 1, 93, 11, 2, 0), 15: ('M', 57, 'Eng', 1, 86, 14, 5, 1)}
    prow = []
    for i in range(1, 16):
        sx, age, lang, nimp, tot, vis, fa, pl = S1[i]
        prow.append([f'sub-{i:02d}', age, sx, {'Eng': 'English', 'Spa': 'Spanish'}[lang], nimp, tot, vis, fa, pl])
    wt(f'{T}/participants.tsv', ['participant_id', 'age', 'sex', 'language', 'n_implants', 'n_analyzed_recording_sites',
                                 'n_visually_responsive_sites', 'n_face_selective_sites', 'n_place_selective_sites'], prow)
    wj(f'{T}/participants.json', {
        'participant_id': {'Description': 'Participant label, sub-01 to sub-15; one label per person.'},
        'age': {'Description': 'Age in years (Table S1, Norman et al. 2019 Supplementary Materials).', 'Units': 'year'},
        'sex': {'Description': 'Sex (Table S1).', 'Levels': {'M': 'male', 'F': 'female'}},
        'language': {'Description': 'Language of the task (Table S1 "Lang").'},
        'n_implants': {'Description': 'Number of implantations (Table S1; patient 13 had two).'},
        'n_analyzed_recording_sites': {'Description': 'Total analyzed recording sites (Table S1).'},
        'n_visually_responsive_sites': {'Description': 'Visually-responsive sites (Table S1).'},
        'n_face_selective_sites': {'Description': 'Category-selective visual sites, faces (Table S1).'},
        'n_place_selective_sites': {'Description': 'Category-selective visual sites, places (Table S1).'}})
    summary = {'segments': sorted({v for v in conds.values()}), 'n_ieeg_files': len(rt) - sum(1 for r in rt if 'mne_error' in r),
               'roundtrip_all_exact': all(r.get('exact', True) for r in rt), 'copied': len(copied)}
    wj(f'{FIN}/build_summary.json', summary)
    print(json.dumps(summary), flush=True)

if __name__ == '__main__':
    main()
