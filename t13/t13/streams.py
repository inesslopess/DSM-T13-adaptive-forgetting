"""Synthetic drift streams with known drift points.

If River is installed, Agrawal and SEA come from River (river.datasets.synth),
which is the intended course environment. Otherwise a NumPy re-implementation
that follows the River / scikit-multiflow definitions is used, and every run
records which backend produced the data (column `stream_backend`).

All streams: n samples, one drift centred at `drift_at`.
  abrupt  : concept switches at drift_at.
  gradual : the new concept is sampled with probability
            1 / (1 + exp(-4 (t - drift_at) / width))  (River ConceptDriftStream form).
"""
from __future__ import annotations

import importlib.util
from dataclasses import dataclass

import numpy as np

RIVER = importlib.util.find_spec("river") is not None


@dataclass
class Stream:
    name: str
    X: np.ndarray
    y: np.ndarray
    drift_at: int
    backend: str


def _new_concept_mask(n, drift_at, kind, width, rng):
    t = np.arange(n)
    if kind == "abrupt":
        return t >= drift_at
    if kind == "gradual":
        z = np.clip(-4.0 * (t - drift_at) / float(width), -50, 50)
        p = 1.0 / (1.0 + np.exp(z))
        return rng.random(n) < p
    raise ValueError(kind)


# --------------------------------------------------------------------------
# Agrawal (Agrawal, Imielinski & Swami 1993), functions as in River/skmultiflow
# --------------------------------------------------------------------------

def _agrawal_numpy(n, rng):
    # Same feature distributions as river.datasets.synth.Agrawal (different RNG).
    salary = rng.uniform(20000, 150000, n)
    commission = np.where(salary >= 75000, 0.0, rng.uniform(10000, 75000, n))
    age = rng.integers(20, 81, n).astype(float)
    elevel = rng.integers(0, 5, n).astype(float)
    car = rng.integers(1, 21, n).astype(float)
    zipcode = rng.integers(0, 9, n).astype(float)
    hvalue = (8.0 - zipcode) * 100000.0 * (0.5 + rng.random(n))
    hyears = rng.integers(1, 31, n).astype(float)
    loan = rng.uniform(0, 500000, n)
    return np.column_stack([salary, commission, age, elevel, car, zipcode, hvalue, hyears, loan])


# River numbers the Agrawal functions from 0: function 0 = age only,
# function 1 = age + salary, function 2 = age + education level. Labels follow
# River's convention (1 = the condition holds).

def _agrawal_f0(X):
    age = X[:, 2]
    return ((age < 40) | (age >= 60)).astype(int)


def _agrawal_f1(X):
    salary, age = X[:, 0], X[:, 2]
    a = age < 40
    b = (age >= 40) & (age < 60)
    c = age >= 60
    y = (a & (salary >= 50000) & (salary <= 100000)) | \
        (b & (salary >= 75000) & (salary <= 125000)) | \
        (c & (salary >= 25000) & (salary <= 75000))
    return y.astype(int)


def agrawal(n=5000, drift_at=2500, kind="abrupt", width=500, seed=0, f_old=0, f_new=1) -> Stream:
    rng = np.random.default_rng(seed)
    mask = _new_concept_mask(n, drift_at, kind, width, rng)
    if RIVER:
        from river.datasets import synth
        g_old = iter(synth.Agrawal(classification_function=f_old, seed=seed))
        g_new = iter(synth.Agrawal(classification_function=f_new, seed=seed + 10_000))
        X, y = [], []
        for m in mask:
            x, yy = next(g_new) if m else next(g_old)
            X.append(list(x.values())); y.append(int(yy))
        return Stream(f"agrawal_{kind}", np.asarray(X, float), np.asarray(y, int), drift_at, "river")
    if (f_old, f_new) != (0, 1):
        raise NotImplementedError("NumPy fallback implements Agrawal functions 0 and 1 only")
    X = _agrawal_numpy(n, rng)
    y = np.where(mask, _agrawal_f1(X), _agrawal_f0(X))
    return Stream(f"agrawal_{kind}", X, y.astype(int), drift_at, "numpy-fallback")


# --------------------------------------------------------------------------
# SEA (Street & Kim 2001): x in [0,10]^3, y = 1 if x0 + x1 > theta
# variants 0..3 -> theta 8, 9, 7, 9.5
# --------------------------------------------------------------------------
SEA_THETA = {0: 8.0, 1: 9.0, 2: 7.0, 3: 9.5}


