"""
Gerador do Jingle V2 - Canal Mais Leads, Por Favor (MLPF)
4.5s | 48kHz Estéreo | Tom: Fá Maior (Fmaj9) — alinhado ao tom exato do vocal original!

Correções aplicadas:
1. ZERO glissando/theremin (eliminado 100% o efeito Halloween).
2. Base celestial pura em Fá Maior 9 (pad quente aveludado + harpa/celesta em pentatônica maior).
3. Vocal real do usuário ("Mais Leads, por favor") processado com librubberband em 5 camadas corais
   harmônicas + remoção de consoantes secas + shimmer reverb de catedral, para soar como música
   divina onde a frase está presente de forma sutil e musical (não falada/crua).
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
OUT_WAV = os.path.join(ASSETS_DIR, "jingle_mlpf_v2_4.5s.wav")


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
    """Usa FFmpeg + librubberband para pitch-shift de qualidade de estúdio."""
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


def soften_consonants_and_smear(arr):
    """
    Remove a clareza de 'fala seca' mantendo a alma melódica da voz:
    1) Corta frequências consonantais/sibilantes (>1750Hz) que entregam dicção explícita.
    2) Aplica compressão/suavização de transientes (envelope macio de coral).
    3) Adiciona micro-difusão (multi-tap ultracurto de 8-35ms) que 'borra' a articulação
       falada e funde a voz num timbre etéreo de coral.
    """
    x = butter_filter(arr, low=230, high=1700, order=3)
    # Suavização leve de ataques (compressão soft)
    env = np.abs(signal.hilbert(x))
    b_e, a_e = signal.butter(2, 18.0 / (SR / 2.0), btype="low")
    smooth_env = signal.filtfilt(b_e, a_e, env)
    x = x / (1.0 + 1.8 * smooth_env)

    # Difusão coral (borra levemente as consoantes para virar 'instrumento vocal')
    diff = x.copy() * 0.55
    for d_ms, g in [(11, 0.35), (23, 0.30), (37, 0.25), (53, 0.18)]:
        d = int(d_ms * 0.001 * SR)
        if d < len(x):
            diff[d:] += x[:-d] * g
    # Normaliza
    peak = np.max(np.abs(diff)) + 1e-9
    return diff / peak


def add_cathedral_reverb(left, right, wet_gain=0.68, decay=0.82, shimmer=True):
    """
    Reverb estéreo denso e luminoso estilo catedral/nuvens (FDN simples com pre-delay
    e filtro de brilho macio, sem eco metálico).
    """
    # Impulse response artificial estéreo suave com decaimento exponencial
    ir_len = int(2.2 * SR)
    rng_l = np.random.default_rng(101)
    rng_r = np.random.default_rng(202)
    t_ir = np.arange(ir_len) / SR

    # Envelope de catedral: ataque suave de 35ms (evita eco seco!) + cauda exponencial longa
    env = (1.0 - np.exp(-t_ir / 0.035)) * np.exp(-t_ir / (0.85 * decay))
    ir_l = rng_l.normal(0, 1, ir_len) * env
    ir_r = rng_r.normal(0, 1, ir_len) * env

    # Filtrar IR para soar quente e celestial (220Hz - 3600Hz)
    ir_l = butter_filter(ir_l, low=220, high=3600, order=2)
    ir_r = butter_filter(ir_r, low=220, high=3600, order=2)

    # Normalizar energia da IR
    norm = math.sqrt(np.sum(ir_l ** 2)) + 1e-9
    ir_l /= norm
    ir_r /= norm

    # Convolução rápida via FFT
    conv_l = signal.fftconvolve(left, ir_l, mode="full")[: len(left)]
    conv_r = signal.fftconvolve(right, ir_r, mode="full")[: len(right)]

    # Cross-feed suave para amplitude celestial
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
    """
    Pad angelical/strings 100% ESTÁVEL (zero glissando, zero vibrato assustador!).
    Som quente, limpo, luminoso em Fá Maior 9.
    """
    idx0 = int(t_start * SR)
    n_len = min(N - idx0, int(dur * SR))
    tt = np.arange(n_len) / SR
    pad_l = np.zeros(n_len)
    pad_r = np.zeros(n_len)

    # Envelope macio tipo nuvem abrindo
    env = np.ones(n_len)
    a = min(n_len, int(0.45 * SR))
    r = min(n_len, int(0.95 * SR))
    env[:a] = np.sin(np.linspace(0, np.pi / 2, a)) ** 2
    env[-r:] = np.cos(np.linspace(0, np.pi / 2, r)) ** 2

    for i, mn in enumerate(midi_notes):
        f0 = note_freq(mn)
        # Par estéreo com micro-detune de +2.5c / -2.5c (calor de cordas reais, zero Halloween)
        f_l = f0 * (2.0 ** (-2.5 / 1200.0))
        f_r = f0 * (2.0 ** (+2.5 / 1200.0))
        ph_l = 2 * np.pi * f_l * tt + (i * 0.7)
        ph_r = 2 * np.pi * f_r * tt + (i * 1.1)

        # Apenas harmônicos doces (fundamental forte + 2ª oitava suave + 3ª bem levinha)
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
    """Harpa/celesta brilhante e mágica (sem dureza metálica)."""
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
    """Toque de marimba/bell doce e divertido para emoldurar o 'por favor!'."""
    idx0 = int(t_start * SR)
    n_len = min(N - idx0, int(dur * SR))
    if n_len <= 0:
        return np.zeros(N), np.zeros(N)
    tt = np.arange(n_len) / SR
    f0 = note_freq(midi_note)
    sig = (
        1.0 * np.sin(2 * np.pi * f0 * tt) * np.exp(-11.0 * tt)
        + 0.25 * np.sin(2 * np.pi * 4 * f0 * tt) * np.exp(-28.0 * tt)
    )
    att = min(n_len, int(0.004 * SR))
    sig[:att] *= np.linspace(0, 1, att)
    sig *= amp

    L = np.zeros(N)
    R = np.zeros(N)
    place_stereo(L, R, sig, t_start, gain=1.0, pan=pan)
    return L, R


def build_jingle_v2():
    print("1/4 Carregando e segmentando vocal original...")
    raw = read_wav_mono(VOCAL_SRC)

    # Clipe A: "Maiiiis Leeeads..." (0.12s a 2.38s)
    clip_a = apply_fade(raw[int(0.12 * SR) : int(2.38 * SR)], 0.04, 0.12)
    # Clipe B: "por favor!" (2.46s a 3.06s)
    clip_b = apply_fade(raw[int(2.46 * SR) : int(3.06 * SR)], 0.02, 0.06)

    print("2/4 Criando coro celestial harmônico em Fá Maior a partir do vocal...")
    # Afinar -0.18 semitons para cravar em A4=440Hz (Fá Maior exato)
    a_tuned = rubberband_shift(clip_a, semitones=-0.18, tempo=0.96, formant_preserve=True)
    a_soft = soften_consonants_and_smear(a_tuned)

    # Camadas corais harmonizadas em Fá Maior (Fmaj9):
    # -4 semitons (F4/Ab? Não! Em Fá Maior: A4->F4 é -4st, C5->Ab4 seria menor! Então usamos -5st? A4->E4, C5->G4 = Fmaj9!)
    # Espera: vamos conferir os intervalos diatônicos perfeitos sobre (A4 -> C5 -> A4):
    #   +0 st : A4 -> C5 -> A4  (3ª e 5ª de Fá Maior)
    #   +5 st : D5 -> F5 -> D5  (6ª e Tônica de Fá Maior — F6/9 radiante!)
    #   +7 st : E5 -> G5 -> E5  (7ª maior e 9ª de Fá Maior — Fmaj9 super celestial!)
    #   -5 st : E4 -> G4 -> E4  (7ª maior e 9ª grave — base etérea)
    #   +12st : A5 -> C6 -> A5  (Oitava angelical!)
    # ZERO notas fora de Fá Maior! ZERO intervalos diminutos ou menores sombrios!
    v_main_l = soften_consonants_and_smear(rubberband_shift(clip_a, semitones=-0.24, tempo=0.96, formant_preserve=True))
    v_main_r = soften_consonants_and_smear(rubberband_shift(clip_a, semitones=-0.12, tempo=0.96, formant_preserve=True))
    v_maj6 = soften_consonants_and_smear(rubberband_shift(clip_a, semitones=+4.82, tempo=0.96, formant_preserve=True))
    v_maj9 = soften_consonants_and_smear(rubberband_shift(clip_a, semitones=+6.82, tempo=0.96, formant_preserve=True))
    v_oct_hi = soften_consonants_and_smear(rubberband_shift(clip_a, semitones=+11.82, tempo=0.96, formant_preserve=False))
    v_oct_lo = soften_consonants_and_smear(rubberband_shift(clip_a, semitones=-12.18, tempo=0.96, formant_preserve=True))

    # Construir barramento do Coro Vocal ("Mais Leads")
    choir_L = np.zeros(N)
    choir_R = np.zeros(N)
    t_choir = 0.56  # Entra junto com o bounce abrindo os dedos!

    # Mistura coral: a voz central fica delicada e abraçada pelas harmonias e reverb,
    # de modo que soa como música coral celestial com o 'Mais Leads' diluído dentro!
    place_stereo(choir_L, choir_R, a_soft,   t_choir + 0.000, gain=0.22, pan=0.00)
    place_stereo(choir_L, choir_R, v_main_l, t_choir + 0.014, gain=0.18, pan=-0.55)
    place_stereo(choir_L, choir_R, v_main_r, t_choir + 0.022, gain=0.18, pan=+0.55)
    place_stereo(choir_L, choir_R, v_maj6,   t_choir + 0.018, gain=0.17, pan=-0.38)
    place_stereo(choir_L, choir_R, v_maj9,   t_choir + 0.026, gain=0.15, pan=+0.42)
    place_stereo(choir_L, choir_R, v_oct_hi, t_choir + 0.032, gain=0.11, pan=0.00)
    place_stereo(choir_L, choir_R, v_oct_lo, t_choir + 0.010, gain=0.12, pan=0.00)

    # Banhar o coro vocal em MUITO reverb de catedral (é isso que funde as palavras em música celestial!)
    choir_L_wet, choir_R_wet = add_cathedral_reverb(choir_L, choir_R, wet_gain=1.15, decay=0.95)
    # Deixar bem wet (menos dry explícito, mais nuvem celestial)
    choir_L = choir_L * 0.28 + choir_L_wet * 0.72
    choir_R = choir_R * 0.28 + choir_R_wet * 0.72

    print("3/4 Processando 'por favor!' musicalizado e cama instrumental em Fá Maior...")
    # Clipe B ("por favor!"): musicalizado (suavizado, chorus leve, dobrado uma terça/oitava bem suave
    # e emoldurado por marimba/celesta para ficar divertido e musical, menos fala seca!)
    b_base = rubberband_shift(clip_b, semitones=-0.15, tempo=1.02, formant_preserve=True)
    # Cortar graves e agudos duros (efeito vocal musical suave)
    b_soft = butter_filter(b_base, low=340, high=2100, order=3)
    b_soft /= (np.max(np.abs(b_soft)) + 1e-9)

    b_harm = rubberband_shift(clip_b, semitones=+3.85, tempo=1.02, formant_preserve=True)
    b_harm = butter_filter(b_harm, low=420, high=2200, order=3)
    b_harm /= (np.max(np.abs(b_harm)) + 1e-9)

    pf_L = np.zeros(N)
    pf_R = np.zeros(N)
    t_pf = 2.84  # Entra exatamente na contração para MLPF!
    place_stereo(pf_L, pf_R, b_soft, t_pf + 0.000, gain=0.22, pan=-0.12)
    place_stereo(pf_L, pf_R, b_soft, t_pf + 0.018, gain=0.15, pan=+0.22)
    place_stereo(pf_L, pf_R, b_harm, t_pf + 0.008, gain=0.11, pan=+0.30)
    # Delay curtinho musical (eco sutil e simpático)
    place_stereo(pf_L, pf_R, b_soft, t_pf + 0.145, gain=0.07, pan=+0.45)
    place_stereo(pf_L, pf_R, b_soft, t_pf + 0.285, gain=0.035, pan=-0.45)
    pf_L, pf_R = add_cathedral_reverb(pf_L, pf_R, wet_gain=0.45, decay=0.45)

    # BASE INSTRUMENTAL CELESTIAL (Fá Maior 9 — 100% luminosa, ZERO Halloween!)
    inst_L = np.zeros(N)
    inst_R = np.zeros(N)

    # A) Whoosh macio + Pop gostoso no bounce da mão (0.44s - 0.72s)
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
    pop_sig = np.sin(2 * np.pi * np.cumsum(f_pop) / SR) * np.exp(-15.0 * tp) * 0.18
    inst_L[idx_pop : idx_pop + n_pop] += pop_sig
    inst_R[idx_pop : idx_pop + n_pop] += pop_sig

    # B) Pad Celestial Fmaj9 (F3=53, C4=60, F4=65, A4=69, C5=72, G5=79) — estável, quente, paradisíaco
    pl, pr = synth_warm_celestial_pad(0.45, 3.85, [53, 60, 65, 69, 72, 79], amp=0.22)
    inst_L += pl
    inst_R += pr

    # C) Harpa / Celesta em Fá Pentatônico Maior abrindo o céu (0.60s -> 1.55s)
    arp_notes = [
        (0.60, 65, -0.40, 0.13),  # F4
        (0.71, 67, -0.25, 0.13),  # G4
        (0.82, 69, -0.10, 0.14),  # A4
        (0.94, 72,  0.08, 0.14),  # C5
        (1.07, 74,  0.22, 0.13),  # D5
        (1.21, 77,  0.35, 0.14),  # F5
        (1.36, 79,  0.18, 0.12),  # G5
        (1.52, 81,  0.00, 0.13),  # A5 (brilho celestial no topo!)
    ]
    for ts, mn, pan, am in arp_notes:
        hl, hr = synth_celesta_harp(ts, mn, dur=1.8, amp=am, pan=pan)
        inst_L += hl
        inst_R += hr

    # D) Marimba / Bell fofinha sincronizada com as 3 sílabas do "por-fa-vor!" (2.86s - 3.16s)
    for ts, mn, pan, am in [
        (2.86, 76, -0.20, 0.17),  # E5 ("por-")
        (2.99, 74,  0.00, 0.18),  # D5 ("-fa-")
        (3.12, 77,  0.20, 0.24),  # F5 ("-vor!" resolve brilhante na tônica Fá!)
    ]:
        ml, mr = synth_playful_marimba(ts, mn, dur=0.28, amp=am, pan=pan)
        inst_L += ml
        inst_R += mr

    # E) Brilho final de assinatura no encaixe do MLPF (3.24s - 4.45s) — Acorde Fmaj9 cristalino
    for mn, pan, am in [(53, 0.0, 0.11), (65, -0.28, 0.11), (69, 0.28, 0.10), (72, -0.15, 0.10), (77, 0.15, 0.09)]:
        hl, hr = synth_celesta_harp(3.24, mn, dur=1.25, amp=am, pan=pan)
        inst_L += hl
        inst_R += hr

    # Reverb suave no instrumental para unir tudo na mesma sala celestial
    inst_L, inst_R = add_cathedral_reverb(inst_L, inst_R, wet_gain=0.45, decay=0.72)

    print("4/4 Mixando e masterizando jingle final...")
    L = inst_L * 0.92 + choir_L * 1.10 + pf_L * 0.92
    R = inst_R * 0.92 + choir_R * 1.10 + pf_R * 0.92

    # Fade-out suave no final (últimos 0.35s)
    fade_n = int(0.35 * SR)
    fade = np.cos(np.linspace(0, np.pi / 2, fade_n)) ** 2
    L[-fade_n:] *= fade
    R[-fade_n:] *= fade

    # Limiter macio / normalização (-1.2 dBFS)
    peak = max(np.max(np.abs(L)), np.max(np.abs(R))) + 1e-9
    gain = 0.88 / peak
    L = np.tanh(L * gain * 1.05) * 0.94
    R = np.tanh(R * gain * 1.05) * 0.94

    stereo = np.column_stack([L, R])
    pcm = (np.clip(stereo, -1.0, 1.0) * 32767.0).astype(np.int16)

    with wave.open(OUT_WAV, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    print("CONCLUIDO:", OUT_WAV)


if __name__ == "__main__":
    build_jingle_v2()
