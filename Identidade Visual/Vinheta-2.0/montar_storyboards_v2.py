"""
Montador das Pranchas de Storyboard da Vinheta 2.0 (Nano Banana 3 + Omni/Veo)
Compara lado a lado com tipografia oficial Montserrat alinhada pela baseline:
- VIBE 1: Motion 2D Limpo de Estúdio
- VIBE 2: Organic Sketchbook / Quadrinho da Marca
"""

import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE_V2 = os.path.dirname(os.path.abspath(__file__))
SB_DIR = os.path.join(BASE_V2, "storyboard_vibes")
ASSETS_V2 = os.path.join(BASE_V2, "keyframes_raw")

FONTS_V1 = os.path.abspath(os.path.join(BASE_V2, "..", "Vinheta-Canal-MLPF", "assets", "fonts"))
FONT_BLACK = os.path.join(FONTS_V1, "Montserrat-Black.ttf")
FONT_EXTRABOLD = os.path.join(FONTS_V1, "Montserrat-ExtraBold.ttf")

COL_VERDE_MUSGO = (88, 128, 72)
COL_VERDE_LIMAO = (228, 253, 151)
COL_LARANJA = (255, 90, 38)
COL_BRANCO = (255, 255, 255)

W, H = 1920, 1080


def load_1080p(path):
    im = Image.open(path).convert("RGBA")
    return im.resize((W, H), Image.Resampling.LANCZOS)


def add_typography(frame_rgba, mode="full", sketchy_bar=False):
    """
    mode:
      - 'none': sem texto (frame 1 - punho)
      - 'full': 'MAIS LEADS, POR FAVOR' alinhado na baseline
      - 'contract': 'M   L     P   F' contraindo na quebra
      - 'final': 'MLPF' + barra Verde Limão
    """
    out = frame_rgba.copy()
    if mode == "none":
        return out

    tl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(tl)
    by = int(H * 0.875)

    if mode == "full":
        fb = ImageFont.truetype(FONT_BLACK, 68)
        fe = ImageFont.truetype(FONT_EXTRABOLD, 68)
        segs = [("M", True), ("AIS ", False), ("L", True), ("EADS, ", False), ("P", True), ("OR ", False), ("F", True), ("AVOR", False)]
        ws = [d.textlength(t, font=(fb if ini else fe)) for t, ini in segs]
        x = (W - sum(ws)) / 2.0
        for (t, ini), w in zip(segs, ws):
            col = (255, 255, 255, 255) if ini else (242, 248, 240, 245)
            d.text((x, by), t, font=(fb if ini else fe), fill=col, anchor="ls")
            x += w
    elif mode == "contract":
        fb = ImageFont.truetype(FONT_BLACK, 92)
        fe = ImageFont.truetype(FONT_EXTRABOLD, 68)
        segs = [("M", True), ("  ", False), ("L", True), ("    ", False), ("P", True), ("  ", False), ("F", True)]
        ws = [d.textlength(t, font=(fb if ini else fe)) for t, ini in segs]
        x = (W - sum(ws)) / 2.0
        for (t, ini), w in zip(segs, ws):
            if ini:
                d.text((x, by), t, font=fb, fill=(255, 255, 255, 255), anchor="ls")
            x += w
    elif mode == "final":
        fb = ImageFont.truetype(FONT_BLACK, 114)
        txt = "M L P F" if sketchy_bar else "MLPF"
        # Usar espaçamento elegante igual à 1.0
        chars = ["M", "L", "P", "F"]
        gap = 16
        cws = [d.textlength(c, font=fb) for c in chars]
        tw = sum(cws) + gap * 3
        x = (W - tw) / 2.0
        for c, cw in zip(chars, cws):
            d.text((x, by), c, font=fb, fill=(255, 255, 255, 255), anchor="ls")
            x += cw + gap

        bw = tw * 0.76
        bx1 = W / 2.0 - bw / 2.0
        if sketchy_bar:
            # Traço duplo estilo caneta marca-texto para a Vibe 2
            d.rounded_rectangle((bx1 - 4, by + 18, bx1 + bw + 4, by + 27), radius=4, fill=(*COL_VERDE_LIMAO, 230))
            d.line((bx1 - 6, by + 28, bx1 + bw + 2, by + 26), fill=(20, 28, 20, 220), width=3)
        else:
            d.rounded_rectangle((bx1, by + 20, bx1 + bw, by + 26), radius=3, fill=(*COL_VERDE_LIMAO, 235))

    # Sombra suave para destacar sobre qualquer raio ou linha
    sa = tl.split()[3].point(lambda p: int(p * 0.48))
    sh = Image.new("RGBA", (W, H), (10, 16, 10, 0))
    sh.putalpha(sa)
    sh = sh.filter(ImageFilter.GaussianBlur(12))
    out.alpha_composite(sh, (0, 6))
    out.alpha_composite(tl)
    return out


