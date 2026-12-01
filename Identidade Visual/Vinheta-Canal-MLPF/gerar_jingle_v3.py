"""
Gerador do Jingle V3 (Masterizado) - Canal Mais Leads, Por Favor (MLPF)
4.5s | 48kHz Estéreo | Tom: Fá Maior (Fmaj9) — alinhado ao tom exato do vocal original!

Refinamentos da V3 após auditoria de áudio:
1. Harmonia coral de "Mais Leads" ainda mais pura e angelical (Fá Maior aberto + oitava shimmer).
2. Micro-ducking elegante na cama instrumental em 2.80s-3.35s para o "por favor!" respirar.
3. "por favor!" sem terça paralela fora da escala: usa dobra estéreo coral + oitava aguda sutil
   + filtro musical aveludado + sininho/marimba cristalino colado nas 3 sílabas.
"""

import math
import os
import subprocess
import tempfile
import wave
import numpy as np
from scipy import signal

SR = 48000
DUR = 4.5
N = int(SR * DUR)

BASE_DIR = r"c:\Users\PC\Antigravity\ss-Mais-Leads-Por-Favor\Identidade Visual\Vinheta-Canal-MLPF"
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
VOCAL_SRC = os.path.join(ASSETS_DIR, "vocal_original_ref.wav")
OUT_WAV = os.path.join(ASSETS_DIR, "jingle_mlpf_v3_4.5s.wav")


def note_freq(midi):
    return 440.0 * (2.0 ** ((midi - 69) / 12.0))


def read_wav_mono(path):
    with wave.open(path, "rb") as wf:
        sr = wf.getframerate()
        ch = wf.getnchannels()
        data = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float64) / 32768.0
        if ch > 1:
            data = data.reshape(-1, ch).mean(axis=1)
    assert sr == SR, f"Expected {SR}, got {sr}"
    return data


def write_wav_mono(path, arr):
    pcm = (np.clip(arr, -1.0, 1.0) * 32767.0).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def rubberband_shift(arr, semitones=0.0, tempo=1.0, formant_preserve=True):
    pitch_ratio = 2.0 ** (semitones / 12.0)
    formant_opt = "preserved" if formant_preserve else "shifted"
    with tempfile.TemporaryDirectory() as td:
        in_p = os.path.join(td, "in.wav")
        out_p = os.path.join(td, "out.wav")
        write_wav_mono(in_p, arr)
        af = f"rubberband=pitch={pitch_ratio:.6f}:tempo={tempo:.6f}:formant={formant_opt}:transients=smooth:pitchq=quality"
        cmd = [
            "ffmpeg", "-y", "-loglevel", "error",
            "-i", in_p,
            "-af", af,
            "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le",
            out_p,
        ]
        subprocess.run(cmd, check=True)
        return read_wav_mono(out_p)


def apply_fade(arr, fade_in_s=0.04, fade_out_s=0.06):
    out = arr.copy()
    fi = min(len(out), max(1, int(fade_in_s * SR)))
    fo = min(len(out), max(1, int(fade_out_s * SR)))
    out[:fi] *= np.sin(np.linspace(0, np.pi / 2, fi)) ** 2
    out[-fo:] *= np.cos(np.linspace(0, np.pi / 2, fo)) ** 2
    return out


def butter_filter(arr, low=None, high=None, order=3):
    nyq = SR / 2.0
    if low and high:
        b, a = signal.butter(order, [low / nyq, high / nyq], btype="band")
    elif low:
        b, a = signal.butter(order, low / nyq, btype="high")
    elif high:
        b, a = signal.butter(order, high / nyq, btype="low")
    else:
        return arr
    return signal.filtfilt(b, a, arr)


