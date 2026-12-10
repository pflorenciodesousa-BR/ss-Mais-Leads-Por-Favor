"""
Motor de Renderização da VINHETA 2.0 (Remodelada Minimalista de Alta Qualidade) - MLPF
1920x1080 (Full HD) + 3840x2160 (4K Ultra HD) @ 60fps | Duração: 4.50s (270 frames)

Evoluções técnicas sobre a Vinheta 1.0 (ZERO confetes/faíscas/poluição — 100% foco em qualidade pura):
1. Articulação Elástica Contínua dos Dedos a 60fps (Radial Finger Flex Warp + Poses Intermediárias):
   Os 3 dedos do sinal de Libras (polegar, indicador e mindinho) desenrolam continuamente do punho,
   abrem em leque elástico (+9% overshoot no pico do bounce) e relaxam em mola amortecida a 60fps
   até assentar 100% na geometria intocada da logo oficial (MLPF Oficial.png)!
2. Sombra Dinâmica 2.5D em tempo real (separada da mão: aproxima e concentra na antecipação;
   descola para baixo e difunde quando a mão salta na direção da câmera).
3. Motion Blur Temporal Real (obturador 140° multi-amostrado nos movimentos rápidos).
4. Fundo degradê verde oficial (#588048 -> #2D3E2C) anti-banding com iluminação atmosférica limpa
   sincronizada com o coral e com as sílabas da Logo Sonora Oficial (zero raios, zero confetes).
5. Tipografia Montserrat na baseline com motion-blur horizontal sutil durante a contração para MLPF.
"""

import math
import os
import subprocess
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

W, H = 1920, 1080
FPS = 60
DURATION = 4.5
TOTAL_FRAMES = int(FPS * DURATION)

BASE_V2 = os.path.dirname(os.path.abspath(__file__))
BASE_V1 = os.path.abspath(os.path.join(BASE_V2, "..", "Vinheta-Canal-MLPF"))
LOGO_OFICIAL = os.path.abspath(os.path.join(BASE_V2, "..", "OFICIAL", "MLPF Oficial.png"))

ASSETS_V2 = os.path.join(BASE_V2, "assets_2_0")
FRAMES_V2 = os.path.join(BASE_V2, "_frames_2_0")
SB_V2 = os.path.join(BASE_V2, "storyboard_2_0")
READY_V2 = os.path.join(BASE_V2, "00 - PAU NA MÁQUINA 2.0 (Vinheta Remodelada Pronta)")

FONTS_DIR = os.path.join(BASE_V1, "assets", "fonts")
FONT_BLACK = os.path.join(FONTS_DIR, "Montserrat-Black.ttf")
FONT_EXTRABOLD = os.path.join(FONTS_DIR, "Montserrat-ExtraBold.ttf")

AUDIO_OFICIAL = os.path.join(
    BASE_V1,
    "00 - PAU NA MÁQUINA (Vinheta Pronta pra Usar)",
    "03 - Logo Sonora Oficial Pronta (Instrumental + Voz).wav",
)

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
    return 4 * t * t * t if t < 0.5 else 1.0 - ((-2 * t + 2) ** 3) / 2.0


def ease_out_back(t, s=1.55):
    t = clamp(t)
    return 1.0 + (s + 1.0) * ((t - 1.0) ** 3) + s * ((t - 1.0) ** 2)


