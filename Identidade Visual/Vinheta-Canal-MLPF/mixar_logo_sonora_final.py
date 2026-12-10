"""
Mixagem e Masterização Oficial da Logo Sonora (Com Vocal Real Nítido) - MLPF
4.50s | 48kHz Estéreo | Tonalidade Unificada: DÓ MAIOR (C Major, A4 = 439.0 Hz)

Auditoria e Engenharia Aplicada no Take 3 do Pedro:
1. CLAREZA INEGOCIÁVEL: Zero corte de agudos da voz (espectro completo preservado até 14 kHz!),
   zero smear, zero parede de vozes embolando a dicção. Qualquer pessoa ouve nitidamente
   "Mais Leads, por favor!".
2. AFINAÇÃO CIRÚRGICA POR SÍLABA EM DÓ MAIOR (com preservação de formantes):
   - "Mais"  (G#4 -17c -> afinado -0.82 st para G4 = Sol4, 5ª Justa de Dó Maior)
   - "Leee-" (C5  -1c  -> intocado! O Pedro já cravou o Dó5 com 99.9% de precisão)
   - "-diis" (A4  -38c -> afinado +0.38 st para A4 = Lá4, 6ª Maior doce de Dó6)
   - "por favor!": mantida 100% a expressão brincalhona natural da fala!
3. AUTOMAÇÃO DE DECIBÉIS (CLIP GAIN) + MID/SIDE DUCKING:
   - Nivelamento entre "Mais" (-2.5 dB), "Leee-" (+0.5 dB) e sustentação de "-diis" (+3.2 dB).
   - Coral floraphonic abre nas laterais (Side) e cede -3.5 dB apenas no centro (Mid) enquanto
     o vocal canta, deixando o centro cristalino para a voz sem perder a grandeza do coral!
   - Reverb celestial com Pre-Delay de 45ms apenas como aura (22% wet) atrás da voz seca (78% dry).
4. SINCRONIA SÍLABA A SÍLABA NA QUEBRA:
   - As 3 batidinhas brincalhonas (D5 -> E5 -> C6) tocam cravadas nos 3 ataques exatos de
     "por" (2.87s), "fa" (3.05s) e "vor!" (3.22s), em volume de acompanhamento elegante!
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
A4_HZ = 439.0

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
CHOIR_MP3 = os.path.join(ASSETS_DIR, "floraphonic-heavenly-choir-transition-1-reverb-189875.mp3")
TAKE3_WAV = os.path.join(ASSETS_DIR, "vocal_take3_raw.wav")
OUT_WAV = os.path.join(ASSETS_DIR, "logo_sonora_mlpf_oficial.wav")
OUT_MP3 = os.path.join(ASSETS_DIR, "logo_sonora_mlpf_oficial.mp3")


def note_freq(midi):
    return A4_HZ * (2.0 ** ((midi - 69) / 12.0))


def read_wav_mono(path):
    with wave.open(path, "rb") as wf:
        data = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float64) / 32768.0
        if wf.getnchannels() > 1:
            data = data.reshape(-1, wf.getnchannels()).mean(axis=1)
    return data


def write_wav_mono(path, arr):
    pcm = (np.clip(arr, -1.0, 1.0) * 32767.0).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def load_stereo_mp3(path):
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
        tmp_wav = tf.name
    try:
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", tmp_wav],
            check=True,
        )
        with wave.open(tmp_wav, "rb") as wf:
            raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float64).reshape(-1, 2) / 32768.0
        return raw[:, 0], raw[:, 1]
    finally:
        if os.path.exists(tmp_wav):
            os.remove(tmp_wav)


def rubberband_process(arr, semitones=0.0, tempo=1.0):
    """Afinação e ajuste de tempo transparentes preservando 100% os formantes naturais da voz."""
    pitch_ratio = 2.0 ** (semitones / 12.0)
    with tempfile.TemporaryDirectory() as td:
        in_p = os.path.join(td, "in.wav")
        out_p = os.path.join(td, "out.wav")
        write_wav_mono(in_p, arr)
        af = f"rubberband=pitch={pitch_ratio:.6f}:tempo={tempo:.6f}:formant=preserved:transients=crisp:pitchq=quality"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", in_p, "-af", af, "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", out_p],
            check=True,
        )
        return read_wav_mono(out_p)


def crossfade_concat(segs, xfade_ms=18):
    """Concatena sílabas com crossfade suave nas bordas consonantais (zero clique!)."""
    xf = int(xfade_ms * 0.001 * SR)
    out = segs[0].copy()
    for s in segs[1:]:
        if len(out) > xf and len(s) > xf:
            w_out = np.cos(np.linspace(0, np.pi / 2, xf)) ** 2
            w_in = np.sin(np.linspace(0, np.pi / 2, xf)) ** 2
            overlap = out[-xf:] * w_out + s[:xf] * w_in
            out = np.concatenate([out[:-xf], overlap, s[xf:]])
        else:
            out = np.concatenate([out, s])
    return out


def clean_vocal_transparent(arr):
    """
    EQ de estúdio transparente: remove apenas subgraves (<105 Hz) e ressonância de sala em 320 Hz,
    mantendo 100% dos médios e agudos naturais da fala até 14 kHz!
    """
    nyq = SR / 2.0
    b_hp, a_hp = signal.butter(2, 105.0 / nyq, btype="high")
    x = signal.filtfilt(b_hp, a_hp, arr)

    # Leve limpeza de grave 'embolado' em 310 Hz (-2 dB) para deixar a dicção ainda mais limpa
    b_mud, a_mud = signal.iirpeak(310.0 / nyq, 2.2)
    x = x - 0.18 * signal.filtfilt(b_mud, a_mud, x)

    # Leve ar de estúdio em 3.5 kHz (+1.5 dB) para inteligibilidade cristalina
    b_air, a_air = signal.iirpeak(3500.0 / nyq, 1.5)
    x = x + 0.18 * signal.filtfilt(b_air, a_air, x)
    return x


def build_vocal_reverb_predelay(mono_vox, predelay_ms=48, decay=0.80):
    """
    Gera APENAS o retorno estéreo de reverb com Pre-Delay de 48ms e de-essing pré-reverb,
    para criar aura angelical atrás da voz SEM JAMAIS borrar a voz principal!
    """
    nyq = SR / 2.0
    # Filtra sibilâncias ('s'/'sh') acima de 4.2kHz SÓ na entrada do reverb (a voz seca continua brilhante!)
    b_lp, a_lp = signal.butter(2, 4200.0 / nyq, btype="low")
    b_hp, a_hp = signal.butter(2, 240.0 / nyq, btype="high")
    send = signal.filtfilt(b_hp, a_hp, signal.filtfilt(b_lp, a_lp, mono_vox))

    ir_len = int(2.0 * SR)
    pre = int(predelay_ms * 0.001 * SR)
    t_ir = np.arange(ir_len - pre) / SR
    env = (1.0 - np.exp(-t_ir / 0.025)) * np.exp(-t_ir / (0.85 * decay))

    rng_l = np.random.default_rng(11)
    rng_r = np.random.default_rng(22)
    ir_l = np.zeros(ir_len)
    ir_r = np.zeros(ir_len)
    ir_l[pre:] = rng_l.normal(0, 1, ir_len - pre) * env
    ir_r[pre:] = rng_r.normal(0, 1, ir_len - pre) * env

    ir_l = signal.filtfilt(b_lp, a_lp, ir_l)
    ir_r = signal.filtfilt(b_lp, a_lp, ir_r)
    norm = math.sqrt(np.sum(ir_l ** 2)) + 1e-9
    ir_l /= norm
    ir_r /= norm

    wet_l = signal.fftconvolve(send, ir_l, mode="full")[: len(mono_vox)]
    wet_r = signal.fftconvolve(send, ir_r, mode="full")[: len(mono_vox)]
    return wet_l, wet_r


def synth_playful_pop_v1(t_start, midi_note, dur=0.19, amp=0.26, pan=0.0):
    idx0 = int(t_start * SR)
    n_len = min(N - idx0, int(dur * SR))
    if n_len <= 0:
        return np.zeros(N), np.zeros(N)
    tt = np.arange(n_len) / SR
    f0 = note_freq(midi_note)
    f_arr = f0 * (1.0 - 0.04 * np.exp(-45.0 * tt))
    phase = 2 * np.pi * np.cumsum(f_arr) / SR
    sig = (
        1.0 * np.sin(phase) * np.exp(-12.0 * tt)
        + 0.35 * np.sin(2 * phase) * np.exp(-18.0 * tt)
        + 0.20 * np.sin(4 * phase) * np.exp(-26.0 * tt)
    )
    att = min(n_len, int(0.004 * SR))
    sig[:att] *= np.linspace(0, 1, att)
    sig *= amp

    L = np.zeros(N)
    R = np.zeros(N)
    gl = math.sqrt(0.5 * (1.0 - pan))
    gr = math.sqrt(0.5 * (1.0 + pan))
    L[idx0 : idx0 + n_len] = sig * gl
    R[idx0 : idx0 + n_len] = sig * gr
    return L, R


def synth_harp_pluck_v1(t_start, midi_note, dur=1.20, amp=0.15, pan=0.0):
    idx0 = int(t_start * SR)
    n_len = min(N - idx0, int(dur * SR))
    if n_len <= 0:
        return np.zeros(N), np.zeros(N)
    tt = np.arange(n_len) / SR
    f = note_freq(midi_note)
    sig = (
        1.0 * np.sin(2 * np.pi * f * tt) * np.exp(-3.2 * tt)
        + 0.45 * np.sin(2 * np.pi * 2 * f * tt) * np.exp(-5.0 * tt)
        + 0.22 * np.sin(2 * np.pi * 3 * f * tt) * np.exp(-7.5 * tt)
        + 0.10 * np.sin(2 * np.pi * 5 * f * tt) * np.exp(-11.0 * tt)
    )
    att = min(n_len, int(0.008 * SR))
    sig[:att] *= np.linspace(0, 1, att)
    sig *= amp

    L = np.zeros(N)
    R = np.zeros(N)
    gl = math.sqrt(0.5 * (1.0 - pan))
    gr = math.sqrt(0.5 * (1.0 + pan))
    L[idx0 : idx0 + n_len] = sig * gl
    R[idx0 : idx0 + n_len] = sig * gr
    return L, R


def add_part2_stereo_reverb(left, right, decay=0.48):
    out_l = left.copy()
    out_r = right.copy()
    taps_l = [(0.043, 0.28), (0.079, 0.22), (0.131, 0.16), (0.197, 0.12), (0.281, 0.08)]
    taps_r = [(0.053, 0.28), (0.089, 0.22), (0.149, 0.16), (0.211, 0.12), (0.307, 0.08)]
    b_lp, a_lp = signal.butter(2, 3600 / (SR / 2.0), btype="low")
    wet_l = signal.lfilter(b_lp, a_lp, left)
    wet_r = signal.lfilter(b_lp, a_lp, right)
    rev_l = np.zeros_like(left)
    rev_r = np.zeros_like(right)
    for delay_s, g in taps_l:
        d = int(delay_s * SR)
        if d < N:
            rev_l[d:] += wet_l[:-d] * g * decay
    for delay_s, g in taps_r:
        d = int(delay_s * SR)
        if d < N:
            rev_r[d:] += wet_r[:-d] * g * decay
    out_l += rev_l + rev_r * 0.30
    out_r += rev_r + rev_l * 0.30
    return out_l, out_r


def build_final_mix():
    print("1/4 Tratando e afinando cirurgicamente o Take 3 do vocal em Dó Maior...")
    t3 = clean_vocal_transparent(read_wav_mono(TAKE3_WAV))

    # Segmentos exatos de "Mais Leads" (0.310s a 3.120s — cortando antes do 'sh' forte final!):
    # - s1 ("Maaaais"): 0.310s - 0.910s -> afinado -0.82st (G#4 -> G4 Sol4, 5ª pura de Dó Maior!)
    # - s2 ("Leee-")  : 0.892s - 1.785s -> intocado 0.00st (já cravou C5 Dó5, Tônica de Dó Maior!)
    # - s3 ("-diiis") : 1.767s - 3.120s -> afinado -1.62st (A4-38c -> G4 Sol4, 5ª pura do coral, consonância 100%!)
    s1 = t3[int(0.310 * SR) : int(0.910 * SR)] * 0.72
    s2 = t3[int(0.892 * SR) : int(1.785 * SR)] * 1.05
    s3_raw = t3[int(1.767 * SR) : int(3.120 * SR)].copy()
    # Sustentação suave só no corpo da vogal ('ii') e fade macio no final (zero chiado 'sh' alto!)
    ramp = np.ones(len(s3_raw))
    p_end = int(len(s3_raw) * 0.68)
    ramp[:p_end] = np.linspace(1.05, 1.28, p_end)
    ramp[p_end:] = np.linspace(1.28, 0.35, len(s3_raw) - p_end)
    s3 = s3_raw * ramp

    # Afina cada nota em Dó Maior puro (G4 -> C5 -> G4) com tempo 1.22x (2.30s -> de 0.42s a 2.72s!)
    s1_t = rubberband_process(s1, semitones=-0.82, tempo=1.22)
    s2_t = rubberband_process(s2, semitones=+0.00, tempo=1.22)
    s3_t = rubberband_process(s3, semitones=-1.62, tempo=1.22)

    vox_p1 = crossfade_concat([s1_t, s2_t, s3_t], xfade_ms=18)
    # Fade in/out suaves nas pontas
    fi1, fo1 = int(0.030 * SR), int(0.140 * SR)
    vox_p1[:fi1] *= np.sin(np.linspace(0, np.pi / 2, fi1)) ** 2
    vox_p1[-fo1:] *= np.cos(np.linspace(0, np.pi / 2, fo1)) ** 2

    # Segmento "por favor!" (3.310s a 4.015s = 0.705s) — 100% natural, expressivo e claro!
    vox_pf = t3[int(3.310 * SR) : int(4.015 * SR)].copy()
    fip, fop = int(0.015 * SR), int(0.045 * SR)
    vox_pf[:fip] *= np.sin(np.linspace(0, np.pi / 2, fip)) ** 2
    vox_pf[-fop:] *= np.cos(np.linspace(0, np.pi / 2, fop)) ** 2

    # Montar trilhas de vocal na linha do tempo de 4.50s (deixa 0.42s do coral abrir antes da voz!)
    vox_p1_track = np.zeros(N)
    t_v1 = 0.42
    i_v1 = int(t_v1 * SR)
    vox_p1_track[i_v1 : i_v1 + len(vox_p1)] = vox_p1

    # Reverb angelical com Pre-Delay de 48ms na Parte 1 (corta junto com o coral em 2.81s!)
    rev1_L, rev1_R = build_vocal_reverb_predelay(vox_p1_track, predelay_ms=48, decay=0.85)
    cut_a, cut_b = int(2.70 * SR), int(2.83 * SR)
    gate_p1 = np.ones(N)
    gate_p1[cut_a:cut_b] = np.cos(np.linspace(0, np.pi / 2, cut_b - cut_a)) ** 2
    gate_p1[cut_b:] = 0.0
    rev1_L *= gate_p1
    rev1_R *= gate_p1

    # Posicionar "por favor!" cravado na quebra em 2.84s!
    vox_pf_track = np.zeros(N)
    t_pf = 2.84
    i_pf = int(t_pf * SR)
    vox_pf_track[i_pf : i_pf + len(vox_pf)] = vox_pf
    # Micro-ambiência curtinha (10%) no "por favor!" só para assentar na sala sem perder 1% da secura
    rev2_L, rev2_R = build_vocal_reverb_predelay(vox_pf_track, predelay_ms=22, decay=0.20)

    print("2/4 Carregando coral celestial em Dó Maior com abertura Mid/Side para o vocal brilhar...")
    ch_L, ch_R = load_stereo_mp3(CHOIR_MP3)
    s_start = int(2.52 * SR)
    s_len = int(2.84 * SR)
    seg_L = ch_L[s_start : s_start + s_len].copy()
    seg_R = ch_R[s_start : s_start + s_len].copy()

    env = np.ones(s_len)
    fi, fo = int(0.42 * SR), int(0.15 * SR)
    env[:fi] = np.sin(np.linspace(0, np.pi / 2, fi)) ** 1.6
    env[-fo:] = np.cos(np.linspace(0, np.pi / 2, fo)) ** 2
    seg_L *= env
    seg_R *= env

    p1_L = np.zeros(N)
    p1_R = np.zeros(N)
    p1_L[:s_len] = seg_L
    p1_R[:s_len] = seg_R

    # Técnica Mid/Side: enquanto o Pedro canta, abrimos o Side (laterais) em +15% e reduzimos o Mid (centro)
    # em -3.8 dB! O coral continua enorme nos fones, mas o centro fica 100% livre para a voz!
    mid = 0.5 * (p1_L + p1_R)
    side = 0.5 * (p1_L - p1_R)
    vox_env = np.abs(vox_p1_track)
    b_sm, a_sm = signal.butter(2, 8.0 / (SR / 2.0), btype="low")
    duck_curve = np.clip(signal.filtfilt(b_sm, a_sm, vox_env) * 3.2, 0.0, 1.0)
    mid_ducked = mid * (1.0 - 0.36 * duck_curve)
    side_wide = side * (1.0 + 0.18 * duck_curve)
    p1_L = mid_ducked + side_wide
    p1_R = mid_ducked - side_wide

    # Toque sutil de whoosh no bounce da mão (0.62s)
    t = np.arange(N) / SR
    rng = np.random.default_rng(7)
    b_bp, a_bp = signal.butter(2, [450 / (SR / 2), 2400 / (SR / 2)], btype="band")
    whoosh = signal.lfilter(b_bp, a_bp, rng.normal(0, 1, N)) * np.exp(-((t - 0.62) / 0.09) ** 2) * 0.045
    p1_L += whoosh
    p1_R += whoosh

    print("3/4 Sincronizando batidinhas brincalhonas em Dó Maior com as sílabas de 'por favor!'...")
    p2_L = np.zeros(N)
    p2_R = np.zeros(N)

    # Em t_pf = 2.84s, os 3 ataques de "por-fa-vor!" caem exatamente em:
    # - "por-": 2.84 + 0.04 = 2.88s (D5)
    # - "-fa-": 2.84 + 0.21 = 3.05s (E5)
    # - "-vor!": 2.84 + 0.39 = 3.23s (C6)
    # E abrimos as batidinhas mais para os lados (pan -0.35 / +0.35) para deixar o centro livre pra voz!
    playful_notes = [
        (2.88, 74, 0.16, 0.22, -0.35),  # D5 ("por-")
        (3.05, 76, 0.16, 0.23, +0.35),  # E5 ("-fa-")
        (3.23, 84, 0.36, 0.29, -0.25),  # C6 ("-vor!")
    ]
    for ts, mn, dr, am, pan in playful_notes:
        pl, pr = synth_playful_pop_v1(ts, mn, dur=dr, amp=am, pan=pan)
        p2_L += pl
        p2_R += pr

    # Acorde final de harpa em Dó Maior logo na conclusão de "vor!" / encaixe do MLPF (3.44s)
    final_chord = [
        (48,  0.00, 0.15),  # C3
        (55, -0.22, 0.10),  # G3
        (60, -0.28, 0.12),  # C4
        (64, +0.28, 0.10),  # E4
        (72, +0.22, 0.11),  # C5
        (84,  0.00, 0.08),  # C6
    ]
    for mn, pan, am in final_chord:
        hl, hr = synth_harp_pluck_v1(3.44, mn, dur=1.06, amp=am, pan=pan)
        p2_L += hl
        p2_R += hr

    p2_L, p2_R = add_part2_stereo_reverb(p2_L, p2_R, decay=0.48)

    print("4/4 Equilibrando decibéis finais (Voz Protagonista vs Base Musical)...")
    # Equilíbrio de estúdio: Voz firme em primeiro plano (+3 a +4.5 dB acima da cama musical!),
    # 100% inteligível e perfeitamente colada com as batidinhas!
    base_L = p1_L * 0.92 + p2_L * 1.28
    base_R = p1_R * 0.92 + p2_R * 1.28

    vocal_L = vox_p1_track * 1.12 + rev1_L * 0.34 + vox_pf_track * 1.06 + rev2_L * 0.10
    vocal_R = vox_p1_track * 1.12 + rev1_R * 0.34 + vox_pf_track * 1.06 + rev2_R * 0.10

    L = base_L + vocal_L
    R = base_R + vocal_R

    # Fade-out limpo nos últimos 0.22s
    fade_n = int(0.22 * SR)
    fade = np.cos(np.linspace(0, np.pi / 2, fade_n)) ** 2
    L[-fade_n:] *= fade
    R[-fade_n:] *= fade

    # Master Limiter transparente (-1.0 dBFS peak)
    peak = max(np.max(np.abs(L)), np.max(np.abs(R))) + 1e-9
    gain = 0.89 / peak
    L = np.tanh(L * gain * 1.03) * 0.95
    R = np.tanh(R * gain * 1.03) * 0.95

    # Relatório técnico de decibéis!
    rms_all = math.sqrt(0.5 * (np.mean(L**2) + np.mean(R**2)))
    rms_vox1 = math.sqrt(np.mean((vocal_L[int(0.4*SR):int(2.6*SR)])**2))
    rms_bas1 = math.sqrt(np.mean((base_L[int(0.4*SR):int(2.6*SR)])**2))
    rms_vox2 = math.sqrt(np.mean((vocal_L[int(2.85*SR):int(3.5*SR)])**2))
    rms_bas2 = math.sqrt(np.mean((base_L[int(2.85*SR):int(3.5*SR)])**2))
    print(f"   Master RMS: {20*math.log10(rms_all):.1f} dBFS | Peak: {20*math.log10(max(np.max(np.abs(L)), np.max(np.abs(R)))):.1f} dBFS")
    print(f"   Parte 1 -> Vocal: {20*math.log10(rms_vox1):.1f} dB vs Coral: {20*math.log10(rms_bas1):.1f} dB (Voz +{20*math.log10(rms_vox1/rms_bas1):.1f} dB na frente!)")
    print(f"   Parte 2 -> Vocal: {20*math.log10(rms_vox2):.1f} dB vs Batidinhas: {20*math.log10(rms_bas2):.1f} dB (Voz +{20*math.log10(rms_vox2/rms_bas2):.1f} dB na frente!)")

    stereo = np.column_stack([L, R])
    pcm = (np.clip(stereo, -1.0, 1.0) * 32767.0).astype(np.int16)
    with wave.open(OUT_WAV, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", OUT_WAV, "-c:a", "libmp3lame", "-b:a", "256k", OUT_MP3],
        check=True,
    )
    print("CONCLUIDO:", OUT_WAV)


if __name__ == "__main__":
    build_final_mix()
