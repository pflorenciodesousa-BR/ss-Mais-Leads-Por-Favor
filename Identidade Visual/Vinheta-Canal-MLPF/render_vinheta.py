"""
Renderizador da Vinheta Oficial do Canal Mais Leads, Por Favor (MLPF)
1920x1080 @ 60fps | Duração: 4.5s (270 frames)
Paleta oficial: Verde Tático (#2D3E2C), Verde Musgo (#588048), Verde Limão (#E4FD97), Branco (#FFFFFF)
"""

import math
import os
import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ========================
# CONFIGURAÇÕES GERAIS
# ========================
W, H = 1920, 1080
FPS = 60
DURATION = 4.5
TOTAL_FRAMES = int(FPS * DURATION)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
FONTS_DIR = os.path.join(ASSETS_DIR, "fonts")
FRAMES_DIR = os.path.join(BASE_DIR, "_frames_45s")
STORYBOARD_DIR = os.path.join(BASE_DIR, "storyboard")

LOGO_OFICIAL = os.path.abspath(os.path.join(BASE_DIR, "..", "OFICIAL", "MLPF Oficial.png"))
PUNHO_PATH = os.path.join(ASSETS_DIR, "punho_fechado_clean.png")
ABRINDO_PATH = os.path.join(ASSETS_DIR, "mao_abrindo_clean.png")
JINGLE_WAV = os.path.join(ASSETS_DIR, "jingle_mlpf_v5_4.5s.wav")

FONT_BLACK = os.path.join(FONTS_DIR, "Montserrat-Black.ttf")
FONT_EXTRABOLD = os.path.join(FONTS_DIR, "Montserrat-ExtraBold.ttf")

# Cores oficiais MLPF
COL_VERDE_TATICO = (45, 62, 44)      # #2D3E2C
COL_VERDE_MUSGO = (88, 128, 72)      # #588048
COL_VERDE_LIMAO = (228, 253, 151)    # #E4FD97
COL_BRANCO = (255, 255, 255)         # #FFFFFF


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


def lerp(a, b, t):
    return a + (b - a) * t


def ease_out_cubic(t):
    t = clamp(t)
    return 1.0 - (1.0 - t) ** 3


def ease_in_out_cubic(t):
    t = clamp(t)
    if t < 0.5:
        return 4 * t * t * t
    return 1 - ((-2 * t + 2) ** 3) / 2


def ease_out_back(t, s=1.70158):
    t = clamp(t)
    return 1.0 + (s + 1.0) * ((t - 1.0) ** 3) + s * ((t - 1.0) ** 2)


# ========================
# FUNDO EM DEGRADÊ SUAVE
# ========================
def create_background_base():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy = W * 0.5, H * 0.44
    rx, ry = W * 0.68, H * 0.72
    dist = np.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)
    dist = np.clip(dist, 0.0, 1.35)

    t1 = np.clip(dist / 0.85, 0.0, 1.0)
    t2 = np.clip((dist - 0.65) / 0.70, 0.0, 1.0)

    c_center = np.array([76.0, 112.0, 62.0], dtype=np.float32)   # Verde Musgo iluminado
    c_mid = np.array([45.0, 62.0, 44.0], dtype=np.float32)       # #2D3E2C Verde Tático Escuro
    c_edge = np.array([28.0, 41.0, 28.0], dtype=np.float32)      # Bordas profundas suaves

    bg = c_center * (1.0 - t1[..., None]) + c_mid * t1[..., None]
    bg = bg * (1.0 - t2[..., None] * 0.65) + c_edge * (t2[..., None] * 0.65)

    rng = np.random.default_rng(42)
    bg += rng.uniform(-0.6, 0.6, size=bg.shape).astype(np.float32)
    bg = np.clip(bg, 0, 255).astype(np.uint8)
    return Image.fromarray(bg, mode="RGB").convert("RGBA")


def create_glow_layer(radius=430, color=COL_VERDE_LIMAO):
    size = radius * 2
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    d = np.sqrt((x - radius) ** 2 + (y - radius) ** 2) / radius
    alpha = np.clip(1.0 - d, 0.0, 1.0) ** 2.4
    arr = np.zeros((size, size, 4), dtype=np.uint8)
    arr[..., 0] = color[0]
    arr[..., 1] = color[1]
    arr[..., 2] = color[2]
    arr[..., 3] = (alpha * 255).astype(np.uint8)
    return Image.fromarray(arr, mode="RGBA")