def extract_blue_chroma(src_jpg, dst_png):
    im = Image.open(src_jpg).convert("RGB")
    arr = np.array(im, dtype=np.float32)
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    blueness = b - np.maximum(r, g)
    alpha = np.clip((55.0 - blueness) / 38.0, 0.0, 1.0)
    solid = ndimage.binary_fill_holes(alpha > 0.5)
    labeled, n = ndimage.label(solid)
    if n > 0:
        sizes = ndimage.sum(solid, labeled, range(1, n + 1))
        main_mask = labeled == (np.argmax(sizes) + 1)
        keep = ndimage.binary_dilation(main_mask, iterations=2)
        alpha = np.where(keep, alpha, 0.0)
    edge = (alpha > 0.0) & (blueness > 4.0)
    out = arr.copy()
    out[edge] = [255.0, 255.0, 255.0]
    alpha_img = Image.fromarray(np.clip(alpha * 255.0, 0, 255).astype(np.uint8), mode="L").filter(ImageFilter.GaussianBlur(0.55))
    rgba = np.dstack([np.clip(out, 0, 255).astype(np.uint8), np.array(alpha_img)])
    Image.fromarray(rgba, mode="RGBA").save(dst_png)


def load_clean_sticker_hand(path, canvas_size=640, y_shift=0, strip_baked_shadow=False):
    """Padroniza sprite em 640x640 (com margem extra para os dedos abrirem em overshoot sem cortar!)."""
    im = Image.open(path).convert("RGBA")
    if strip_baked_shadow:
        arr = np.array(im, dtype=np.float32)
        a = arr[..., 3]
        lum = (arr[..., 0] + arr[..., 1] + arr[..., 2]) / 3.0
        is_shadow = (a < 210) & (lum < 215)
        a_clean = np.where(is_shadow, 0.0, np.clip((a - 90.0) / 150.0, 0.0, 1.0) * 255.0)
        interior = ndimage.binary_fill_holes(a_clean > 128)
        a_final = np.where(interior, 255.0, a_clean)
        border = (~interior) & (a_final > 2.0)
        arr[border, :3] = 255.0
        a_img = Image.fromarray(a_final.astype(np.uint8), mode="L").filter(ImageFilter.GaussianBlur(0.6))
        arr[..., 3] = np.array(a_img, dtype=np.float32)
        im = Image.fromarray(arr.astype(np.uint8), mode="RGBA")

    inner = int(round(canvas_size * 0.88))
    im = im.resize((inner, inner), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
    pad = (canvas_size - inner) // 2
    canvas.alpha_composite(im, (pad, pad + y_shift))
    return canvas


# Pré-calcula grade de coordenadas 640x640 para deformação elástica instantânea dos dedos a 60fps
_GRID_SIZE = 640
_GY, _GX = np.mgrid[0:_GRID_SIZE, 0:_GRID_SIZE].astype(np.float32)


def warp_fingers_elastic(sprite_rgba, flex_amount):
    """
    Articulação elástica contínua dos dedos (polegar, indicador e mindinho) preservando a palma 100% intacta!
    flex_amount:
      0.00 -> 100% idêntico ao sprite original (zero deformação)
     +0.10 -> overshoot elástico (dedos 10% mais esticados e leque +6° aberto no pico do bounce!)
     -0.18 -> dedos levemente recolhidos em direção à palma durante a abertura
    """
    if abs(flex_amount) < 0.002:
        return sprite_rgba

    arr = np.array(sprite_rgba, dtype=np.float32)
    # Centro da palma no canvas 640x640
    px, py = 345.0, 410.0
    dx = _GX - px
    dy = _GY - py
    r = np.sqrt(dx * dx + dy * dy) + 1e-5
    theta = np.arctan2(dy, dx)  # -pi a +pi; topo é -pi/2, esquerda (polegar) é +-pi, direita (mindinho) é -pi/4

    # Máscara suave que protege a palma inferior (dy > 10) e o miolo (r < 105),
    # atuando apenas nas extremidades superiores/laterais onde estão polegar, indicador e mindinho!
    r_weight = np.clip((r - 105.0) / 135.0, 0.0, 1.0)
    r_weight = r_weight * r_weight * (3.0 - 2.0 * r_weight)
    up_weight = np.clip((45.0 - dy) / 110.0, 0.0, 1.0)
    w = r_weight * up_weight

    # Alongamento radial elástico dos dedos + abertura angular em leque em torno do eixo central (-1.75 rad)
    axis = -1.75
    d_ang = np.arctan2(np.sin(theta - axis), np.cos(theta - axis))

    # Mapeamento inverso (destino -> origem)
    r_src = r / (1.0 + flex_amount * 0.95 * w)
    theta_src = theta - (d_ang * flex_amount * 0.55 * w)

    src_x = px + r_src * np.cos(theta_src)
    src_y = py + r_src * np.sin(theta_src)

    coords = np.array([src_y, src_x])
    out = np.zeros_like(arr)
    # Usar alpha pré-multiplicado evita halo nas bordas durante interpolação
    a_norm = arr[..., 3] / 255.0
    for c in range(3):
        ch_pre = arr[..., c] * a_norm
        w_ch = ndimage.map_coordinates(ch_pre, coords, order=1, mode="constant", cval=0.0)
        out[..., c] = w_ch
    w_a = ndimage.map_coordinates(arr[..., 3], coords, order=1, mode="constant", cval=0.0)
    out[..., 3] = np.clip(w_a, 0.0, 255.0)
    safe_a = np.maximum(out[..., 3] / 255.0, 1e-4)
    for c in range(3):
        out[..., c] = np.where(out[..., 3] > 0.5, np.clip(out[..., c] / safe_a, 0.0, 255.0), 0.0)

    return Image.fromarray(out.astype(np.uint8), mode="RGBA")


def create_cinematic_green_bg():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy = W * 0.5, H * 0.43
    rx, ry = W * 0.66, H * 0.72
    dist = np.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)
    dist = np.clip(dist, 0.0, 1.40)

    t1 = np.clip(dist / 0.90, 0.0, 1.0)
    t1 = t1 * t1 * (3.0 - 2.0 * t1)
    t2 = np.clip((dist - 0.60) / 0.80, 0.0, 1.0)
    t2 = t2 * t2 * (3.0 - 2.0 * t2)

    c_center = np.array([82.0, 120.0, 66.0], dtype=np.float32)
    c_mid = np.array([45.0, 62.0, 44.0], dtype=np.float32)
    c_edge = np.array([24.0, 35.0, 24.0], dtype=np.float32)

    bg = c_center * (1.0 - t1[..., None]) + c_mid * t1[..., None]
    bg = bg * (1.0 - t2[..., None] * 0.70) + c_edge * (t2[..., None] * 0.70)

    rng = np.random.default_rng(2026)
    bg += rng.normal(0.0, 0.45, size=bg.shape).astype(np.float32)
    bg = np.clip(bg, 0, 255).astype(np.uint8)
    return Image.fromarray(bg, mode="RGB").convert("RGBA")


