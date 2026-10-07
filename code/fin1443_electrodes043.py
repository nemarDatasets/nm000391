#!/usr/bin/env python3
"""FINISHER 014/043: electrodes.tsv/coordsystem.json per subject(/session) for IEEG043 from the authors' EEGLAB chaninfo
(channel_location.sfp content stored in hippocampal_signal_for_ripple_detection.mat), contacts of the bipolar channels only;
plus root-level task-<task>_events.json describing the events columns."""
import os, re, json, glob, collections
import numpy as np, scipy.io
ROOT = '/voyager/ceph/groups/sdp190/bpinto/ieeg-nemar-20261005'
T = f'{ROOT}/work/IEEG043/bids'
d = scipy.io.loadmat(f'{T}/group/Ripple_detection/data/hippocampal_signal_for_ripple_detection.mat', squeeze_me=True, struct_as_record=False)
def pref(sub):
    m = re.fullmatch(r'SUB(\d+)(b?)', sub); num = m.group(1)
    ses = ('implant2' if m.group(2) else 'implant1') if num == '13' else None
    return f'sub-{num}' + (f'/ses-{ses}' if ses else ''), f'sub-{num}' + (f'_ses-{ses}' if ses else '')
done = {}; report = []
for k in sorted(d):
    if not k.startswith('ALLEEG'): continue
    for e in np.atleast_1d(d[k]):
        sub = re.match(r'(SUB\d+b?)_', str(e.setname)).group(1)
        labels = [str(c.labels) for c in np.atleast_1d(e.chanlocs)]
        sfp = {}
        for line in np.atleast_1d(e.chaninfo.filecontent):
            parts = str(line).split()
            if len(parts) == 4:
                try: sfp[parts[0]] = tuple(float(x) for x in parts[1:])
                except ValueError: pass
        contacts = []
        for lab in labels:
            for c in lab.split('-'):
                if c and c not in contacts and c in sfp: contacts.append(c)
        prev = done.setdefault(sub, collections.OrderedDict())
        for c in contacts: prev[c] = sfp[c]
        done[sub + '_labels'] = sorted(set(done.get(sub + '_labels', [])) | set(labels))
for sub in sorted(k for k in done if not k.endswith('_labels')):
    dd, pre = pref(sub)
    od = f'{T}/{dd}/ieeg'
    with open(f'{od}/{pre}_electrodes.tsv', 'w') as f:
        f.write('name\tx\ty\tz\tsize\n')
        for c, (x, y, z) in done[sub].items(): f.write(f'{c}\t{x:g}\t{y:g}\t{z:g}\tn/a\n')
    json.dump({'iEEGCoordinateSystem': 'Other',
               'iEEGCoordinateSystemDescription': "Coordinates of the contacts used in the bipolar hippocampal channels, copied from the authors' EEGLAB chaninfo (content of their channel_location.sfp). The release does not state the coordinate space or units.",
               'iEEGCoordinateUnits': 'n/a'}, open(f'{od}/{pre}_coordsystem.json', 'w'), indent=2)
    report.append((pre, len(done[sub]), done[sub + '_labels']))
tasks = sorted({re.search(r'_task-([a-z]+)_', p).group(1) for p in glob.glob(f'{T}/sub-*/**/*_events.tsv', recursive=True)})
for t in tasks:
    json.dump({'onset': {'Description': 'Event onset relative to the first sample: (eeglab_latency - 1) / 500.', 'Units': 's'},
               'duration': {'Description': 'EEGLAB event duration / 500 (0 when the authors stored none).', 'Units': 's'},
               'trial_type': {'Description': 'EEGLAB event type as stored by the authors (picture identifiers such as Face010 / Place060; suffix B as in the source; boundary = data discontinuity).'},
               'eeglab_latency': {'Description': 'Original EEGLAB latency in samples (1-based, may be fractional).'}},
              open(f'{T}/task-{t}_events.json', 'w'), indent=2)
for r in report: print(r)
print('ELECTRODES_OK', len(report), 'tasks', tasks)
