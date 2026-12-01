"""
Gerador de Jingle Musical da Vinheta MLPF (4.5s, 48kHz Estéreo)
Inspirado na melodia enviada pelo usuário:
- 0.00s - 0.55s: Swell suave + whoosh de antecipação
- 0.60s - 2.60s: Coro/Pad celestial etéreo com harpa brilhante ("Maiiiis Leeeads..." - melodia ascendente D5 -> F#5 -> A5 em Ré Maior)
- 2.65s - 3.25s: Staccato musical rapidinho e brincalhão (marimba/bell/vocalize agudo: "por-fa-vor!" em B5 -> A5 -> D6!)
- 3.25s - 4.50s: Acorde resolvido limpo com cauda de reverb celestial suave
"""

import math
import os
import wave
import numpy as np
from scipy import signal

SR = 48000
DUR = 4.5
N = int(SR * DUR)

BASE_DIR = r"c:\Users\PC\Antigravity\ss-Mais-Leads-Por-Favor\Identidade Visual\Vinheta-Canal-MLPF"
OUT_WAV = os.path.join(BASE_DIR, "assets", "jingle_mlpf_4.5s.wav")


def note_freq(midi):
    return 440.0 * (2.0 ** ((midi - 69) / 12.0))


def formant_choir_voice(t_arr, freq_arr, vowel="aa"):
    """Sintetiza uma voz de coro angelical suave usando múltiplos harmônicos + filtro de formantes."""
    phase = 2.0 * np.pi * np.cumsum(freq_arr) / SR
    # Onda rica mas macia (sawtooth suavizada + vibrato leve)
    sig = np.zeros_like(t_arr)
    for k in range(1, 14):
        amp = 1.0 / (k ** 1.25)
        sig += amp * np.sin(k * phase + (k * 0.3))

    # Formantes vocais aproximados (coro etéreo 'Aaah' / 'Ooooh')
    if vowel == "aa":
        formants = [(730, 90, 1.0), (1090, 110, 0.7), (2440, 150, 0.35)]
    elif vowel == "ii":
        formants = [(310, 60, 1.0), (2250, 130, 0.55), (3000, 180, 0.25)]
    else:  # "oo"
        formants = [(400, 70, 1.0), (800, 95, 0.65), (2400, 150, 0.25)]

    out = np.zeros_like(t_arr)
    for fc, bw, gain in formants:
        q = fc / bw
        b, a = signal.iirpeak(fc / (SR / 2.0), q)
        out += gain * signal.lfilter(b, a, sig)

    # Normalizar
    m = np.max(np.abs(out)) + 1e-9
    return out / m


def add_stereo_reverb(left, right, decay=0.58):
    """Reverb estéreo estilo catedral/celestial (comb + allpass simples com taps musicais)."""
    out_l = left.copy()
    out_r = right.copy()

    # Taps estéreo dessincronizados para amplitude celestial
    taps_l = [(0.043, 0.34), (0.079, 0.27), (0.131, 0.22), (0.197, 0.17), (0.281, 0.13), (0.389, 0.09), (0.521, 0.06)]
    taps_r = [(0.053, 0.34), (0.089, 0.27), (0.149, 0.22), (0.211, 0.17), (0.307, 0.13), (0.419, 0.09), (0.557, 0.06)]

    # Passa-baixa suave na cauda do reverb (som mais aveludado e divino)
    b_lp, a_lp = signal.butter(2, 3400 / (SR / 2.0), btype="low")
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

    # Cross-feed suave L <-> R
    out_l += rev_l + rev_r * 0.35
    out_r += rev_r + rev_l * 0.35
    return out_l, out_r


def make_env(n_samples, attack_s, release_s):
    env = np.ones(n_samples, dtype=np.float64)
    a = min(n_samples, max(1, int(attack_s * SR)))
    r = min(n_samples, max(1, int(release_s * SR)))
    env[:a] = np.sin(np.linspace(0, np.pi / 2, a)) ** 2
    env[-r:] = np.cos(np.linspace(0, np.pi / 2, r)) ** 2
    return env