def create_soft_ambient_bloom(radius=500):
    size = radius * 2
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    d = np.sqrt((x - radius) ** 2 + (y - radius) ** 2) / radius
    alpha = np.exp(-3.2 * (d ** 2)) * np.clip(1.0 - d, 0.0, 1.0)
    arr = np.zeros((size, size, 4), dtype=np.uint8)
    arr[..., 0] = 195
    arr[..., 1] = 232
    arr[..., 2] = 138
    arr[..., 3] = np.clip(alpha * 255.0, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, mode="RGBA")


def get_hand_kinematics_2_0(t):
    """
    Retorna: (cx, cy, sx, sy, angle, pose_idx, finger_flex, z_height)
    poses:
      0 = punho fechado
      1 = punho destravando (mao_inbetween_25)
      2 = meio-aberta (mao_abrindo_clean) com flex contínuo
      3 = mão oficial Libras (MLPF Oficial) com flex elástico contínuo (+0.11 overshoot -> 0.00 repouso!)
    """
    cx, cy = W * 0.5, H * 0.42
    sx = sy = 0.92
    angle = 0.0
    pose_idx = 3
    finger_flex = 0.0
    z_height = 0.0

    if t < 0.36:
        p = t / 0.36
        sc = ease_out_back(p, s=1.35) * 0.82
        sx = sy = max(0.01, sc)
        angle = lerp(-9.0, -3.0, ease_out_cubic(p))
        cy += lerp(58.0, 0.0, ease_out_cubic(p))
        z_height = lerp(-0.2, 0.0, ease_out_cubic(p))
        pose_idx = 0
    elif t < 0.55:
        p = (t - 0.36) / 0.19
        e = ease_in_out_cubic(p)
        sx = lerp(0.82, 0.87, e)
        sy = lerp(0.82, 0.74, e)
        angle = lerp(-3.0, -6.5, e)
        cy += lerp(0.0, 15.0, e)
        z_height = lerp(0.0, -0.35, e)
        pose_idx = 0 if p < 0.78 else 1
    elif t < 0.84:
        # BOUNCE PARA FRENTE COM ARTICULAÇÃO ELÁSTICA CONTÍNUA DOS DEDOS!
        p = (t - 0.55) / 0.29
        e = ease_out_cubic(p)
        sc = lerp(0.78, 1.14, e)
        stretch = math.sin(p * math.pi) * 0.055
        sx = sc * (1.0 - stretch * 0.32)
        sy = sc * (1.0 + stretch)
        angle = lerp(-6.5, 2.8, e)
        cy += lerp(15.0, -16.0, e)
        z_height = lerp(-0.35, 1.0, e)

        if p < 0.15:
            pose_idx = 1
            finger_flex = 0.0
        elif p < 0.44:
            # Pose meio-aberta crescendo elasticamente os dedos de -0.10 até +0.10!
            k = (p - 0.15) / 0.29
            pose_idx = 2
            finger_flex = lerp(-0.10, +0.10, k)
        else:
            # Entra na Mão Oficial desenrolando de -0.12 até o PICO DE OVERSHOOT +0.11!
            k = (p - 0.44) / 0.56
            pose_idx = 3
            finger_flex = lerp(-0.12, +0.11, ease_out_cubic(k))
    elif t < 1.54:
        # Retorno elástico amortecido: tanto a escala quanto a abertura dos dedos vibram como mola até 0.00!
        p = (t - 0.84) / 0.70
        osc = math.exp(-4.9 * p) * math.cos(2.25 * math.pi * p)
        sc = 0.92 + 0.22 * osc
        sx = sy = sc
        angle = 2.8 * math.exp(-5.2 * p) * math.cos(2.0 * math.pi * p)
        cy += -16.0 * math.exp(-4.9 * p) * math.cos(2.0 * math.pi * p)
        z_height = 1.0 * math.exp(-4.5 * p) * math.cos(1.8 * math.pi * p)
        pose_idx = 3
        finger_flex = 0.11 * math.exp(-5.4 * p) * math.cos(2.6 * math.pi * p)
    else:
        ft = t - 1.54
        sc = 0.92 + 0.011 * math.sin(ft * 2.4)
        finger_flex = 0.008 * math.sin(ft * 2.4 + 0.4)
        # Micro-reação alegre nos dedos nas 3 sílabas de "por-fa-vor!" (2.85s - 3.55s)
        if 2.85 <= t <= 3.55:
            mp = (t - 2.85) / 0.70
            pulse = math.exp(-4.2 * mp) * math.sin(mp * math.pi * 2.5)
            sc += 0.038 * pulse
            finger_flex += 0.035 * pulse
        sx = sy = sc
        cy += math.sin(ft * 2.4 - 0.5) * 3.5
        angle = math.sin(ft * 1.6) * 0.7
        z_height = 0.05 * math.sin(ft * 2.4)
        pose_idx = 3

    return cx, cy, sx, sy, angle, pose_idx, finger_flex, z_height