def soften_consonants_and_smear(arr, high_cut=1750, smear=True):
    """Remove dicção seca de fala mantendo a melodia humana derretida em coral."""
    x = butter_filter(arr, low=230, high=high_cut, order=3)
    env = np.abs(signal.hilbert(x))
    b_e, a_e = signal.butter(2, 18.0 / (SR / 2.0), btype="low")
    smooth_env = signal.filtfilt(b_e, a_e, env)
    x = x / (1.0 + 1.6 * smooth_env)

    if smear:
        diff = x.copy() * 0.58
        for d_ms, g in [(11, 0.34), (22, 0.28), (35, 0.22), (51, 0.16)]:
            d = int(d_ms * 0.001 * SR)
            if d < len(x):
                diff[d:] += x[:-d] * g
        x = diff

    peak = np.max(np.abs(x)) + 1e-9
    return x / peak


def add_cathedral_reverb(left, right, wet_gain=0.68, decay=0.82):
    ir_len = int(2.2 * SR)
    rng_l = np.random.default_rng(101)
    rng_r = np.random.default_rng(202)
    t_ir = np.arange(ir_len) / SR

    env = (1.0 - np.exp(-t_ir / 0.032)) * np.exp(-t_ir / (0.85 * decay))
    ir_l = rng_l.normal(0, 1, ir_len) * env
    ir_r = rng_r.normal(0, 1, ir_len) * env

    ir_l = butter_filter(ir_l, low=220, high=3800, order=2)
    ir_r = butter_filter(ir_r, low=220, high=3800, order=2)

    norm = math.sqrt(np.sum(ir_l ** 2)) + 1e-9
    ir_l /= norm
    ir_r /= norm

    conv_l = signal.fftconvolve(left, ir_l, mode="full")[: len(left)]
    conv_r = signal.fftconvolve(right, ir_r, mode="full")[: len(right)]

    wet_l = conv_l * 0.78 + conv_r * 0.22
    wet_r = conv_r * 0.78 + conv_l * 0.22

    return left + wet_l * wet_gain, right + wet_r * wet_gain


def place_stereo(L, R, seg, t_start, gain=1.0, pan=0.0):
    idx0 = int(round(t_start * SR))
    if idx0 >= N:
        return
    seg_end = min(len(seg), N - idx0)
    if seg_end <= 0:
        return
    gl = math.sqrt(0.5 * (1.0 - pan)) * gain
    gr = math.sqrt(0.5 * (1.0 + pan)) * gain
    L[idx0 : idx0 + seg_end] += seg[:seg_end] * gl
    R[idx0 : idx0 + seg_end] += seg[:seg_end] * gr


def synth_warm_celestial_pad(t_start, dur, midi_notes, amp=0.14):
    idx0 = int(t_start * SR)
    n_len = min(N - idx0, int(dur * SR))
    tt = np.arange(n_len) / SR
    pad_l = np.zeros(n_len)
    pad_r = np.zeros(n_len)

    env = np.ones(n_len)
    a = min(n_len, int(0.45 * SR))
    r = min(n_len, int(0.95 * SR))
    env[:a] = np.sin(np.linspace(0, np.pi / 2, a)) ** 2
    env[-r:] = np.cos(np.linspace(0, np.pi / 2, r)) ** 2

    for i, mn in enumerate(midi_notes):
        f0 = note_freq(mn)
        f_l = f0 * (2.0 ** (-2.5 / 1200.0))
        f_r = f0 * (2.0 ** (+2.5 / 1200.0))
        ph_l = 2 * np.pi * f_l * tt + (i * 0.7)
        ph_r = 2 * np.pi * f_r * tt + (i * 1.1)

        w_l = 1.0 * np.sin(ph_l) + 0.24 * np.sin(2 * ph_l) + 0.08 * np.sin(3 * ph_l)
        w_r = 1.0 * np.sin(ph_r) + 0.24 * np.sin(2 * ph_r) + 0.08 * np.sin(3 * ph_r)

        weight = 1.0 / (len(midi_notes) ** 0.65)
        pad_l += w_l * weight
        pad_r += w_r * weight

    pad_l = butter_filter(pad_l, low=90, high=2100, order=2) * env * amp
    pad_r = butter_filter(pad_r, low=90, high=2100, order=2) * env * amp

    L = np.zeros(N)
    R = np.zeros(N)
    L[idx0 : idx0 + n_len] = pad_l
    R[idx0 : idx0 + n_len] = pad_r
    return L, R