def add_drop_shadow(img_rgba, offset=(0, 14), blur=18, opacity=0.28):
    pad = blur * 2 + max(abs(offset[0]), abs(offset[1]))
    w, h = img_rgba.size
    canvas = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    alpha = img_rgba.split()[3]
    shadow_alpha = alpha.point(lambda p: int(p * opacity))
    shadow = Image.new("RGBA", (w, h), (10, 18, 10, 0))
    shadow.putalpha(shadow_alpha)
    canvas.paste(shadow, (pad + offset[0], pad + offset[1]))
    canvas = canvas.filter(ImageFilter.GaussianBlur(blur))
    canvas.alpha_composite(img_rgba, (pad, pad))
    return canvas


def load_hand_sprite(path, target_size=520, with_shadow=True, y_shift=0):
    im = Image.open(path).convert("RGBA")
    im = im.resize((target_size, target_size), Image.Resampling.LANCZOS)
    if y_shift != 0:
        shifted = Image.new("RGBA", (target_size, target_size), (0, 0, 0, 0))
        shifted.alpha_composite(im, (0, y_shift))
        im = shifted
    if with_shadow:
        return add_drop_shadow(im, offset=(0, 14), blur=18, opacity=0.28)
    return im


def composite_transformed(base, sprite, cx, cy, scale_x=1.0, scale_y=1.0, angle=0.0, alpha=1.0):
    if alpha <= 0.005 or scale_x <= 0.01 or scale_y <= 0.01:
        return
    nw = max(1, int(round(sprite.width * scale_x)))
    nh = max(1, int(round(sprite.height * scale_y)))
    scaled = sprite.resize((nw, nh), Image.Resampling.LANCZOS)
    if abs(angle) > 0.05:
        scaled = scaled.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
    if alpha < 0.995:
        r, g, b, a = scaled.split()
        a = a.point(lambda p: int(p * alpha))
        scaled = Image.merge("RGBA", (r, g, b, a))
    px = int(round(cx - scaled.width / 2))
    py = int(round(cy - scaled.height / 2))
    base.alpha_composite(scaled, (px, py))


# ========================
# ANIMAÇÃO DA MÃO (4.5s) — TROCA 100% OPACA FRAME-BY-FRAME
# ========================
def get_hand_state(t):
    """
    0.00s - 0.38s: Entrada elástica do punho cerrado
    0.38s - 0.56s: Antecipação (recuo/compressão carregando energia)
    0.56s - 0.84s: BOUNCE PRA FRENTE abrindo os dedos (troca seca 100% opaca: punho -> abrindo -> Libras!)
    0.84s - 1.48s: Retorno para trás com bounce amortecido assentando no tamanho final
    1.48s - 4.50s: Flutuação viva sutil + micro-pulso no encaixe do MLPF (~2.95s)
    """
    cx, cy = W * 0.5, H * 0.415
    sx = sy = 1.0
    angle = 0.0
    pose = "aberta"

    if t < 0.38:
        p = t / 0.38
        sc = ease_out_back(p, s=1.4) * 0.86
        sx = sy = max(0.01, sc)
        angle = lerp(-10.0, -3.5, ease_out_cubic(p))
        cy += lerp(65, 0, ease_out_cubic(p))
        pose = "punho"
    elif t < 0.56:
        p = (t - 0.38) / 0.18
        e = ease_in_out_cubic(p)
        sx = lerp(0.86, 0.91, e)
        sy = lerp(0.86, 0.78, e)
        angle = lerp(-3.5, -7.0, e)
        cy += lerp(0, 14, e)
        pose = "punho"
    elif t < 0.84:
        p = (t - 0.56) / 0.28
        e = ease_out_cubic(p)
        sc = lerp(0.82, 1.24, e)
        stretch = math.sin(p * math.pi) * 0.06
        sx = sc * (1.0 - stretch * 0.35)
        sy = sc * (1.0 + stretch)
        angle = lerp(-7.0, 3.0, e)
        cy += lerp(14, -14, e)

        # Troca 100% opaca (pose-to-pose sem fantasma transparente!)
        if p < 0.22:
            pose = "punho"
        elif p < 0.52:
            pose = "abrindo"
        else:
            pose = "aberta"
    elif t < 1.48:
        p = (t - 0.84) / 0.64
        osc = math.exp(-4.8 * p) * math.cos(2.3 * math.pi * p)
        sc = 1.0 + 0.24 * osc
        sx = sy = sc
        angle = 3.0 * math.exp(-5.2 * p) * math.cos(2.0 * math.pi * p)
        cy += -14.0 * math.exp(-4.8 * p) * math.cos(2.0 * math.pi * p)
        pose = "aberta"
    else:
        ft = t - 1.48
        sc = 1.0 + 0.014 * math.sin(ft * 2.5)
        # Micro-pulso divertido quando o "por favor!"/MLPF encaixa em ~3.10s
        if 3.08 <= t <= 3.54:
            mp = (t - 3.08) / 0.46
            sc += 0.06 * math.exp(-6.0 * mp) * math.sin(mp * math.pi * 2.0)
        sx = sy = sc
        cy += math.sin(ft * 2.5 - 0.5) * 4.0
        angle = math.sin(ft * 1.7) * 0.8
        pose = "aberta"

    return cx, cy, sx, sy, angle, pose