def render_hand_with_25d_shadow(canvas, sprites, t, motion_blur_samples=1):
    dt_shutter = (1.0 / FPS) * 0.42
    if motion_blur_samples <= 1:
        sub_times = [(t, 1.0)]
    else:
        offsets = np.linspace(-dt_shutter * 0.5, dt_shutter * 0.5, motion_blur_samples)
        weights = np.array([0.18, 0.32, 0.32, 0.18][:motion_blur_samples], dtype=np.float32)
        weights /= weights.sum()
        sub_times = list(zip(np.clip(t + offsets, 0.0, DURATION), weights))

    # 1. Sombra 2.5D separada da mão
    cx0, cy0, sx0, sy0, ang0, pidx0, flex0, z0 = get_hand_kinematics_2_0(t)
    sp0 = warp_fingers_elastic(sprites[pidx0], flex0)
    sh_sx = sx0 * (1.0 + 0.05 * max(0.0, z0))
    sh_sy = sy0 * (1.0 + 0.05 * max(0.0, z0))
    nw = max(1, int(round(sp0.width * sh_sx)))
    nh = max(1, int(round(sp0.height * sh_sy)))
    sp_scaled = sp0.resize((nw, nh), Image.Resampling.BILINEAR)
    if abs(ang0) > 0.05:
        sp_scaled = sp_scaled.rotate(ang0, resample=Image.Resampling.BILINEAR, expand=True)

    sh_offset_y = int(round(17.0 + 21.0 * z0))
    sh_offset_x = int(round(3.0 * z0))
    sh_blur = max(6.0, 17.0 + 14.0 * z0)
    sh_opacity = clamp(0.31 - 0.09 * z0, 0.16, 0.40)

    pad = int(math.ceil(sh_blur * 2.5))
    sh_alpha = sp_scaled.split()[3].point(lambda p: int(p * sh_opacity))
    sh_box = Image.new("RGBA", (sp_scaled.width + pad * 2, sp_scaled.height + pad * 2), (8, 14, 8, 0))
    sh_inner = Image.new("RGBA", sp_scaled.size, (8, 14, 8, 0))
    sh_inner.putalpha(sh_alpha)
    sh_box.paste(sh_inner, (pad, pad))
    sh_box = sh_box.filter(ImageFilter.GaussianBlur(sh_blur))

    spx = int(round(cx0 + sh_offset_x - sh_box.width / 2))
    spy = int(round(cy0 + sh_offset_y - sh_box.height / 2))
    canvas.alpha_composite(sh_box, (spx, spy))

    # 2. Mão com motion blur real de obturador
    if len(sub_times) == 1:
        nw = max(1, int(round(sp0.width * sx0)))
        nh = max(1, int(round(sp0.height * sy0)))
        hand_im = sp0.resize((nw, nh), Image.Resampling.LANCZOS)
        if abs(ang0) > 0.05:
            hand_im = hand_im.rotate(ang0, resample=Image.Resampling.BICUBIC, expand=True)
        px = int(round(cx0 - hand_im.width / 2))
        py = int(round(cy0 - hand_im.height / 2))
        canvas.alpha_composite(hand_im, (px, py))
    else:
        acc = np.zeros((H, W, 4), dtype=np.float32)
        for st, w_sub in sub_times:
            cx, cy, sx, sy, ang, pidx, flx, _ = get_hand_kinematics_2_0(float(st))
            sp = warp_fingers_elastic(sprites[pidx], flx)
            nw = max(1, int(round(sp.width * sx)))
            nh = max(1, int(round(sp.height * sy)))
            him = sp.resize((nw, nh), Image.Resampling.LANCZOS)
            if abs(ang) > 0.05:
                him = him.rotate(ang, resample=Image.Resampling.BICUBIC, expand=True)
            layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            px = int(round(cx - him.width / 2))
            py = int(round(cy - him.height / 2))
            layer.paste(him, (px, py))
            arr = np.array(layer, dtype=np.float32)
            a_norm = arr[..., 3:4] / 255.0
            acc[..., :3] += arr[..., :3] * a_norm * w_sub
            acc[..., 3:4] += arr[..., 3:4] * w_sub

        a_out = np.clip(acc[..., 3:4], 0.0, 255.0)
        rgb_out = np.where(a_out > 0.5, acc[..., :3] / np.maximum(a_out / 255.0, 1e-4), 0.0)
        merged = np.dstack([np.clip(rgb_out, 0, 255).astype(np.uint8), a_out.astype(np.uint8)])
        canvas.alpha_composite(Image.fromarray(merged, mode="RGBA"))