def synth_celesta_harp(t_start, midi_note, dur=1.6, amp=0.14, pan=0.0):
    idx0 = int(t_start * SR)
    n_len = min(N - idx0, int(dur * SR))
    if n_len <= 0:
        return np.zeros(N), np.zeros(N)
    tt = np.arange(n_len) / SR
    f = note_freq(midi_note)
    sig = (
        1.0 * np.sin(2 * np.pi * f * tt) * np.exp(-2.8 * tt)
        + 0.32 * np.sin(2 * np.pi * 2 * f * tt) * np.exp(-5.5 * tt)
        + 0.12 * np.sin(2 * np.pi * 3 * f * tt) * np.exp(-9.0 * tt)
        + 0.06 * np.sin(2 * np.pi * 4 * f * tt) * np.exp(-13.0 * tt)
    )
    att = min(n_len, int(0.010 * SR))
    sig[:att] *= np.linspace(0, 1, att)
    sig *= amp

    L = np.zeros(N)
    R = np.zeros(N)
    place_stereo(L, R, sig, t_start, gain=1.0, pan=pan)
    return L, R


def synth_playful_marimba(t_start, midi_note, dur=0.22, amp=0.22, pan=0.0):
    idx0 = int(t_start * SR)
    n_len = min(N - idx0, int(dur * SR))
    if n_len <= 0:
        return np.zeros(N), np.zeros(N)
    tt = np.arange(n_len) / SR
    f0 = note_freq(midi_note)
    sig = (
        1.0 * np.sin(2 * np.pi * f0 * tt) * np.exp(-11.0 * tt)
        + 0.28 * np.sin(2 * np.pi * 2 * f0 * tt) * np.exp(-18.0 * tt)
        + 0.15 * np.sin(2 * np.pi * 4 * f0 * tt) * np.exp(-28.0 * tt)
    )
    att = min(n_len, int(0.004 * SR))
    sig[:att] *= np.linspace(0, 1, att)
    sig *= amp

    L = np.zeros(N)
    R = np.zeros(N)
    place_stereo(L, R, sig, t_start, gain=1.0, pan=pan)
    return L, R