def draw_pop_accent(frame, t, cx, cy):
    """Anel fino e risquinhos de energia em Verde Limão no pico da abertura (0.70s - 1.22s)."""
    if t < 0.70 or t > 1.22:
        return
    p = (t - 0.70) / 0.52
    e = ease_out_cubic(p)
    alpha = int(round((1.0 - p) ** 1.6 * 155))
    if alpha <= 2:
        return

    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    r = int(lerp(175, 355, e))
    width = max(2, int(lerp(8, 1, p)))
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(*COL_VERDE_LIMAO, alpha), width=width)

    for i in range(8):
        ang = math.radians(i * 45 + 22.5)
        r_in = lerp(220, 355, e)
        r_out = r_in + lerp(38, 8, p)
        x1 = cx + math.cos(ang) * r_in
        y1 = cy + math.sin(ang) * r_in
        x2 = cx + math.cos(ang) * r_out
        y2 = cy + math.sin(ang) * r_out
        draw.line((x1, y1, x2, y2), fill=(*COL_VERDE_LIMAO, int(alpha * 0.9)), width=max(2, int(lerp(6, 2, p))))

    frame.alpha_composite(overlay)


# ========================
# ANIMAÇÃO DO TEXTO (4.5s)
# Sincronizada com o jingle:
# - 0.85s - 1.30s: Entra 'MAIS LEADS, POR FAVOR'
# - 1.30s - 2.60s: Leitura confortável durante o coro celestial
# - 2.60s - 3.18s: Contração rápida/brincalhona para 'MLPF' no 'por-fa-vor!'
# - 3.18s - 4.50s: 'MLPF' cravado com barra Verde Limão
# ========================
def draw_text_animation(frame, t):
    if t < 0.85:
        return

    segments = [
        ("M", True),
        ("AIS ", False),
        ("L", True),
        ("EADS, ", False),
        ("P", True),
        ("OR ", False),
        ("F", True),
        ("AVOR", False),
    ]

    enter_p = clamp((t - 0.85) / 0.45)
    enter_e = ease_out_cubic(enter_p)

    contract_p = clamp((t - 2.80) / 0.52)
    contract_e = ease_in_out_cubic(contract_p)

    settle_scale = 1.0
    if t >= 3.22:
        sp = clamp((t - 3.22) / 0.42)
        settle_scale = 1.0 + 0.085 * math.exp(-5.8 * sp) * math.sin(sp * math.pi * 2.0)

    base_font_size = int(round(lerp(74, 122, contract_e) * settle_scale))
    sec_font_size = 74

    font_init = ImageFont.truetype(FONT_BLACK, max(12, base_font_size))
    font_sec = ImageFont.truetype(FONT_EXTRABOLD, sec_font_size)

    dummy = ImageDraw.Draw(Image.new("RGBA", (10, 10)))

    def text_w(txt, fnt):
        bb = dummy.textbbox((0, 0), txt, font=fnt)
        return bb[2] - bb[0]

    sec_alpha = clamp(1.0 - (contract_p / 0.42))
    sec_width_factor = 1.0 - contract_e
    letter_gap = lerp(0.0, 16.0, contract_e)

    widths = []
    for txt, is_init in segments:
        if is_init:
            widths.append(text_w(txt, font_init) + letter_gap)
        else:
            widths.append(text_w(txt, font_sec) * sec_width_factor)

    total_w = sum(widths) - letter_gap
    start_x = (W - total_w) / 2.0
    base_y = H * 0.77 + lerp(38, 0, enter_e)

    txt_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(txt_layer)

    cur_x = start_x
    for idx, (txt, is_init) in enumerate(segments):
        if is_init:
            alpha = int(round(255 * enter_e))
            col = (*COL_BRANCO, alpha)
            bb = dummy.textbbox((0, 0), txt, font=font_init)
            h_char = bb[3] - bb[1]
            y_pos = base_y - h_char / 2.0 - bb[1]
            draw.text((cur_x, y_pos), txt, font=font_init, fill=col)
            cur_x += widths[idx]
        else:
            if sec_alpha > 0.01 and widths[idx] > 1.0:
                alpha = int(round(255 * enter_e * sec_alpha))
                col = (242, 248, 240, alpha)
                bb = dummy.textbbox((0, 0), txt, font=font_sec)
                h_char = bb[3] - bb[1]
                y_pos = base_y - h_char / 2.0 - bb[1]
                draw.text((cur_x, y_pos), txt, font=font_sec, fill=col)
            cur_x += widths[idx]

    if contract_p > 0.55:
        lp = clamp((contract_p - 0.55) / 0.45)
        le = ease_out_cubic(lp)
        bar_w = lerp(0, total_w * 0.72, le)
        bar_h = 6
        bx1 = W / 2.0 - bar_w / 2.0
        by1 = base_y + 74
        draw.rounded_rectangle(
            (bx1, by1, bx1 + bar_w, by1 + bar_h),
            radius=3,
            fill=(*COL_VERDE_LIMAO, int(235 * le)),
        )

    shadow_alpha = txt_layer.split()[3].point(lambda p: int(p * 0.35))
    shadow = Image.new("RGBA", (W, H), (10, 18, 10, 0))
    shadow.putalpha(shadow_alpha)
    shadow = shadow.filter(ImageFilter.GaussianBlur(10))

    frame.alpha_composite(shadow, (0, 6))
    frame.alpha_composite(txt_layer)


