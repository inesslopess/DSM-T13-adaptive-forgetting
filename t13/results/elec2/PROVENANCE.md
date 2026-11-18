# Elec2 — data provenance

- Obtained with `river.datasets.Elec2()` (River 0.27.0), downloaded from https://maxhalford.github.io/files/datasets/electricity.zip and unzipped to `electricity.csv`.
- SHA-256 of `electricity.csv`: `c10a416790ef8ab96089e5adfd2febb7c9cec72bd80dfecb2342f2283b86b88a` (45312 rows).
- Origin: Australian New South Wales electricity market, 7 May 1996 – 5 Dec 1998, one row per 30 minutes (Harries 1999, SPLICE-2 report); the normalised version distributed by Gama et al. (2004) and used throughout the stream-mining literature.
- Used: the first 10000 rows in original order (the paper's `complete` length for Elec2), all features `date, day, period, nswprice, nswdemand, vicprice, vicdemand, transfer`, as in `exp_sota_comparison.py`.
- Label: 1 = NSW price went up vs. 24 h moving average.
- Preprocessing: min-max scaling fitted on the first 200 rows (warm-up), clipped to [0, 1] (protocol §4). Warm-up rows are learned, not scored.
- Caveat: Elec2 labels are strongly autocorrelated, so a no-change predictor is a strong reference (Žliobaitė 2013); it is reported next to every variant.
- Caveat: `date` increases monotonically, so with warm-up-only scaling it is clipped to 1 after the warm-up (constant feature). The paper scales on the whole stream, which uses future information; we keep the no-future-information rule.