def build_jingle_v3():
    print("1/4 Segmentando vocal original...")
    raw = read_wav_mono(VOCAL_SRC)
    clip_a = apply_fade(raw[int(0.12 * SR) : int(2.38 * SR)], 0.04, 0.14)
    clip_b = apply_fade(raw[int(2.46 * SR) : int(3.06 * SR)], 0.02, 0.06)

    print("2/4 Montando coro celestial cristalino em Fá Maior ('Mais Leads')...")
    # Afinado exato para Fá Maior (A4=440Hz -> C5 -> A4)
    a_center = soften_consonants_and_smear(rubberband_shift(clip_a, semitones=-0.18, tempo=0.97, formant_preserve=True), high_cut=1850)
    a_left   = soften_consonants_and_smear(rubberband_shift(clip_a, semitones=-0.25, tempo=0.97, formant_preserve=True), high_cut=1700)
    a_right  = soften_consonants_and_smear(rubberband_shift(clip_a, semitones=-0.11, tempo=0.97, formant_preserve=True), high_cut=1700)
    # Harmonia pura em Fá6/9 (+5st = D5->F5->D5) + Shimmer oitava (+12st) + corpo suave (-12st)
    a_fifth  = soften_consonants_and_smear(rubberband_shift(clip_a, semitones=+4.82, tempo=0.97, formant_preserve=True), high_cut=1650)
    a_oct_hi = soften_consonants_and_smear(rubberband_shift(clip_a, semitones=+11.82, tempo=0.97, formant_preserve=False), high_cut=2600)
    a_oct_lo = soften_consonants_and_smear(rubberband_shift(clip_a, semitones=-12.18, tempo=0.97, formant_preserve=True), high_cut=1100)

    choir_L = np.zeros(N)
    choir_R = np.zeros(N)
    t_choir = 0.56

    place_stereo(choir_L, choir_R, a_center, t_choir + 0.000, gain=0.28, pan=0.00)
    place_stereo(choir_L, choir_R, a_left,   t_choir + 0.013, gain=0.22, pan=-0.55)
    place_stereo(choir_L, choir_R, a_right,  t_choir + 0.021, gain=0.22, pan=+0.55)
    place_stereo(choir_L, choir_R, a_fifth,  t_choir + 0.017, gain=0.16, pan=-0.30)
    place_stereo(choir_L, choir_R, a_oct_hi, t_choir + 0.026, gain=0.14, pan=+0.25)
    place_stereo(choir_L, choir_R, a_oct_lo, t_choir + 0.009, gain=0.11, pan=0.00)

    choir_L_wet, choir_R_wet = add_cathedral_reverb(choir_L, choir_R, wet_gain=1.08, decay=0.92)
    # 34% dry + 66% nuvem celestial: dá pra sentir o vocal sutilmente cantando dentro da música!
    choir_L = choir_L * 0.34 + choir_L_wet * 0.66
    choir_R = choir_R * 0.34 + choir_R_wet * 0.66

    print("3/4 Montando 'por favor!' musicalizado, limpo e simpático...")
    # Sem terça fora da escala! Uníssono estéreo + leve efeito 'dreamy musical' + oitava sutil
    b_mid = rubberband_shift(clip_b, semitones=-0.10, tempo=1.04, formant_preserve=True)
    b_mid_soft = soften_consonants_and_smear(b_mid, high_cut=2050, smear=False)
    b_l = soften_consonants_and_smear(rubberband_shift(clip_b, semitones=-0.20, tempo=1.04, formant_preserve=True), high_cut=1900, smear=False)
    b_r = soften_consonants_and_smear(rubberband_shift(clip_b, semitones=+0.00, tempo=1.04, formant_preserve=True), high_cut=1900, smear=False)
    # Oitava aguda bem etérea (estilo fadinha/sino vocal, zero atrito harmônico!)
    b_oct = soften_consonants_and_smear(rubberband_shift(clip_b, semitones=+11.90, tempo=1.04, formant_preserve=False), high_cut=3200, smear=True)

    pf_L = np.zeros(N)
    pf_R = np.zeros(N)
    t_pf = 2.82
    place_stereo(pf_L, pf_R, b_mid_soft, t_pf + 0.000, gain=0.31, pan=0.00)
    place_stereo(pf_L, pf_R, b_l,        t_pf + 0.012, gain=0.20, pan=-0.42)
    place_stereo(pf_L, pf_R, b_r,        t_pf + 0.018, gain=0.20, pan=+0.42)
    place_stereo(pf_L, pf_R, b_oct,      t_pf + 0.010, gain=0.10, pan=0.00)
    # Micro-eco estéreo fofo
    place_stereo(pf_L, pf_R, b_mid_soft, t_pf + 0.140, gain=0.08, pan=+0.48)
    place_stereo(pf_L, pf_R, b_mid_soft, t_pf + 0.275, gain=0.04, pan=-0.48)
    pf_L, pf_R = add_cathedral_reverb(pf_L, pf_R, wet_gain=0.52, decay=0.45)

    # BASE INSTRUMENTAL CELESTIAL (Fá Maior 9 — 100% luminosa!)
    inst_L = np.zeros(N)
    inst_R = np.zeros(N)

    t = np.arange(N) / SR
    rng = np.random.default_rng(7)
    noise = rng.normal(0, 1, N)
    whoosh = butter_filter(noise, low=400, high=2400, order=2) * np.exp(-((t - 0.62) / 0.10) ** 2) * 0.11
    inst_L += whoosh
    inst_R += whoosh

    idx_pop = int(0.66 * SR)
    n_pop = int(0.20 * SR)
    tp = np.arange(n_pop) / SR
    f_pop = 175.0 * np.exp(-20.0 * tp) + 65.0
    pop_sig = np.sin(2 * np.pi * np.cumsum(f_pop) / SR) * np.exp(-15.0 * tp) * 0.17
    inst_L[idx_pop : idx_pop + n_pop] += pop_sig
    inst_R[idx_pop : idx_pop + n_pop] += pop_sig

    # Pad Celestial Fmaj9 estável e quente
    pl, pr = synth_warm_celestial_pad(0.45, 3.85, [53, 60, 65, 69, 72, 79], amp=0.21)
    inst_L += pl
    inst_R += pr

    # Harpa / Celesta em Fá Pentatônico Maior (0.60s -> 1.52s)
    arp_notes = [
        (0.60, 65, -0.40, 0.13),  # F4
        (0.71, 67, -0.25, 0.13),  # G4
        (0.82, 69, -0.10, 0.14),  # A4
        (0.94, 72,  0.08, 0.14),  # C5
        (1.07, 74,  0.22, 0.13),  # D5
        (1.21, 77,  0.35, 0.14),  # F5
        (1.36, 79,  0.18, 0.12),  # G5
        (1.52, 81,  0.00, 0.13),  # A5
    ]
    for ts, mn, pan, am in arp_notes:
        hl, hr = synth_celesta_harp(ts, mn, dur=1.8, amp=am, pan=pan)
        inst_L += hl
        inst_R += hr

    # Marimba/Bell fofinha emoldurando as 3 sílabas do "por-fa-vor!" (2.85s - 3.13s)
    for ts, mn, pan, am in [
        (2.85, 76, -0.22, 0.17),  # E5
        (2.98, 74,  0.00, 0.18),  # D5
        (3.11, 77,  0.22, 0.25),  # F5 (resolução alegre na tônica!)
    ]:
        ml, mr = synth_playful_marimba(ts, mn, dur=0.28, amp=am, pan=pan)
        inst_L += ml
        inst_R += mr

    # Acorde final de brilho no encaixe do MLPF (3.24s - 4.45s)
    for mn, pan, am in [(53, 0.0, 0.10), (65, -0.28, 0.10), (69, 0.28, 0.10), (72, -0.15, 0.10), (77, 0.15, 0.09)]:
        hl, hr = synth_celesta_harp(3.24, mn, dur=1.25, amp=am, pan=pan)
        inst_L += hl
        inst_R += hr

    inst_L, inst_R = add_cathedral_reverb(inst_L, inst_R, wet_gain=0.42, decay=0.70)

    # Micro-ducking suave (abaixa 3.5dB no instrumental + coro durante o "por favor!" em 2.80s-3.32s)
    duck = np.ones(N)
    d_center = 3.04
    duck -= 0.34 * np.exp(-((t - d_center) / 0.26) ** 4)

    print("4/4 Mixando e masterizando V3...")
    L = (inst_L * 0.90 + choir_L * 1.15) * duck + pf_L * 1.05
    R = (inst_R * 0.90 + choir_R * 1.15) * duck + pf_R * 1.05

    fade_n = int(0.35 * SR)
    fade = np.cos(np.linspace(0, np.pi / 2, fade_n)) ** 2
    L[-fade_n:] *= fade
    R[-fade_n:] *= fade

    peak = max(np.max(np.abs(L)), np.max(np.abs(R))) + 1e-9
    gain = 0.88 / peak
    L = np.tanh(L * gain * 1.04) * 0.94
    R = np.tanh(R * gain * 1.04) * 0.94

    stereo = np.column_stack([L, R])
    pcm = (np.clip(stereo, -1.0, 1.0) * 32767.0).astype(np.int16)

    with wave.open(OUT_WAV, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    print("CONCLUIDO:", OUT_WAV)


if __name__ == "__main__":
    build_jingle_v3()
