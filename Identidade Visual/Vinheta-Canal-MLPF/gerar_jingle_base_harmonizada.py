"""
Gerador do Jingle Base Harmonizado (Sem Vocal) - Canal Mais Leads, Por Favor (MLPF)
4.50s | 48kHz Estéreo | Tom unificado: DÓ MAIOR (C Major, A4 = 439 Hz colado no sample do coral)

Une e harmoniza perfeitamente:
1. PARTE 1 (0.00s - 2.82s): Sample real 'floraphonic-heavenly-choir-transition-1-reverb-189875.mp3'
   (que está naturalmente em Dó Maior: C - E - G), pegando o swell divino do coral + micro-whoosh
   sutil no bounce da mão (0.62s).
2. TRANSIÇÃO (2.70s - 2.85s): Corte rápido mas macio (sem clique seco) preparando a quebra cômica.
3. PARTE 2 (2.85s - 4.50s): A EXATA segunda parte brincalhona do primeiro jingle (V1), transposta
   de Ré Maior para DÓ MAIOR (-2 semitons: D5 -> E5 -> C6 + resolução de harpa em Dó Maior),
   equilibrada em volume, EQ e imagem estéreo com a Parte 1!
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

# O sample do coral está levemente abaixo de 440Hz (~439Hz); alinhar o synth deixa a harmonia 100% pura!
A4_HZ = 439.0

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
CHOIR_MP3 = os.path.join(ASSETS_DIR, "floraphonic-heavenly-choir-transition-1-reverb-189875.mp3")
OUT_WAV = os.path.join(ASSETS_DIR, "jingle_mlpf_base_harmonizada.wav")
OUT_MP3 = os.path.join(ASSETS_DIR, "jingle_mlpf_base_harmonizada.mp3")


def note_freq(midi):
    return A4_HZ * (2.0 ** ((midi - 69) / 12.0))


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


def add_part2_stereo_reverb(left, right, decay=0.52):
    """Mesmo reverb cristalino da V1 para preservar 100% o timbre brincalhão aprovado pelo Pedro."""
    out_l = left.copy()
    out_r = right.copy()

    taps_l = [(0.043, 0.30), (0.079, 0.24), (0.131, 0.18), (0.197, 0.14), (0.281, 0.10), (0.389, 0.06)]
    taps_r = [(0.053, 0.30), (0.089, 0.24), (0.149, 0.18), (0.211, 0.14), (0.307, 0.10), (0.419, 0.06)]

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

    out_l += rev_l + rev_r * 0.32
    out_r += rev_r + rev_l * 0.32
    return out_l, out_r


def synth_playful_pop_v1(t_start, midi_note, dur=0.19, amp=0.30, pan=0.0):
    """Exatamente a função synth_playful_pop do primeiro jingle (V1), agora afinada em Dó Maior!"""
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


def synth_harp_pluck_v1(t_start, midi_note, dur=1.30, amp=0.16, pan=0.0):
    """Exatamente a função synth_harp_pluck do primeiro jingle (V1), resolvendo em Dó Maior!"""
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


def build_base_harmonizada():
    print("1/3 Carregando o coral celestial oficial (floraphonic - Dó Maior)...")
    ch_L, ch_R = load_stereo_mp3(CHOIR_MP3)

    # Recortamos a subida mais angelical e radiante do sample (2.52s a 5.34s -> 2.82s de duração),
    # exatamente onde o coral abre o acorde luminoso de Dó Maior como no rascunho do Pedro!
    s_start = int(2.52 * SR)
    s_len = int(2.84 * SR)
    seg_L = ch_L[s_start : s_start + s_len].copy()
    seg_R = ch_R[s_start : s_start + s_len].copy()

    # Envelope macio na entrada (0.00s -> 0.45s) e corte rápido/musical na quebra (2.68s -> 2.83s)
    env = np.ones(s_len)
    fi = int(0.45 * SR)
    fo = int(0.15 * SR)
    env[:fi] = np.sin(np.linspace(0, np.pi / 2, fi)) ** 1.6
    env[-fo:] = np.cos(np.linspace(0, np.pi / 2, fo)) ** 2
    seg_L *= env
    seg_R *= env

    p1_L = np.zeros(N)
    p1_R = np.zeros(N)
    p1_L[:s_len] = seg_L * 1.12
    p1_R[:s_len] = seg_R * 1.12

    # Toque sutil de brilho de abertura no bounce da mão (0.58s - 0.72s) em Dó Maior puro,
    # bem discreto apenas para colar o movimento visual da mão abrindo com o coral!
    t = np.arange(N) / SR
    rng = np.random.default_rng(7)
    noise = rng.normal(0, 1, N)
    b_bp, a_bp = signal.butter(2, [450 / (SR / 2), 2400 / (SR / 2)], btype="band")
    whoosh = signal.lfilter(b_bp, a_bp, noise) * np.exp(-((t - 0.62) / 0.09) ** 2) * 0.055
    p1_L += whoosh
    p1_R += whoosh

    print("2/3 Gerando Parte 2 (efeito brincalhão da V1) harmonizada em DÓ MAIOR...")
    p2_L = np.zeros(N)
    p2_R = np.zeros(N)

    # Na V1 (Ré Maior) era: E5 (76) -> F#5 (78) -> D6 (86) + harpa final em D (50, 62, 74, 86).
    # Transposto -2 semitons para DÓ MAIOR (mesma relação melódica 2 -> 3 -> 8 sobre o coral C-E-G!):
    #   2.85s: D5 (74)
    #   2.98s: E5 (76)
    #   3.11s: C6 (84 - agudinho alegre resolvendo cravado na tônica Dó!)
    playful_notes = [
        (2.85, 74, 0.16, 0.30, -0.18),  # D5 (2ª de Dó Maior)
        (2.98, 76, 0.16, 0.32,  0.00),  # E5 (3ª maior de Dó Maior)
        (3.11, 84, 0.36, 0.40, +0.18),  # C6 (Tônica Dó oitava acima!)
    ]
    for ts, mn, dr, am, pan in playful_notes:
        pl, pr = synth_playful_pop_v1(ts, mn, dur=dr, amp=am, pan=pan)
        p2_L += pl
        p2_R += pr

    # Resolução cristalina do acorde de Dó Maior no encaixe do "MLPF" (3.29s - 4.45s),
    # idêntica à assinatura final da V1, mas em Dó Maior (C3, G3, C4, E4, C5, C6)!
    final_chord = [
        (48,  0.00, 0.16),  # C3 (base quente)
        (55, -0.20, 0.11),  # G3 (quinta)
        (60, -0.25, 0.13),  # C4
        (64, +0.25, 0.11),  # E4 (terça doce que cola com o coral!)
        (72, +0.20, 0.12),  # C5
        (84,  0.00, 0.09),  # C6
    ]
    for mn, pan, am in final_chord:
        hl, hr = synth_harp_pluck_v1(3.29, mn, dur=1.20, amp=am, pan=pan)
        p2_L += hl
        p2_R += hr

    p2_L, p2_R = add_part2_stereo_reverb(p2_L, p2_R, decay=0.50)

    print("3/3 Equilibrando níveis entre Parte 1 e Parte 2 e masterizando...")
    # Nivelar loudness percebido entre o coral e a Parte 2 (no rascunho a Parte 2 estava um pouco baixa;
    # aqui deixamos as duas com presença super equilibrada!)
    L = p1_L * 1.00 + p2_L * 1.15
    R = p1_R * 1.00 + p2_R * 1.15

    # Fade-out limpo nos últimos 0.28s
    fade_n = int(0.28 * SR)
    fade = np.cos(np.linspace(0, np.pi / 2, fade_n)) ** 2
    L[-fade_n:] *= fade
    R[-fade_n:] *= fade

    # Limiter macio / normalização (-1.2 dBFS)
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

    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", OUT_WAV, "-c:a", "libmp3lame", "-b:a", "256k", OUT_MP3],
        check=True,
    )
    print("CONCLUIDO WAV:", OUT_WAV)
    print("CONCLUIDO MP3:", OUT_MP3)


if __name__ == "__main__":
    build_base_harmonizada()
