"""
Gerador do Jingle V4 (Híbrido: Abertura Celestial V3 + Quebra Total Brincalhona V1)
4.5s | 48kHz Estéreo | Tom: Fá Maior (Fmaj9)

Estrutura pensada para máxima quebra de tom:
- PARTE 1 (0.00s - 2.76s): Abertura 100% celestial/divina (Fá Maior 9 + harpa pentatônica +
  coro vocal diluído de "Maiiis Leeeads..." em reverb de catedral).
- QUEBRA DE TOM (2.74s - 2.83s): Corte rápido e limpo na sinfonia/reverb celestial (zera o palco!).
- PARTE 2 (2.83s - 4.50s): Entra SECO e divertido! As batidinhas saltitantes estilo V1
  (synth_playful_pop com pitch-up fofo + snap/pluck percussivo) sincronizadas com o vocal
  "por favor!" bem musicalizado e esperto, fechando com um acorde curto e limpo no MLPF.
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
OUT_WAV = os.path.join(ASSETS_DIR, "jingle_mlpf_v4_4.5s.wav")


def note_freq(midi):
    return 440.0 * (2.0 ** ((midi - 69) / 12.0))


def read_wav_mono(path):
    with wave.open(path, "rb") as wf:
        sr = wf.getframerate()
        ch = wf.getnchannels()
        data = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float64) / 32768.0
        if ch > 1:
            data = data.reshape(-1, ch).mean(axis=1)
    assert sr == SR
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


def synth_warm_celestial_pad(t_start, dur, midi_notes, amp=0.22):
    idx0 = int(t_start * SR)
    n_len = min(N - idx0, int(dur * SR))
    tt = np.arange(n_len) / SR
    pad_l = np.zeros(n_len)
    pad_r = np.zeros(n_len)

    env = np.ones(n_len)
    a = min(n_len, int(0.42 * SR))
    r = min(n_len, int(0.18 * SR))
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


def synth_celesta_harp(t_start, midi_note, dur=1.4, amp=0.14, pan=0.0):
    idx0 = int(t_start * SR)
    n_len = min(N - idx0, int(dur * SR))
    if n_len <= 0:
        return np.zeros(N), np.zeros(N)
    tt = np.arange(n_len) / SR
    f = note_freq(midi_note)
    sig = (
        1.0 * np.sin(2 * np.pi * f * tt) * np.exp(-3.0 * tt)
        + 0.34 * np.sin(2 * np.pi * 2 * f * tt) * np.exp(-5.8 * tt)
        + 0.14 * np.sin(2 * np.pi * 3 * f * tt) * np.exp(-9.5 * tt)
        + 0.06 * np.sin(2 * np.pi * 4 * f * tt) * np.exp(-14.0 * tt)
    )
    att = min(n_len, int(0.008 * SR))
    sig[:att] *= np.linspace(0, 1, att)
    sig *= amp

    L = np.zeros(N)
    R = np.zeros(N)
    place_stereo(L, R, sig, t_start, gain=1.0, pan=pan)
    return L, R


def synth_playful_pop_v1(t_start, midi_note, dur=0.22, amp=0.34, pan=0.0, add_click=True):
    """
    A EXATA batidinha saltitante e divertida da V1 (com pitch-up fofo + mini wood-pop percussivo)
    para dar a quebra total de tom!
    """
    idx0 = int(t_start * SR)
    n_len = min(N - idx0, int(dur * SR))
    if n_len <= 0:
        return np.zeros(N), np.zeros(N)
    tt = np.arange(n_len) / SR
    f0 = note_freq(midi_note)
    # Pitch-up fofo e saltitante no ataque (assinatura brincalhona da V1!)
    f_arr = f0 * (1.0 - 0.05 * np.exp(-48.0 * tt))
    phase = 2 * np.pi * np.cumsum(f_arr) / SR
    sig = (
        1.0 * np.sin(phase) * np.exp(-11.5 * tt)
        + 0.38 * np.sin(2 * phase) * np.exp(-17.5 * tt)
        + 0.22 * np.sin(4 * phase) * np.exp(-26.0 * tt)
    )
    if add_click:
        # Micro-batidinha seca tipo woodblock/snap no ataque para dar punch de quebra!
        f_click = 920.0 * np.exp(-90.0 * tt) + 280.0
        click = np.sin(2 * np.pi * np.cumsum(f_click) / SR) * np.exp(-85.0 * tt) * 0.22
        sig += click

    att = min(n_len, int(0.003 * SR))
    sig[:att] *= np.linspace(0, 1, att)
    sig *= amp

    L = np.zeros(N)
    R = np.zeros(N)
    place_stereo(L, R, sig, t_start, gain=1.0, pan=pan)
    return L, R


def synth_punchy_bass_pop(t_start, midi_note, dur=0.18, amp=0.20):
    """Pequeno toque de baixo pluck seco acompanhando a quebra brincalhona."""
    idx0 = int(t_start * SR)
    n_len = min(N - idx0, int(dur * SR))
    if n_len <= 0:
        return np.zeros(N), np.zeros(N)
    tt = np.arange(n_len) / SR
    f0 = note_freq(midi_note)
    sig = (
        1.0 * np.sin(2 * np.pi * f0 * tt) * np.exp(-13.0 * tt)
        + 0.35 * np.sin(2 * np.pi * 2 * f0 * tt) * np.exp(-22.0 * tt)
    )
    att = min(n_len, int(0.004 * SR))
    sig[:att] *= np.linspace(0, 1, att)
    sig *= amp
    L = np.zeros(N)
    R = np.zeros(N)
    L[idx0 : idx0 + n_len] = sig
    R[idx0 : idx0 + n_len] = sig
    return L, R


def build_jingle_v4():
    print("1/4 Preparando Parte 1 CELESTIAL (V3)...")
    raw = read_wav_mono(VOCAL_SRC)
    clip_a = apply_fade(raw[int(0.12 * SR) : int(2.34 * SR)], 0.04, 0.14)
    clip_b = apply_fade(raw[int(2.46 * SR) : int(3.04 * SR)], 0.015, 0.05)

    # Coro celestial cristalino em Fá Maior ("Maiiis Leeeads...")
    a_center = soften_consonants_and_smear(rubberband_shift(clip_a, semitones=-0.18, tempo=1.00, formant_preserve=True), high_cut=1850)
    a_left   = soften_consonants_and_smear(rubberband_shift(clip_a, semitones=-0.25, tempo=1.00, formant_preserve=True), high_cut=1700)
    a_right  = soften_consonants_and_smear(rubberband_shift(clip_a, semitones=-0.11, tempo=1.00, formant_preserve=True), high_cut=1700)
    a_fifth  = soften_consonants_and_smear(rubberband_shift(clip_a, semitones=+4.82, tempo=1.00, formant_preserve=True), high_cut=1650)
    a_oct_hi = soften_consonants_and_smear(rubberband_shift(clip_a, semitones=+11.82, tempo=1.00, formant_preserve=False), high_cut=2600)
    a_oct_lo = soften_consonants_and_smear(rubberband_shift(clip_a, semitones=-12.18, tempo=1.00, formant_preserve=True), high_cut=1100)

    choir_L = np.zeros(N)
    choir_R = np.zeros(N)
    t_choir = 0.54

    place_stereo(choir_L, choir_R, a_center, t_choir + 0.000, gain=0.28, pan=0.00)
    place_stereo(choir_L, choir_R, a_left,   t_choir + 0.013, gain=0.22, pan=-0.55)
    place_stereo(choir_L, choir_R, a_right,  t_choir + 0.021, gain=0.22, pan=+0.55)
    place_stereo(choir_L, choir_R, a_fifth,  t_choir + 0.017, gain=0.16, pan=-0.30)
    place_stereo(choir_L, choir_R, a_oct_hi, t_choir + 0.026, gain=0.14, pan=+0.25)
    place_stereo(choir_L, choir_R, a_oct_lo, t_choir + 0.009, gain=0.11, pan=0.00)

    choir_L_wet, choir_R_wet = add_cathedral_reverb(choir_L, choir_R, wet_gain=1.08, decay=0.88)
    choir_L = choir_L * 0.34 + choir_L_wet * 0.66
    choir_R = choir_R * 0.34 + choir_R_wet * 0.66

    # Cama celestial da Parte 1 (encerra antes da quebra!)
    p1_L = np.zeros(N)
    p1_R = np.zeros(N)

    t = np.arange(N) / SR
    rng = np.random.default_rng(7)
    noise = rng.normal(0, 1, N)
    whoosh = butter_filter(noise, low=400, high=2400, order=2) * np.exp(-((t - 0.60) / 0.10) ** 2) * 0.11
    p1_L += whoosh
    p1_R += whoosh

    idx_pop = int(0.65 * SR)
    n_pop = int(0.20 * SR)
    tp = np.arange(n_pop) / SR
    f_pop = 175.0 * np.exp(-20.0 * tp) + 65.0
    pop_sig = np.sin(2 * np.pi * np.cumsum(f_pop) / SR) * np.exp(-15.0 * tp) * 0.17
    p1_L[idx_pop : idx_pop + n_pop] += pop_sig
    p1_R[idx_pop : idx_pop + n_pop] += pop_sig

    # Pad celestial dura APENAS até 2.74s!
    pl, pr = synth_warm_celestial_pad(0.45, 2.30, [53, 60, 65, 69, 72, 79], amp=0.22)
    p1_L += pl
    p1_R += pr

    # Harpa celestial luminosa abrindo o céu (0.58s -> 1.48s)
    arp_notes = [
        (0.58, 65, -0.40, 0.13),  # F4
        (0.69, 67, -0.25, 0.13),  # G4
        (0.80, 69, -0.10, 0.14),  # A4
        (0.92, 72,  0.08, 0.14),  # C5
        (1.05, 74,  0.22, 0.13),  # D5
        (1.19, 77,  0.35, 0.14),  # F5
        (1.34, 79,  0.18, 0.12),  # G5
        (1.48, 81,  0.00, 0.13),  # A5
    ]
    for ts, mn, pan, am in arp_notes:
        hl, hr = synth_celesta_harp(ts, mn, dur=1.55, amp=am, pan=pan)
        p1_L += hl
        p1_R += hr

    p1_L, p1_R = add_cathedral_reverb(p1_L, p1_R, wet_gain=0.45, decay=0.68)

    # ============================================================
    # A GRANDE QUEBRA DE TOM (2.68s -> 2.80s):
    # Corta TODA a sinfonia + reverb celestial de forma limpa e rápida
    # para criar um micro-vácuo cômico antes das batidinhas entrarem!
    # ============================================================
    part1_L = p1_L * 0.90 + choir_L * 1.15
    part1_R = p1_R * 0.90 + choir_R * 1.15

    cut_start = int(2.68 * SR)
    cut_end = int(2.81 * SR)
    gate = np.ones(N)
    gate[cut_start:cut_end] = np.cos(np.linspace(0, np.pi / 2, cut_end - cut_start)) ** 2
    gate[cut_end:] = 0.0
    part1_L *= gate
    part1_R *= gate

    print("2/4 Construindo Parte 2 — QUEBRA TOTAL BRINCALHONA estilo V1 ('pá-pá-pá-PÁ!')...")
    p2_L = np.zeros(N)
    p2_R = np.zeros(N)

    # Sequência saltitante e divertida estilo V1 (4 batidinhas rápidas em Fá Maior: pá-pá-pá-PÁ!):
    # 2.84s ("por-"), 2.96s ("-fa-"), 3.08s ("-vo-"), 3.21s ("-OR!" agudinho fechando no MLPF!)
    playful_seq = [
        (2.84, 77, 0.14, 0.30, -0.25, True),   # F5  - pá
        (2.96, 79, 0.14, 0.32, -0.08, True),   # G5  - pá
        (3.08, 81, 0.15, 0.34, +0.10, True),   # A5  - pá
        (3.21, 89, 0.42, 0.42, +0.22, True),   # F6! - PÁ!! (agudo saltitante estilo V1!)
    ]
    for ts, mn, dr, am, pan, clk in playful_seq:
        ql, qr = synth_playful_pop_v1(ts, mn, dur=dr, amp=am, pan=pan, add_click=clk)
        p2_L += ql
        p2_R += qr

    # Baixinho pluck seco e divertido acompanhando o ritmo da quebra (staccato pop!)
    for ts, mn, am in [
        (2.84, 53, 0.16),  # F3
        (2.96, 55, 0.16),  # G3
        (3.08, 57, 0.17),  # A3
        (3.21, 53, 0.24),  # F3 (punch final!)
    ]:
        bl, br = synth_punchy_bass_pop(ts, mn, dur=0.16, amp=am)
        p2_L += bl
        p2_R += br

    # Toquezinho final limpo e seco de assinatura no encaixe do MLPF (3.21s - 3.95s)
    # Sem sinfonia longa — só um acorde pluck curto, brilhante e feliz!
    for mn, pan, am in [(65, -0.28, 0.12), (69, 0.28, 0.12), (72, -0.15, 0.11), (77, 0.15, 0.11)]:
        hl, hr = synth_celesta_harp(3.21, mn, dur=0.95, amp=am, pan=pan)
        p2_L += hl
        p2_R += hr

    print("3/4 Encaixando o vocal 'por favor!' bem sequinho e musicalizado em cima das batidinhas...")
    # Vocalzinho "por favor!" rapidinho, musicalizado (sem fala crua e SEM reverb de igreja!),
    # colado nas batidinhas da quebra!
    b_mid = rubberband_shift(clip_b, semitones=-0.08, tempo=1.08, formant_preserve=True)
    b_soft = soften_consonants_and_smear(b_mid, high_cut=2150, smear=False)
    b_l = soften_consonants_and_smear(rubberband_shift(clip_b, semitones=-0.16, tempo=1.08, formant_preserve=True), high_cut=1950, smear=False)
    b_r = soften_consonants_and_smear(rubberband_shift(clip_b, semitones=+0.02, tempo=1.08, formant_preserve=True), high_cut=1950, smear=False)
    b_hi = soften_consonants_and_smear(rubberband_shift(clip_b, semitones=+11.92, tempo=1.08, formant_preserve=False), high_cut=3200, smear=False)

    pf_L = np.zeros(N)
    pf_R = np.zeros(N)
    t_pf = 2.83
    place_stereo(pf_L, pf_R, b_soft, t_pf + 0.000, gain=0.27, pan=0.00)
    place_stereo(pf_L, pf_R, b_l,    t_pf + 0.010, gain=0.17, pan=-0.38)
    place_stereo(pf_L, pf_R, b_r,    t_pf + 0.016, gain=0.17, pan=+0.38)
    place_stereo(pf_L, pf_R, b_hi,   t_pf + 0.006, gain=0.09, pan=0.00)

    # Apenas uma salinha bem curtinha na Parte 2 (ZERO reverb longo de igreja, para manter o contraste seco!)
    p2_mix_L = p2_L + pf_L * 1.00
    p2_mix_R = p2_R + pf_R * 1.00
    p2_mix_L, p2_mix_R = add_cathedral_reverb(p2_mix_L, p2_mix_R, wet_gain=0.16, decay=0.22)

    print("4/4 Unindo Parte 1 (Celestial) + Quebra + Parte 2 (Pop Brincalhão)...")
    L = part1_L + p2_mix_L * 1.05
    R = part1_R + p2_mix_R * 1.05

    fade_n = int(0.25 * SR)
    fade = np.cos(np.linspace(0, np.pi / 2, fade_n)) ** 2
    L[-fade_n:] *= fade
    R[-fade_n:] *= fade

    peak = max(np.max(np.abs(L)), np.max(np.abs(R))) + 1e-9
    gain = 0.89 / peak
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
    build_jingle_v4()