def draw_typography_2_0(frame, t):
    if t < 0.82:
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

    enter_p = clamp((t - 0.82) / 0.46)
    enter_e = ease_out_cubic(enter_p)

    contract_p = clamp((t - 2.82) / 0.50)
    contract_e = ease_in_out_cubic(contract_p)

    settle_scale = 1.0
    if t >= 3.24:
        sp = clamp((t - 3.24) / 0.42)
        settle_scale = 1.0 + 0.075 * math.exp(-6.0 * sp) * math.sin(sp * math.pi * 2.0)

    init_size = int(round(lerp(74, 122, contract_e) * settle_scale))
    font_init = ImageFont.truetype(FONT_BLACK, max(12, init_size))
    font_sec = ImageFont.truetype(FONT_EXTRABOLD, 74)

    dummy = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    sec_alpha = clamp(1.0 - (contract_p / 0.38))
    sec_width_factor = 1.0 - contract_e
    letter_gap = lerp(0.0, 16.0, contract_e)

    widths = []
    for txt, is_init in segments:
        if is_init:
            widths.append(dummy.textlength(txt, font=font_init) + letter_gap)
        else:
            widths.append(dummy.textlength(txt, font=font_sec) * sec_width_factor)

    total_w = sum(widths) - letter_gap
    start_x = (W - total_w) / 2.0
    baseline_y = H * 0.81 + lerp(34.0, 0.0, enter_e)

    init_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sec_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d_init = ImageDraw.Draw(init_layer)
    d_sec = ImageDraw.Draw(sec_layer)

    cur_x = start_x
    for idx, (txt, is_init) in enumerate(segments):
        if is_init:
            alpha = int(round(255 * enter_e))
            d_init.text((cur_x, baseline_y), txt, font=font_init, fill=(*COL_BRANCO, alpha), anchor="ls")
            cur_x += widths[idx]
        else:
            if sec_alpha > 0.01 and widths[idx] > 1.0:
                alpha = int(round(255 * enter_e * (sec_alpha ** 1.3)))
                d_sec.text((cur_x, baseline_y), txt, font=font_sec, fill=(242, 248, 240, alpha), anchor="ls")
            cur_x += widths[idx]

    if 0.02 < contract_p < 0.42:
        blur_r = math.sin((contract_p / 0.42) * math.pi) * 3.2
        if blur_r > 0.3:
            sec_layer = sec_layer.filter(ImageFilter.GaussianBlur(blur_r))

    if 0.15 < contract_p < 0.85:
        vel = math.sin(((contract_p - 0.15) / 0.70) * math.pi)
        if vel > 0.25:
            blurred_init = init_layer.filter(ImageFilter.BoxBlur((vel * 2.2, 0.0)))
            init_layer = Image.blend(init_layer, blurred_init, 0.45)

    txt_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    txt_layer.alpha_composite(sec_layer)
    txt_layer.alpha_composite(init_layer)

    if contract_p > 0.52:
        lp = clamp((contract_p - 0.52) / 0.48)
        le = ease_out_cubic(lp)
        bar_w = lerp(0.0, total_w * 0.72, le)
        bx1 = W / 2.0 - bar_w / 2.0
        by1 = baseline_y + 22
        d_bar = ImageDraw.Draw(txt_layer)
        d_bar.rounded_rectangle(
            (bx1, by1, bx1 + bar_w, by1 + 6),
            radius=3,
            fill=(*COL_VERDE_LIMAO, int(round(238 * le))),
        )

    sh_a = txt_layer.split()[3].point(lambda p: int(p * 0.36))
    sh = Image.new("RGBA", (W, H), (8, 14, 8, 0))
    sh.putalpha(sh_a)
    sh = sh.filter(ImageFilter.GaussianBlur(11))

    frame.alpha_composite(sh, (0, 7))
    frame.alpha_composite(txt_layer)