def synth_harp_pluck(t_start, midi_note, dur=1.4, amp=0.18, pan=0.0):
    """Dedilhado brilhante de harpa/celesta para dar brilho celestial."""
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
    # Ataque macio
    att = min(n_len, int(0.008 * SR))
    sig[:att] *= np.linspace(0, 1, att)
    sig *= amp

    L = np.zeros(N)
    R = np.zeros(N)
    gl = math.sqrt(0.5 * (1.0 - pan))
    gr = math.sqrt(0.5 * (1.0 + pan))
    L[idx0:idx0 + n_len] = sig * gl
    R[idx0:idx0 + n_len] = sig * gr
    return L, R


def synth_playful_pop(t_start, midi_note, dur=0.19, amp=0.26, pan=0.0):
    """Nota curtinha, saltitante e divertida estilo marimba/bell para o 'por-fa-vor!'."""
    idx0 = int(t_start * SR)
    n_len = min(N - idx0, int(dur * SR))
    if n_len <= 0:
        return np.zeros(N), np.zeros(N)
    tt = np.arange(n_len) / SR
    f0 = note_freq(midi_note)
    # Pequeno pitch-up fofo no ataque (sensação divertida/engraçadinha)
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
    L[idx0:idx0 + n_len] = sig * gl
    R[idx0:idx0 + n_len] = sig * gr
    return L, R


