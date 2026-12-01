"""
Gerador do Jingle V5 - Canal Mais Leads, Por Favor (MLPF)
4.5s | 48kHz Estéreo | Tom: Fá Maior (Fmaj9)

Combina o melhor de tudo que foi aprovado + VOCAL REAL PROTAGONISTA E MUSICALIZADO:
- Parte 1 (0.00s - 2.75s): Abertura celestial luminosa (Fá Maior + harpa da V4) com o vocal
  "Maiiis Leeeads..." BEM AUDÍVEL no centro em estilo coral angelical (clareza vocal preservada
  até 4.4kHz + harmonias celestiais + reverb de catedral abraçando sem esconder a voz!).
- Quebra de Tom (2.70s - 2.80s): Corte limpo da sinfonia e reverb celestial.
- Parte 2 (2.82s - 4.50s): Quebra brincalhona estilo V1! Vocal "por favor!" NÍTIDO, rápido e
  engraçadinho em primeiro plano, sincronizado no milissegundo com as batidinhas saltitantes
  estilo V1 ("pá-pá-pá...") e fechando no "PÁ!" agudo feliz no encaixe do MLPF (3.26s).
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

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
VOCAL_OGG = os.path.join(ASSETS_DIR, "vocal_original_ref.ogg")
VOCAL_SRC = os.path.join(ASSETS_DIR, "vocal_original_ref.wav")
OUT_WAV = os.path.join(ASSETS_DIR, "jingle_mlpf_v5_4.5s.wav")


def ensure_vocal_wav():
    """Converte automaticamente vocal_original_ref.ogg -> .wav caso o .wav não exista (ex: após git pull)."""
    if not os.path.exists(VOCAL_SRC) and os.path.exists(VOCAL_OGG):
        cmd = [
            "ffmpeg", "-y", "-loglevel", "error",
            "-i", VOCAL_OGG,
            "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le",
            VOCAL_SRC,
        ]
        subprocess.run(cmd, check=True)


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


def apply_fade(arr, fade_in_s=0.03, fade_out_s=0.06):
    out = arr.copy()
    fi = min(len(out), max(1, int(fade_in_s * SR)))
    fo = min(len(out), max(1, int(fade_out_s * SR)))
    out[:fi] *= np.sin(np.linspace(0, np.pi / 2, fi)) ** 2
    out[-fo:] *= np.cos(np.linspace(0, np.pi / 2, fo)) ** 2
    return out


def butter_filter(arr, low=None, high=None, order=2):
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


def polish_studio_vocal(arr, low_cut=160, high_cut=4600, presence_boost_db=2.5, comp_strength=2.2):
    """
    Tratamento de voz de estúdio: limpa graves/caixa, preserva clareza natural das palavras,
    comprime suavemente para soar firme e musical (zero voz abafada ou seca de celular).
    """
    x = butter_filter(arr, low=low_cut, high=high_cut, order=2)

    # Leve corte de "caixa" em ~340 Hz e leve brilho vocal em ~2800 Hz
    b_box, a_box = signal.iirpeak(340.0 / (SR / 2.0), 2.0)
    x = x - 0.22 * signal.filtfilt(b_box, a_box, x)

    if presence_boost_db > 0:
        b_pr, a_pr = signal.iirpeak(2700.0 / (SR / 2.0), 1.6)
        gain_lin = (10.0 ** (presence_boost_db / 20.0)) - 1.0
        x = x + gain_lin * signal.filtfilt(b_pr, a_pr, x)

    # Compressão suave (nivela sílabas baixas e altas mantendo emoção)
    env = np.abs(signal.hilbert(x))
    b_e, a_e = signal.butter(2, 22.0 / (SR / 2.0), btype="low")
    smooth_env = np.maximum(0.0, signal.filtfilt(b_e, a_e, env))
    x = x / (1.0 + comp_strength * smooth_env)

    peak = np.max(np.abs(x)) + 1e-9
    return x / peak


def add_cathedral_reverb(left, right, wet_gain=0.68, decay=0.82, high_cut=4200):
    ir_len = int(2.1 * SR)
    rng_l = np.random.default_rng(101)
    rng_r = np.random.default_rng(202)
    t_ir = np.arange(ir_len) / SR

    # Pre-delay suave de 28ms (mantém a dicção do vocal principal cristalina na frente do reverb!)
    pre = int(0.028 * SR)
    env = (1.0 - np.exp(-t_ir / 0.030)) * np.exp(-t_ir / (0.85 * decay))
    ir_l = np.zeros(ir_len)
    ir_r = np.zeros(ir_len)
    ir_l[pre:] = rng_l.normal(0, 1, ir_len - pre) * env[: ir_len - pre]
    ir_r[pre:] = rng_r.normal(0, 1, ir_len - pre) * env[: ir_len - pre]

    ir_l = butter_filter(ir_l, low=240, high=high_cut, order=2)
    ir_r = butter_filter(ir_r, low=240, high=high_cut, order=2)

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


def synth_warm_celestial_pad(t_start, dur, midi_notes, amp=0.16):
    idx0 = int(t_start * SR)
    n_len = min(N - idx0, int(dur * SR))
    tt = np.arange(n_len) / SR
    pad_l = np.zeros(n_len)
    pad_r = np.zeros(n_len)

    env = np.ones(n_len)
    a = min(n_len, int(0.40 * SR))
    r = min(n_len, int(0.18 * SR))
    env[:a] = np.sin(np.linspace(0, np.pi / 2, a)) ** 2
    env[-r:] = np.cos(np.linspace(0, np.pi / 2, r)) ** 2

    for i, mn in enumerate(midi_notes):
        f0 = note_freq(mn)
        f_l = f0 * (2.0 ** (-2.5 / 1200.0))
        f_r = f0 * (2.0 ** (+2.5 / 1200.0))
        ph_l = 2 * np.pi * f_l * tt + (i * 0.7)
        ph_r = 2 * np.pi * f_r * tt + (i * 1.1)

        w_l = 1.0 * np.sin(ph_l) + 0.22 * np.sin(2 * ph_l) + 0.07 * np.sin(3 * ph_l)
        w_r = 1.0 * np.sin(ph_r) + 0.22 * np.sin(2 * ph_r) + 0.07 * np.sin(3 * ph_r)

        weight = 1.0 / (len(midi_notes) ** 0.65)
        pad_l += w_l * weight
        pad_r += w_r * weight

    pad_l = butter_filter(pad_l, low=90, high=1900, order=2) * env * amp
    pad_r = butter_filter(pad_r, low=90, high=1900, order=2) * env * amp

    L = np.zeros(N)
    R = np.zeros(N)
    L[idx0 : idx0 + n_len] = pad_l
    R[idx0 : idx0 + n_len] = pad_r
    return L, R


def synth_celesta_harp(t_start, midi_note, dur=1.4, amp=0.11, pan=0.0):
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


def synth_playful_pop_v1(t_start, midi_note, dur=0.22, amp=0.26, pan=0.0, add_click=True):
    """Timbre saltitante e divertido da V1 (pitch-up fofo + mini wood-pop percussivo)."""
    idx0 = int(t_start * SR)
    n_len = min(N - idx0, int(dur * SR))
    if n_len <= 0:
        return np.zeros(N), np.zeros(N)
    tt = np.arange(n_len) / SR
    f0 = note_freq(midi_note)
    f_arr = f0 * (1.0 - 0.05 * np.exp(-48.0 * tt))
    phase = 2 * np.pi * np.cumsum(f_arr) / SR
    sig = (
        1.0 * np.sin(phase) * np.exp(-11.5 * tt)
        + 0.38 * np.sin(2 * phase) * np.exp(-17.5 * tt)
        + 0.22 * np.sin(4 * phase) * np.exp(-26.0 * tt)
    )
    if add_click:
        f_click = 920.0 * np.exp(-90.0 * tt) + 280.0
        click = np.sin(2 * np.pi * np.cumsum(f_click) / SR) * np.exp(-85.0 * tt) * 0.20
        sig += click

    att = min(n_len, int(0.003 * SR))
    sig[:att] *= np.linspace(0, 1, att)
    sig *= amp

    L = np.zeros(N)
    R = np.zeros(N)
    place_stereo(L, R, sig, t_start, gain=1.0, pan=pan)
    return L, R


def synth_punchy_bass_pop(t_start, midi_note, dur=0.16, amp=0.16):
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


def build_jingle_v5():
    print("1/4 Polindo vocal original com clareza de estúdio...")
    ensure_vocal_wav()
    raw = read_wav_mono(VOCAL_SRC)
    # Clipe A: "Maiiiis Leeeads..." (0.12s a 2.34s -> 2.22s)
    clip_a = apply_fade(raw[int(0.12 * SR) : int(2.34 * SR)], 0.03, 0.12)
    # Clipe B: "por favor!" (2.48s a 3.01s -> 0.53s)
    clip_b = apply_fade(raw[int(2.48 * SR) : int(3.01 * SR)], 0.012, 0.045)

    # === VOCAL PARTE 1: "Maiiis Leeeads..." CELESTIAL E BEM AUDÍVEL ===
    # Voz principal (afinada em Fá Maior, clareza até 4.4kHz — dá pra ouvir bonito cantando!)
    a_lead_raw = rubberband_shift(clip_a, semitones=-0.18, tempo=1.00, formant_preserve=True)
    a_lead = polish_studio_vocal(a_lead_raw, low_cut=170, high_cut=4400, presence_boost_db=2.2, comp_strength=2.2)

    # Dobras corais laterais + harmonias angelicais (mais macias e abertas em estéreo atrás da voz!)
    a_dbl_l = polish_studio_vocal(rubberband_shift(clip_a, semitones=-0.26, tempo=1.00, formant_preserve=True), low_cut=200, high_cut=3200, presence_boost_db=0.0, comp_strength=2.4)
    a_dbl_r = polish_studio_vocal(rubberband_shift(clip_a, semitones=-0.10, tempo=1.00, formant_preserve=True), low_cut=200, high_cut=3200, presence_boost_db=0.0, comp_strength=2.4)
    a_harm5 = polish_studio_vocal(rubberband_shift(clip_a, semitones=+4.82, tempo=1.00, formant_preserve=True), low_cut=260, high_cut=2600, presence_boost_db=0.0, comp_strength=2.6)
    a_octhi = polish_studio_vocal(rubberband_shift(clip_a, semitones=+11.82, tempo=1.00, formant_preserve=False), low_cut=400, high_cut=3600, presence_boost_db=0.0, comp_strength=2.6)

    lead_L = np.zeros(N)
    lead_R = np.zeros(N)
    bg_vox_L = np.zeros(N)
    bg_vox_R = np.zeros(N)

    t_choir = 0.54
    # Lead bem firme no centro + micro-dobra musical
    place_stereo(lead_L, lead_R, a_lead, t_choir, gain=0.46, pan=0.00)
    # Coro de anjos abraçando pelos lados
    place_stereo(bg_vox_L, bg_vox_R, a_dbl_l, t_choir + 0.011, gain=0.22, pan=-0.65)
    place_stereo(bg_vox_L, bg_vox_R, a_dbl_r, t_choir + 0.017, gain=0.22, pan=+0.65)
    place_stereo(bg_vox_L, bg_vox_R, a_harm5, t_choir + 0.015, gain=0.16, pan=-0.40)
    place_stereo(bg_vox_L, bg_vox_R, a_octhi, t_choir + 0.022, gain=0.13, pan=+0.38)

    # Lead recebe reverb elegante (mantém a voz clara na frente!); Coro de apoio recebe MUITO reverb!
    lead_rev_L, lead_rev_R = add_cathedral_reverb(lead_L, lead_R, wet_gain=0.58, decay=0.82, high_cut=4000)
    bg_rev_L, bg_rev_R = add_cathedral_reverb(bg_vox_L, bg_vox_R, wet_gain=1.25, decay=0.95, high_cut=3400)

    vox1_L = lead_rev_L + bg_vox_L * 0.25 + bg_rev_L * 0.75
    vox1_R = lead_rev_R + bg_vox_R * 0.25 + bg_rev_R * 0.75

    print("2/4 Montando cama celestial suave da Parte 1 (sem cobrir o vocal)...")
    p1_L = np.zeros(N)
    p1_R = np.zeros(N)

    t = np.arange(N) / SR
    rng = np.random.default_rng(7)
    noise = rng.normal(0, 1, N)
    whoosh = butter_filter(noise, low=400, high=2400, order=2) * np.exp(-((t - 0.60) / 0.10) ** 2) * 0.10
    p1_L += whoosh
    p1_R += whoosh

    idx_pop = int(0.65 * SR)
    n_pop = int(0.20 * SR)
    tp = np.arange(n_pop) / SR
    f_pop = 175.0 * np.exp(-20.0 * tp) + 65.0
    pop_sig = np.sin(2 * np.pi * np.cumsum(f_pop) / SR) * np.exp(-15.0 * tp) * 0.16
    p1_L[idx_pop : idx_pop + n_pop] += pop_sig
    p1_R[idx_pop : idx_pop + n_pop] += pop_sig

    # Pad celestial Fá Maior 9 em nível de tapete elegante (abraça a voz sem abafar!)
    pl, pr = synth_warm_celestial_pad(0.45, 2.30, [53, 60, 65, 69, 72, 79], amp=0.14)
    p1_L += pl
    p1_R += pr

    # Harpa pentatônica celestial
    arp_notes = [
        (0.58, 65, -0.45, 0.10),  # F4
        (0.69, 67, -0.30, 0.10),  # G4
        (0.80, 69, -0.15, 0.11),  # A4
        (0.92, 72,  0.10, 0.11),  # C5
        (1.05, 74,  0.25, 0.10),  # D5
        (1.19, 77,  0.40, 0.11),  # F5
        (1.34, 79,  0.22, 0.09),  # G5
        (1.48, 81,  0.00, 0.10),  # A5
    ]
    for ts, mn, pan, am in arp_notes:
        hl, hr = synth_celesta_harp(ts, mn, dur=1.50, amp=am, pan=pan)
        p1_L += hl
        p1_R += hr

    p1_L, p1_R = add_cathedral_reverb(p1_L, p1_R, wet_gain=0.45, decay=0.68)

    # Junta Parte 1 + CORTE LIMPO da sinfonia em 2.68s -> 2.79s!
    part1_L = p1_L * 0.85 + vox1_L * 1.15
    part1_R = p1_R * 0.85 + vox1_R * 1.15

    cut_start = int(2.68 * SR)
    cut_end = int(2.79 * SR)
    gate = np.ones(N)
    gate[cut_start:cut_end] = np.cos(np.linspace(0, np.pi / 2, cut_end - cut_start)) ** 2
    gate[cut_end:] = 0.0
    part1_L *= gate
    part1_R *= gate

    print("3/4 Montando Parte 2 — QUEBRA BRINCALHONA estilo V1 + 'por favor!' nítido e animado...")
    # Vocal "por favor!" rapidinho (+6% tempo, clareza de estúdio, colado nas batidinhas!)
    b_raw = rubberband_shift(clip_b, semitones=+0.15, tempo=1.06, formant_preserve=True)
    b_lead = polish_studio_vocal(b_raw, low_cut=250, high_cut=5200, presence_boost_db=2.2, comp_strength=2.2)

    # Micro-dobra pop estéreo bem discreta (dá cara de jingle de rádio/YouTube sem perder nitidez!)
    b_w_l = polish_studio_vocal(rubberband_shift(clip_b, semitones=+0.05, tempo=1.06, formant_preserve=True), low_cut=280, high_cut=4000, presence_boost_db=0.5, comp_strength=2.4)
    b_w_r = polish_studio_vocal(rubberband_shift(clip_b, semitones=+0.25, tempo=1.06, formant_preserve=True), low_cut=280, high_cut=4000, presence_boost_db=0.5, comp_strength=2.4)

    pf_L = np.zeros(N)
    pf_R = np.zeros(N)
    t_pf = 2.82
    place_stereo(pf_L, pf_R, b_lead, t_pf + 0.000, gain=0.46, pan=0.00)
    place_stereo(pf_L, pf_R, b_w_l,  t_pf + 0.009, gain=0.14, pan=-0.52)
    place_stereo(pf_L, pf_R, b_w_r,  t_pf + 0.012, gain=0.14, pan=+0.52)

    # Batidinhas brincalhonas estilo V1 sincronizadas nas 3 sílabas ("por-fa-vor!") + PÁ! final no MLPF!
    p2_inst_L = np.zeros(N)
    p2_inst_R = np.zeros(N)

    playful_seq = [
        (2.85, 79, 0.13, 0.25, -0.35, True),   # G5  - "por-"
        (2.95, 81, 0.13, 0.26, +0.35, True),   # A5  - "-fa-"
        (3.05, 84, 0.16, 0.28, -0.25, True),   # C6  - "-vor!"
        (3.26, 89, 0.42, 0.36, +0.12, True),   # F6! - PÁ!! (fechamento saltitante V1 no MLPF!)
    ]
    for ts, mn, dr, am, pan, clk in playful_seq:
        ql, qr = synth_playful_pop_v1(ts, mn, dur=dr, amp=am, pan=pan, add_click=clk)
        p2_inst_L += ql
        p2_inst_R += qr

    # Baixinho pluck seco dando swing na quebra
    for ts, mn, am in [
        (2.85, 53, 0.13),  # F3
        (2.95, 55, 0.13),  # G3
        (3.05, 57, 0.14),  # A3
        (3.26, 53, 0.22),  # F3 (punch final no MLPF!)
    ]:
        bl, br = synth_punchy_bass_pop(ts, mn, dur=0.15, amp=am)
        p2_inst_L += bl
        p2_inst_R += br

    # Acorde curto e feliz de assinatura no 3.26s
    for mn, pan, am in [(65, -0.28, 0.10), (69, 0.28, 0.10), (72, -0.15, 0.09), (77, 0.15, 0.10)]:
        hl, hr = synth_celesta_harp(3.26, mn, dur=0.90, amp=am, pan=pan)
        p2_inst_L += hl
        p2_inst_R += hr

    # Apenas um micro-ambiente curto na Parte 2 (contraste total com a catedral da Parte 1!)
    p2_L = p2_inst_L + pf_L
    p2_R = p2_inst_R + pf_R
    p2_L, p2_R = add_cathedral_reverb(p2_L, p2_R, wet_gain=0.13, decay=0.18, high_cut=4800)

    print("4/4 Masterizando V5...")
    L = part1_L + p2_L * 1.05
    R = part1_R + p2_R * 1.05

    fade_n = int(0.22 * SR)
    fade = np.cos(np.linspace(0, np.pi / 2, fade_n)) ** 2
    L[-fade_n:] *= fade
    R[-fade_n:] *= fade

    peak = max(np.max(np.abs(L)), np.max(np.abs(R))) + 1e-9
    gain = 0.90 / peak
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
    build_jingle_v5()