def sea(n=5000, drift_at=2500, kind="abrupt", width=500, seed=0, v_old=0, v_new=2, noise=0.0) -> Stream:
    rng = np.random.default_rng(seed)
    mask = _new_concept_mask(n, drift_at, kind, width, rng)
    if RIVER:
        from river.datasets import synth
        g_old = iter(synth.SEA(variant=v_old, noise=noise, seed=seed))
        g_new = iter(synth.SEA(variant=v_new, noise=noise, seed=seed + 10_000))
        X, y = [], []
        for m in mask:
            x, yy = next(g_new) if m else next(g_old)
            X.append(list(x.values())); y.append(int(yy))
        return Stream(f"sea_{kind}", np.asarray(X, float), np.asarray(y, int), drift_at, "river")
    X = rng.uniform(0, 10, (n, 3))
    theta = np.where(mask, SEA_THETA[v_new], SEA_THETA[v_old])
    y = (X[:, 0] + X[:, 1] > theta).astype(int)
    if noise > 0:
        flip = rng.random(n) < noise
        y[flip] = 1 - y[flip]
    return Stream(f"sea_{kind}", X, y, drift_at, "numpy")


# --------------------------------------------------------------------------
# 2-D sanity stream (same concept family as the Week 9 lab generator):
# y = 1 if x0 + a*x1 - b > 0 ; concept A: a=0.5,b=0 ; concept B: a=-0.8,b=0.3
# --------------------------------------------------------------------------

def two_d(n=5000, drift_at=2500, kind="abrupt", width=500, seed=0, noise=0.02) -> Stream:
    rng = np.random.default_rng(seed)
    mask = _new_concept_mask(n, drift_at, kind, width, rng)
    X = rng.normal(size=(n, 2))
    a = np.where(mask, -0.8, 0.5)
    b = np.where(mask, 0.3, 0.0)
    y = (X[:, 0] + a * X[:, 1] - b > 0).astype(int)
    flip = rng.random(n) < noise
    y[flip] = 1 - y[flip]
    return Stream(f"twod_{kind}", X, y, drift_at, "numpy")


# --------------------------------------------------------------------------
# Stationary control: the paper's ConceptDrift_Agrawal construction
# (exp_sota_comparison.py): ConceptDriftStream(Agrawal(seed=1) -> Agrawal(seed=2),
# position=2500, width=1000). Both parts use Agrawal function 0, so there is no
# concept change (M5 check i): any alarm is a false alarm and any forgetting
# action is unnecessary. `drift_at` = the nominal switch point 2500.
# Repetitions vary the seeds as (s, s + 10_000) for the two generators and s for
# the switch, like the other streams (the paper used 1, 2 and 42).
# --------------------------------------------------------------------------

def concept_drift_agrawal(n=5000, drift_at=2500, width=1000, seed=0) -> Stream:
    if RIVER:
        from river.datasets import synth
        g = synth.ConceptDriftStream(stream=synth.Agrawal(seed=seed),
                                     drift_stream=synth.Agrawal(seed=seed + 10_000),
                                     seed=seed, position=drift_at, width=width)
        X, y = [], []
        for x, yy in g.take(n):
            X.append(list(x.values())); y.append(int(yy))
        return Stream("cda_stationary", np.asarray(X, float), np.asarray(y, int), drift_at, "river")
    rng = np.random.default_rng(seed)
    X = _agrawal_numpy(n, rng)
    return Stream("cda_stationary", X, _agrawal_f0(X), drift_at, "numpy-fallback")


# Builders take (seed, n, drift_at, width). `width` is the sigmoid width of the
# gradual stream (frozen 500, kept at any n unless a deviation says otherwise,
# PROTOCOL 4 Dec); abrupt streams ignore it. cda_stationary keeps the paper's
# width 1,000 because it reproduces the paper's construction.
GRADUAL_WIDTH = 500
STREAMS = {
    "agrawal_abrupt": lambda seed, n, d, width=GRADUAL_WIDTH: agrawal(n, d, "abrupt", seed=seed),
    "agrawal_gradual": lambda seed, n, d, width=GRADUAL_WIDTH: agrawal(n, d, "gradual", width=width, seed=seed),
    "sea_abrupt": lambda seed, n, d, width=GRADUAL_WIDTH: sea(n, d, "abrupt", seed=seed),
    "twod_abrupt": lambda seed, n, d, width=GRADUAL_WIDTH: two_d(n, d, "abrupt", seed=seed),
    "cda_stationary": lambda seed, n, d, width=GRADUAL_WIDTH: concept_drift_agrawal(n, d, seed=seed),
}
DRIFT_STREAMS = ["agrawal_abrupt", "agrawal_gradual", "sea_abrupt", "twod_abrupt"]
CONTROL_STREAMS = ["cda_stationary"]