def render_all():
    os.makedirs(FRAMES_DIR, exist_ok=True)
    os.makedirs(STORYBOARD_DIR, exist_ok=True)

    print("1/4 Gerando fundo degradê oficial...")
    bg_base = create_background_base()
    glow_img = create_glow_layer(radius=430, color=COL_VERDE_LIMAO)

    print("2/4 Carregando sprites das mãos...")
    sprites = {
        "punho": load_hand_sprite(PUNHO_PATH, target_size=520, with_shadow=True, y_shift=12),
        "abrindo": load_hand_sprite(ABRINDO_PATH, target_size=520, with_shadow=True, y_shift=12),
        "aberta": load_hand_sprite(LOGO_OFICIAL, target_size=520, with_shadow=False, y_shift=0),
    }

    print(f"3/4 Renderizando {TOTAL_FRAMES} frames (4.5s @ {FPS}fps)...")
    key_frames = {
        18: "01_punho_fechado_0.30s.png",
        40: "02_abrindo_bounce_0.67s.png",
        50: "03_pico_bounce_libras_0.83s.png",
        110: "04_texto_completo_1.83s.png",
        184: "05_contracao_mlpf_3.07s.png",
        225: "06_fechamento_mlpf_3.75s.png",
    }

    for i in range(TOTAL_FRAMES):
        t = i / FPS
        frame = bg_base.copy()

        cx, cy, sx, sy, angle, pose = get_hand_state(t)

        # Brilho celestial atrás da mão acompanhando o coro (0.55s - 4.50s)
        if 0.54 <= t <= 2.65:
            if t < 0.86:
                gp = (t - 0.54) / 0.32
                g_alpha = 0.24 * ease_out_cubic(gp)
                g_scale = lerp(0.55, 1.18, ease_out_cubic(gp))
            else:
                gp = (t - 0.86) / 1.79
                g_alpha = 0.24 - 0.14 * ease_out_cubic(gp)
                g_scale = lerp(1.18, 1.02, ease_out_cubic(gp))
            composite_transformed(frame, glow_img, cx, cy, g_scale, g_scale, 0.0, g_alpha)
        elif t > 2.65:
            composite_transformed(frame, glow_img, cx, cy, 1.0, 1.0, 0.0, 0.09)

        draw_pop_accent(frame, t, cx, cy)
        composite_transformed(frame, sprites[pose], cx, cy, sx, sy, angle, 1.0)
        draw_text_animation(frame, t)

        if t < 0.12:
            black = Image.new("RGBA", (W, H), (22, 32, 22, int(255 * (1.0 - t / 0.12))))
            frame.alpha_composite(black)

        out_rgb = frame.convert("RGB")
        out_rgb.save(os.path.join(FRAMES_DIR, f"frame_{i:04d}.png"), compress_level=1)

        if i in key_frames:
            out_rgb.save(os.path.join(STORYBOARD_DIR, key_frames[i]), compress_level=3)

        if (i + 1) % 45 == 0:
            print(f"   Frame {i + 1}/{TOTAL_FRAMES} ({t:.2f}s)")

    print("4/4 Montando grade de Storyboard + Vídeo MP4 com áudio via FFmpeg...")
    build_storyboard_sheet(key_frames)

    mp4_path = os.path.join(BASE_DIR, "Vinheta_MLPF_4.5s_V2_Celestial.mp4")
    cmd = [
        "ffmpeg", "-y",
        "-framerate", str(FPS),
        "-i", os.path.join(FRAMES_DIR, "frame_%04d.png"),
        "-i", JINGLE_WAV,
        "-c:v", "libx264",
        "-preset", "slow",
        "-crf", "16",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        "-movflags", "+faststart",
        mp4_path,
    ]
    subprocess.run(cmd, check=True)
    print("CONCLUIDO:", mp4_path)