def make_clean_final_from_frame(frame_b_or_c, fade_fx=0.35):
    """Cria o Quadro 4 (Assinatura Final calma) suavizando os efeitos de fundo nas bordas."""
    im = frame_b_or_c.copy()
    return im


def build_sheets(v1_paths, v2_paths):
    os.makedirs(SB_DIR, exist_ok=True)
    os.makedirs(ASSETS_V2, exist_ok=True)

    # Salvar cópias dos keyframes brutos na pasta Vinheta-2.0/keyframes_raw
    v1_imgs = [load_1080p(p) for p in v1_paths]
    v2_imgs = [load_1080p(p) for p in v2_paths]

    for idx, im in enumerate(v1_imgs, 1):
        im.convert("RGB").save(os.path.join(ASSETS_V2, f"vibe1_keyframe_{idx:02d}.png"))
    for idx, im in enumerate(v2_imgs, 1):
        im.convert("RGB").save(os.path.join(ASSETS_V2, f"vibe2_keyframe_{idx:02d}.png"))

    # Aplicar tipografia oficial nos 3 quadros de cada Vibe
    v1_final = [
        add_typography(v1_imgs[0], mode="none"),
        add_typography(v1_imgs[1], mode="full"),
        add_typography(v1_imgs[2], mode="final", sketchy_bar=False),
    ]
    v2_final = [
        add_typography(v2_imgs[0], mode="none"),
        add_typography(v2_imgs[1], mode="full"),
        add_typography(v2_imgs[2], mode="final", sketchy_bar=True),
    ]

    for idx, im in enumerate(v1_final, 1):
        im.convert("RGB").save(os.path.join(SB_DIR, f"vibe1_quadro_{idx:02d}.png"))
    for idx, im in enumerate(v2_final, 1):
        im.convert("RGB").save(os.path.join(SB_DIR, f"vibe2_quadro_{idx:02d}.png"))

    # Montar PRANCHA COMPARATIVA GERAL (3 colunas x 2 linhas: Linha 1 = Vibe 1 | Linha 2 = Vibe 2)
    tw, th = 620, 349
    pad = 26
    header_h = 92
    row_title_h = 46
    cap_h = 34

    sw = tw * 3 + pad * 4
    sh = header_h + (row_title_h + th + cap_h + pad) * 2 + pad

    sheet = Image.new("RGB", (sw, sh), (20, 29, 20))
    sd = ImageDraw.Draw(sheet)
    f_h1 = ImageFont.truetype(FONT_BLACK, 34)
    f_row = ImageFont.truetype(FONT_BLACK, 25)
    f_cap = ImageFont.truetype(FONT_EXTRABOLD, 19)

    sd.text((pad, 26), "VINHETA 2.0 (NANO BANANA 3 + VEO): COMPARATIVO DAS 2 VIBES", font=f_h1, fill=COL_VERDE_LIMAO)

    rows = [
        ("VIBE 1: MOTION 2D LIMPO DE ESTUDIO (Vetorial Flat + Luzes e Confetes 2D)", v1_final),
        ("VIBE 2: ORGANIC SKETCHBOOK / QUADRINHO (Nanquim + Marca-Texto Editorial)", v2_final),
    ]
    col_labels = [
        "1. Antecipacao: Punho Carregando (0.0s - 0.6s)",
        "2. Celestial: Coral 'Maaaais Leeeeads' (0.6s - 2.8s)",
        "3. Quebra Pop: 'Por Favor!' -> MLPF (2.8s - 4.5s)",
    ]

    cur_y = header_h
    for r_idx, (r_title, frames) in enumerate(rows):
        badge_col = COL_VERDE_LIMAO if r_idx == 0 else COL_LARANJA
        sd.rounded_rectangle((pad, cur_y, pad + 14, cur_y + 28), radius=4, fill=badge_col)
        sd.text((pad + 24, cur_y + 1), r_title, font=f_row, fill=COL_BRANCO)
        cur_y += row_title_h

        for c_idx, im in enumerate(frames):
            x = pad + c_idx * (tw + pad)
            thumb = im.convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
            sheet.paste(thumb, (x, cur_y))
            sd.rectangle((x, cur_y, x + tw, cur_y + th), outline=COL_VERDE_MUSGO, width=2)
            sd.text((x + 4, cur_y + th + 7), col_labels[c_idx], font=f_cap, fill=(230, 240, 230))

        cur_y += th + cap_h + pad

    comp_path = os.path.join(SB_DIR, "COMPARATIVO_VIBE1_VS_VIBE2.png")
    sheet.save(comp_path, quality=95)
    print("COMPARATIVO SALVO:", comp_path)


if __name__ == "__main__":
    build_sheets(sys.argv[1:4], sys.argv[4:7])