def build_storyboard_2_0(key_frames):
    os.makedirs(SB_V2, exist_ok=True)
    tw, th = 640, 360
    pad = 24
    hh = 82
    sw = tw * 3 + pad * 4
    sh = th * 2 + pad * 3 + hh + 62

    sheet = Image.new("RGB", (sw, sh), (20, 29, 20))
    draw = ImageDraw.Draw(sheet)
    ft = ImageFont.truetype(FONT_BLACK, 32)
    fc = ImageFont.truetype(FONT_EXTRABOLD, 20)
    draw.text((pad, 24), "VINHETA 2.0 (LIMPA & REMODELADA: ELASTICIDADE 60FPS + SOMBRA 2.5D + 4K)", font=ft, fill=COL_VERDE_LIMAO)

    labels = [
        (26, "1. Antecipacao + Sombra Curta (0.43s)"),
        (39, "2. Dedos Desenrolando + Motion Blur (0.65s)"),
        (50, "3. Pico Overshoot +11% + Sombra 2.5D (0.83s)"),
        (110, "4. Fase Celestial Limpa + Texto na Regua (1.83s)"),
        (184, "5. Contracao c/ Motion Blur (3.07s)"),
        (230, "6. Assinatura Final MLPF Nitida (3.83s)"),
    ]
    for idx, (fnum, cap) in enumerate(labels):
        c, r = idx % 3, idx // 3
        x = pad + c * (tw + pad)
        y = hh + pad + r * (th + pad + 32)
        im = Image.open(os.path.join(SB_V2, key_frames[fnum])).resize((tw, th), Image.Resampling.LANCZOS)
        sheet.paste(im, (x, y))
        draw.rectangle((x, y, x + tw, y + th), outline=COL_VERDE_MUSGO, width=2)
        draw.text((x + 4, y + th + 6), cap, font=fc, fill=COL_BRANCO)

    sheet.save(os.path.join(SB_V2, "STORYBOARD_VINHETA_2_0.png"), quality=95)