def build_jingle():
    t = np.arange(N) / SR
    L = np.zeros(N, dtype=np.float64)
    R = np.zeros(N, dtype=np.float64)

    # 1. WHOOSH + POP SUAVE NO BOUNCE DA MÃO (0.42s -> 0.72s)
    rng = np.random.default_rng(7)
    noise = rng.normal(0, 1, N)
    b_bp, a_bp = signal.butter(2, [350 / (SR / 2), 2200 / (SR / 2)], btype="band")
    whoosh_src = signal.lfilter(b_bp, a_bp, noise)
    w_env = np.exp(-((t - 0.62) / 0.11) ** 2)
    L += whoosh_src * w_env * 0.14
    R += whoosh_src * w_env * 0.14

    # Sub-pop gostoso no pico da abertura da mão (0.68s)
    idx_pop = int(0.68 * SR)
    n_pop = int(0.22 * SR)
    tp = np.arange(n_pop) / SR
    f_pop = 190.0 * np.exp(-18.0 * tp) + 65.0
    pop_sig = np.sin(2 * np.pi * np.cumsum(f_pop) / SR) * np.exp(-14.0 * tp) * 0.24
    L[idx_pop:idx_pop + n_pop] += pop_sig
    R[idx_pop:idx_pop + n_pop] += pop_sig

    # 2. CORO CELESTIAL ("Maiiiis Leeeads...") — 0.55s a 2.65s
    # Acorde celestial em Ré Maior 9 (D4, F#4, A4, E5) + melodia vocalizada subindo (A4 -> D5 -> F#5)
    choir_start = int(0.50 * SR)
    choir_end = int(2.75 * SR)
    nc = choir_end - choir_start
    tc = np.arange(nc) / SR
    env_choir = make_env(nc, 0.35, 0.55)

    # Melodia principal (A4 -> D5 suave -> F#5 sustentado, com vibrato angelical)
    vib = 1.0 + 0.0045 * np.sin(2 * np.pi * 5.2 * tc)
    f_mel = np.where(
        tc < 0.75,
        note_freq(69) + (note_freq(74) - note_freq(69)) * np.clip(tc / 0.55, 0, 1),
        note_freq(74) + (note_freq(78) - note_freq(74)) * np.clip((tc - 0.75) / 0.45, 0, 1),
    ) * vib

    v_lead = formant_choir_voice(tc, f_mel, vowel="aa") * env_choir * 0.24
    v_harm1 = formant_choir_voice(tc, np.full(nc, note_freq(62)) * vib, vowel="oo") * env_choir * 0.16
    v_harm2 = formant_choir_voice(tc, np.full(nc, note_freq(66)) * vib, vowel="aa") * env_choir * 0.15
    v_harm3 = formant_choir_voice(tc, np.full(nc, note_freq(69)) * vib, vowel="ii") * env_choir * 0.13
    v_air = formant_choir_voice(tc, np.full(nc, note_freq(81)) * vib, vowel="oo") * env_choir * 0.09

    L[choir_start:choir_end] += v_lead * 0.95 + v_harm1 * 0.8 + v_harm2 * 1.1 + v_harm3 * 0.7 + v_air * 1.0
    R[choir_start:choir_end] += v_lead * 1.05 + v_harm1 * 1.1 + v_harm2 * 0.8 + v_harm3 * 1.1 + v_air * 0.8

    # 3. ARPEJO DE HARPA CELESTIAL ACOMPANHANDO A ABERTURA (0.64s - 1.55s)
    arp_notes = [
        (0.64, 62, -0.35),  # D4
        (0.76, 66, -0.15),  # F#4
        (0.88, 69,  0.05),  # A4
        (1.00, 74,  0.20),  # D5
        (1.14, 78,  0.35),  # F#5
        (1.30, 81,  0.10),  # A5
    ]
    for ts, mn, pan in arp_notes:
        hl, hr = synth_harp_pluck(ts, mn, dur=1.7, amp=0.14, pan=pan)
        L += hl
        R += hr

    # 4. STACCATO RAPIDINHO E ENGRAÇADINHO ("por-fa-vor!") — 2.68s a 3.15s
    # 3 notinhas rápidas e saltitantes sincronizadas com a contração para MLPF!
    playful_notes = [
        (2.68, 76, 0.16, 0.25, -0.18),  # E5 ("por-")
        (2.81, 78, 0.16, 0.27,  0.00),  # F#5 ("-fa-")
        (2.94, 86, 0.34, 0.34,  0.18),  # D6 ("-vor!" agudinho e alegre!)
    ]
    for ts, mn, dr, am, pan in playful_notes:
        pl, pr = synth_playful_pop(ts, mn, dur=dr, amp=am, pan=pan)
        L += pl
        R += pr

    # 5. ASSINATURA FINAL LIMPA NO ENCAIXE DO "MLPF" (3.15s - 4.35s)
    for mn, pan, amp in [(50, 0.0, 0.15), (62, -0.25, 0.12), (74, 0.25, 0.11), (86, 0.0, 0.08)]:
        hl, hr = synth_harp_pluck(3.12, mn, dur=1.35, amp=amp, pan=pan)
        L += hl
        R += hr

    # 6. REVERB CELESTIAL ESTÉREO
    L, R = add_stereo_reverb(L, R, decay=0.62)

    # Fade-out suave nos últimos 0.30s para não dar clique
    fade_n = int(0.30 * SR)
    fade = np.cos(np.linspace(0, np.pi / 2, fade_n)) ** 2
    L[-fade_n:] *= fade
    R[-fade_n:] *= fade

    # Limiter/Normalização limpa (-1.5 dBFS)
    peak = max(np.max(np.abs(L)), np.max(np.abs(R))) + 1e-9
    gain = 0.84 / peak
    L = np.tanh(L * gain * 1.05) * 0.92
    R = np.tanh(R * gain * 1.05) * 0.92

    stereo = np.column_stack([L, R])
    pcm = (np.clip(stereo, -1.0, 1.0) * 32767.0).astype(np.int16)

    os.makedirs(os.path.dirname(OUT_WAV), exist_ok=True)
    with wave.open(OUT_WAV, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    print("Jingle salvo em:", OUT_WAV)


if __name__ == "__main__":
    build_jingle()