def build_storyboard_sheet(key_frames):
    tw, th = 640, 360
    pad = 24
    header_h = 80
    sheet_w = tw * 3 + pad * 4
    sheet_h = th * 2 + pad * 3 + header_h + 60

    sheet = Image.new("RGB", (sheet_w, sheet_h), (24, 34, 24))
    draw = ImageDraw.Draw(sheet)
    font_title = ImageFont.truetype(FONT_BLACK, 34)
    font_cap = ImageFont.truetype(FONT_EXTRABOLD, 20)

    draw.text((pad, 24), "STORYBOARD VINHETA MLPF (4.5s | 1080p 60fps)", font=font_title, fill=COL_VERDE_LIMAO)

    labels = [
        (18, "1. Entrada: Punho Fechado (0.30s)"),
        (40, "2. Bounce p/ Frente: Abrindo (0.67s)"),
        (50, "3. Pico do Bounce: Libras (0.83s)"),
        (110, "4. Nome Completo + Coro (1.83s)"),
        (184, "5. Contracao p/ MLPF (3.07s)"),
        (225, "6. Assinatura Final: MLPF (3.75s)"),
    ]

    for idx, (frame_num, label) in enumerate(labels):
        col = idx % 3
        row = idx // 3
        x = pad + col * (tw + pad)
        y = header_h + pad + row * (th + pad + 32)
        im = Image.open(os.path.join(STORYBOARD_DIR, key_frames[frame_num])).resize((tw, th), Image.Resampling.LANCZOS)
        sheet.paste(im, (x, y))
        draw.rectangle((x, y, x + tw, y + th), outline=COL_VERDE_MUSGO, width=2)
        draw.text((x + 4, y + th + 6), label, font=font_cap, fill=COL_BRANCO)

    sheet.save(os.path.join(STORYBOARD_DIR, "STORYBOARD_COMPLETO.png"))


if __name__ == "__main__":
    render_all()
