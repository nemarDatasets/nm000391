import argparse
import pathlib

import mne
import numpy as np
import scipy.io
import scipy.signal

parser = argparse.ArgumentParser()
parser.add_argument("root", type=pathlib.Path)
root = parser.parse_args().root

mat = root / "group/Ripple_detection/data/hippocampal_signal_for_ripple_detection.mat"
fp = scipy.io.loadmat(mat, variable_names=["filter_parameters"], squeeze_me=True)
fp = fp["filter_parameters"]
print(f"filter_parameters in {mat.relative_to(root)}:")
print("| field | value |\n|---|---|")
for field in fp.dtype.names:
    print(f"| {field} | {fp[field].item()} |")

ripple = tuple(int(f) for f in fp["ripple_band"].item())
ied = tuple(int(f) for f in fp["IED_frequency_band"].item())
bands = {"hippocampal (channel 1)": ripple, "CREF": ripple, "IED": ied}
fractions: dict[str, dict[str, list[float]]] = {}
vhdrs = sorted(root.glob("sub-*/**/*_ieeg.vhdr"))
for vhdr in vhdrs:
    raw = mne.io.read_raw_brainvision(vhdr, preload=True, verbose="error")
    assert raw.ch_names[1:] == ["CREF", "IED"], (vhdr.name, raw.ch_names)
    fs = raw.info["sfreq"]
    freqs, psd = scipy.signal.welch(raw.get_data(), fs, nperseg=int(2 * fs))
    group = "_".join(p for p in vhdr.name.split("_") if p.startswith(("sub-", "ses-")))
    for row, (role, (lo, hi)) in zip(psd, bands.items()):
        frac = row[(freqs >= lo) & (freqs <= hi)].sum() / row.sum()
        fractions.setdefault(group, {}).setdefault(role, []).append(frac)

print(f"\nFraction of Welch power (0 Hz to Nyquist) inside the band, {len(vhdrs)} files:")
print("| subject/session | files | " + " | ".join(f"min {r} {lo:g}-{hi:g} Hz" for r, (lo, hi) in bands.items()) + " |")
print("|---|---:|" + "---:|" * len(bands))
for group, per_role in fractions.items():
    n = len(per_role["IED"])
    print(f"| {group} | {n} | " + " | ".join(f"{100 * min(per_role[r]):.1f}%" for r in bands) + " |")
overall = {r: [f for g in fractions.values() for f in g[r]] for r in bands}
print(f"| all | {len(vhdrs)} | " + " | ".join(f"{100 * min(overall[r]):.1f}%" for r in bands) + " |")
print("| median, all | | " + " | ".join(f"{100 * np.median(overall[r]):.1f}%" for r in bands) + " |")
