"""A simulated monkey reaching to 8 targets, recorded by a 96-electrode array.

Everything here is simulated, not recorded: the hand moves in a smooth reach, and each electrode
sees one neuron whose firing rate follows the hand's velocity (cosine tuning, Georgopoulos 1982).
Each electrode's voltage is sampled 30,000 times a second: noise plus a spike's shape each time
its neuron fires. The point is to give the GPU the same kind of data, at the same rate, as a real
implant's amplifier.
"""
import numpy as np

FS, BIN, CH = 30000, 600, 96          # samples per second; 600 samples = 20 ms; electrodes
TRIAL_BINS = 50                       # 1 s per reach: 0.2 s still, 0.6 s reach, 0.2 s hold
THRESH, NOISE, CLIP = -40, 10, 200    # threshold = -4 x noise RMS; voltage kept within +-200 (uV)


def reach(angle):
    """Hand velocity (cm/s) for every sample of one trial: a minimum-jerk reach of 10 cm."""
    t = np.arange(TRIAL_BINS * BIN) / FS
    s = np.clip((t - .2) / .6, 0, 1)
    speed = 10 / .6 * 30 * s ** 2 * (1 - s) ** 2
    return np.stack([speed * np.cos(angle), speed * np.sin(angle)], 1)


def neurons(seed=0):
    rng = np.random.default_rng(seed)
    return {"pd": rng.uniform(0, 2 * np.pi, CH), "base": rng.uniform(5, 25, CH), "gain": rng.uniform(1, 3, CH),
            "amp": rng.uniform(70, 140, CH)}


def record(vel, nrn, rng):
    """Voltage (CH x samples, integer uV), one sample before the trial included at index 0."""
    n = len(vel)
    rate = nrn["base"][:, None] + nrn["gain"][:, None] * (vel[:, 0] * np.cos(nrn["pd"])[:, None] + vel[:, 1] * np.sin(nrn["pd"])[:, None])
    fire = rng.random((CH, n)) < np.clip(rate, 0, None) / FS
    wave = np.concatenate([-np.sin(np.linspace(0, np.pi, 9)), .35 * np.sin(np.linspace(0, np.pi, 21))])   # 1 ms
    v = rng.normal(0, NOISE, (CH, n + 1 + len(wave)))
    for c in range(CH):
        for t in np.flatnonzero(fire[c]):
            v[c, t + 1:t + 1 + len(wave)] += nrn["amp"][c] * wave
    return np.clip(np.round(v[:, :n + 1]), -CLIP, CLIP).astype(int), fire


def below(v): return 1 - (v - THRESH + 256) // 256          # 1 when v < THRESH; never divides a negative number


def counts(v):
    """Threshold crossings per channel per 20 ms bin: exactly what detect.asm computes."""
    b = below(v); cross = b[:, 1:] * (1 - b[:, :-1])
    return cross.reshape(CH, -1, BIN).sum(2).T                 # bins x CH