def run_render_2_0(inbetween_jpg):
    os.makedirs(ASSETS_V2, exist_ok=True)
    os.makedirs(FRAMES_V2, exist_ok=True)
    os.makedirs(SB_V2, exist_ok=True)
    os.makedirs(READY_V2, exist_ok=True)

    p_15 = os.path.join(ASSETS_V2, "pose_1_destravando.png")
    print("1/5 Extraindo pose intermediária limpa do Nano Banana 3...")
    extract_blue_chroma(inbetween_jpg, p_15)

    p_0 = os.path.join(BASE_V1, "assets", "punho_fechado_clean.png")
    p_55 = os.path.join(BASE_V1, "assets", "mao_abrindo_clean.png")

    print("2/5 Padronizando sprites em alta definição (640px) para sombra 2.5D...")
    sprites = [
        load_clean_sticker_hand(p_0, canvas_size=640, y_shift=12, strip_baked_shadow=False),
        load_clean_sticker_hand(p_15, canvas_size=640, y_shift=12, strip_baked_shadow=False),
        load_clean_sticker_hand(p_55, canvas_size=640, y_shift=12, strip_baked_shadow=False),
        load_clean_sticker_hand(LOGO_OFICIAL, canvas_size=640, y_shift=0, strip_baked_shadow=True),
    ]

    bg_base = create_cinematic_green_bg()
    bloom = create_soft_ambient_bloom(radius=500)

    key_frames = {
        26: "01_antecipacao_0.43s.png",
        39: "02_desenrolando_0.65s.png",
        50: "03_pico_overshoot_0.83s.png",
        110: "04_celestial_limpo_1.83s.png",
        184: "05_contracao_blur_3.07s.png",
        230: "06_fechamento_mlpf_3.83s.png",
    }

    print(f"3/5 Renderizando {TOTAL_FRAMES} frames (Elasticidade 60fps + Sombra 2.5D + Motion Blur)...")
    for i in range(TOTAL_FRAMES):
        t = i / FPS
        frame = bg_base.copy()

        cx, cy, _, _, _, _, _, z = get_hand_kinematics_2_0(t)
        if t < 0.45:
            b_alpha = lerp(0.03, 0.08, t / 0.45)
        elif t < 2.76:
            b_alpha = 0.10 + 0.09 * math.sin(((t - 0.45) / 2.31) * math.pi)
        else:
            b_alpha = 0.08
            if 2.85 <= t <= 3.50:
                b_alpha += 0.045 * math.sin(((t - 2.85) / 0.65) * math.pi)

        b_scale = 1.0 + 0.10 * max(0.0, z)
        bw = int(round(bloom.width * b_scale))
        bh = int(round(bloom.height * b_scale))
        b_scaled = bloom.resize((bw, bh), Image.Resampling.BILINEAR)
        r, g, b, a = b_scaled.split()
        a = a.point(lambda p: int(p * b_alpha))
        frame.alpha_composite(Image.merge("RGBA", (r, g, b, a)), (int(cx - bw / 2), int(cy - bh / 2)))

        mb_samples = 4 if (0.15 <= t <= 1.15) else 1
        render_hand_with_25d_shadow(frame, sprites, t, motion_blur_samples=mb_samples)

        draw_typography_2_0(frame, t)

        if t < 0.12:
            fade_in = Image.new("RGBA", (W, H), (20, 29, 20, int(round(255 * (1.0 - t / 0.12)))))
            frame.alpha_composite(fade_in)

        out_rgb = frame.convert("RGB")
        out_rgb.save(os.path.join(FRAMES_V2, f"frame_{i:04d}.png"), compress_level=1)
        if i in key_frames:
            out_rgb.save(os.path.join(SB_V2, key_frames[i]), compress_level=3)

        if (i + 1) % 45 == 0:
            print(f"   Frame {i + 1}/{TOTAL_FRAMES} ({t:.2f}s)")

    print("4/5 Montando Storyboard 2.0...")
    build_storyboard_2_0(key_frames)

    print("5/5 Exportando pacote final em Full HD (1080p) e 4K Ultra HD (2160p)...")
    mp4_no_sound = os.path.join(READY_V2, "01 - Vinheta 2.0 Só Animação (1080p 60fps Sem Som).mp4")
    mp4_1080 = os.path.join(READY_V2, "02 - VINHETA 2.0 COMPLETA PRONTA (1080p 60fps + Logo Sonora).mp4")
    mp4_4k = os.path.join(READY_V2, "03 - VINHETA 2.0 MASTER 4K ULTRA HD (2160p 60fps + Logo Sonora).mp4")

    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-framerate", str(FPS), "-i", os.path.join(FRAMES_V2, "frame_%04d.png"),
        "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", mp4_no_sound,
    ], check=True)

    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-i", mp4_no_sound, "-i", AUDIO_OFICIAL,
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest",
        "-movflags", "+faststart", mp4_1080,
    ], check=True)

    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-framerate", str(FPS), "-i", os.path.join(FRAMES_V2, "frame_%04d.png"),
        "-i", AUDIO_OFICIAL,
        "-vf", "scale=3840:2160:flags=lanczos,unsharp=3:3:0.35:3:3:0.0",
        "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "256k", "-shortest",
        "-movflags", "+faststart", mp4_4k,
    ], check=True)

    print("TUDO CONCLUIDO EM:", READY_V2)


if __name__ == "__main__":
    run_render_2_0(sys.argv[1])
