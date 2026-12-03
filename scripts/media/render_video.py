import os
import subprocess
import numpy as np
from scipy.io import wavfile
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter

W, H = 1280, 720
FPS = 30
DUR = 10.0
N_FRAMES = int(FPS * DUR)

OUT_DIR = "scratch/orbitalsar_video/frames"
os.makedirs(OUT_DIR, exist_ok=True)

# Load audio for real-time 53-TET spectrum bars
sr, audio = wavfile.read("scratch/orbitalsar_video/orbitalsar_53tet_audio.wav")
audio_mono = audio.mean(axis=1).astype(np.float32) / 32768.0

# Load fonts (Windows standard crisp fonts)
def get_font(size, bold=False):
    paths = [
        "C:/Windows/Fonts/consolab.ttf" if bold else "C:/Windows/Fonts/consola.ttf",
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ]
    for p in paths:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()

F_TITLE = get_font(22, bold=True)
F_BIG = get_font(34, bold=True)
F_MED = get_font(20, bold=True)
F_CTA = get_font(18, bold=True)
F_SM = get_font(16, bold=True)
F_XS = get_font(14, bold=False)
F_MONO = get_font(18, bold=True)

# Load and prepare aligned SAR layers for the central stage (900x520)
STAGE_X, STAGE_Y, STAGE_W, STAGE_H = 32, 76, 860, 520

def prep_sar_layer(path, tint=None):
    im = Image.open(path).convert("RGBA")
    # Composite onto deep space navy background in case of transparency
    bg = Image.new("RGBA", im.size, (8, 13, 24, 255))
    im = Image.alpha_composite(bg, im).convert("RGB")
    # Center crop to STAGE_W : STAGE_H aspect ratio
    target_ar = STAGE_W / STAGE_H
    iw, ih = im.size
    cur_ar = iw / ih
    if cur_ar < target_ar:
        new_h = int(iw / target_ar)
        top = (ih - new_h) // 2
        im = im.crop((0, top, iw, top + new_h))
    else:
        new_w = int(ih * target_ar)
        left = (iw - new_w) // 2
        im = im.crop((left, 0, left + new_w, ih))
    im = im.resize((STAGE_W, STAGE_H), Image.Resampling.LANCZOS)
    im = ImageEnhance.Contrast(im).enhance(1.18)
    im = ImageEnhance.Brightness(im).enhance(1.06)
    return im

im_left = prep_sar_layer("scratch/orbitalsar_video/layers/gcov_latlon.png")
im_right = prep_sar_layer("scratch/orbitalsar_video/layers/gunw_latlon.png")

def ease_in_out(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)

def get_wipe_frac(t):
    if t < 1.8:
        return 0.50
    elif t < 4.3:
        # Sweep 0.10 -> 0.90
        u = ease_in_out((t - 1.8) / 2.5)
        return 0.10 + 0.80 * u
    elif t < 6.3:
        # Sweep 0.90 -> 0.18
        u = ease_in_out((t - 4.3) / 2.0)
        return 0.90 - 0.72 * u
    elif t < 7.4:
        # Settle 0.18 -> 0.50
        u = ease_in_out((t - 6.3) / 1.1)
        return 0.18 + 0.32 * u
    return 0.50

# Color palette
BG = (6, 10, 19)
CARD = (13, 21, 38)
BORDER = (34, 56, 92)
CYAN = (0, 229, 255)
EMERALD = (16, 185, 129)
AMBER = (245, 158, 11)
RED = (239, 68, 68)
WHITE = (241, 245, 249)
MUTED = (148, 163, 184)

print(f"Rendering {N_FRAMES} frames at {W}x{H}...")

for f_idx in range(N_FRAMES):
    t = f_idx / FPS
    frame = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(frame)

    # Subtle background grid
    for gx in range(0, W, 64):
        draw.line([(gx, 0), (gx, H)], fill=(12, 20, 36), width=1)
    for gy in range(0, H, 64):
        draw.line([(0, gy), (W, gy)], fill=(12, 20, 36), width=1)

    # --- TOP BAR ---
    draw.rectangle([0, 0, W, 60], fill=(10, 16, 30))
    draw.line([(0, 60), (W, 60)], fill=BORDER, width=2)
    draw.rounded_rectangle([28, 14, 270, 46], radius=6, fill=(0, 48, 68), outline=CYAN, width=1)
    draw.text((42, 19), "ORBITALSAR REFLEX", font=F_TITLE, fill=CYAN)
    draw.text((290, 21), "NASA SPACE APPS 2026  |  DANCING WITH THE SARs", font=F_SM, fill=WHITE)
    # Alert pill
    pulse = 0.5 + 0.5 * np.sin(2 * np.pi * 2.5 * t)
    pill_col = (int(120 + 80 * pulse), 25, 35)
    draw.rounded_rectangle([995, 14, 1252, 46], radius=6, fill=pill_col, outline=RED, width=1)
    draw.text((1012, 21), "FLOOD_INUNDATION  -6.02 dB", font=F_SM, fill=WHITE)

    # --- LEFT MAIN STAGE: SAR WIPE COMPARATOR ---
    wipe_f = get_wipe_frac(t)
    split_px = int(STAGE_W * wipe_f)

    # Composite left/right SAR layers
    stage_img = im_right.copy()
    if split_px > 0:
        left_crop = im_left.crop((0, 0, split_px, STAGE_H))
        stage_img.paste(left_crop, (0, 0))

    # During Hook (0.0s - 1.8s), darken stage and show dramatic bottleneck -> 24B transition
    if t < 1.8:
        stage_img = ImageEnhance.Brightness(stage_img).enhance(0.32)

    frame.paste(stage_img, (STAGE_X, STAGE_Y))
    draw.rectangle([STAGE_X, STAGE_Y, STAGE_X + STAGE_W, STAGE_Y + STAGE_H], outline=CYAN if t >= 1.8 else BORDER, width=2)

    if t < 1.8:
        # Hook overlay
        u = ease_in_out(t / 1.8)
        draw.rounded_rectangle([STAGE_X + 44, STAGE_Y + 95, STAGE_X + STAGE_W - 44, STAGE_Y + 425], radius=14, fill=(10, 16, 30), outline=CYAN, width=2)
        draw.text((STAGE_X + 74, STAGE_Y + 130), "RAW SAR SCENE:  1.84 GB PER PASS", font=F_BIG, fill=RED)
        draw.text((STAGE_X + 74, STAGE_Y + 185), "Downlink bottleneck delays flood & hazard response.", font=F_MED, fill=MUTED)
        if t > 0.75:
            draw.line([(STAGE_X + 74, STAGE_Y + 240), (STAGE_X + STAGE_W - 74, STAGE_Y + 240)], fill=BORDER, width=2)
            draw.text((STAGE_X + 74, STAGE_Y + 265), "ON-ORBIT REFLEX:  24 BYTES", font=F_BIG, fill=CYAN)
            draw.text((STAGE_X + 74, STAGE_Y + 325), "NISAR + Sentinel-1 + Meteomatics -> CRC-16", font=F_MED, fill=EMERALD)
    else:
        # Active Wipe Divider
        div_x = STAGE_X + split_px
        # Glow line
        draw.line([(div_x, STAGE_Y), (div_x, STAGE_Y + STAGE_H)], fill=CYAN, width=3)
        # Handle knob
        cy = STAGE_Y + STAGE_H // 2
        draw.ellipse([div_x - 20, cy - 20, div_x + 20, cy + 20], fill=(10, 20, 38), outline=CYAN, width=3)
        draw.text((div_x - 10, cy - 11), "<>", font=F_SM, fill=CYAN)

        # Layer badges
        draw.rounded_rectangle([STAGE_X + 14, STAGE_Y + 14, STAGE_X + 295, STAGE_Y + 46], radius=6, fill=(10, 16, 30), outline=CYAN, width=1)
        draw.text((STAGE_X + 24, STAGE_Y + 21), "LEFT: NASA NISAR L2 GCOV", font=F_SM, fill=CYAN)

        draw.rounded_rectangle([STAGE_X + STAGE_W - 315, STAGE_Y + 14, STAGE_X + STAGE_W - 14, STAGE_Y + 46], radius=6, fill=(10, 16, 30), outline=AMBER, width=1)
        draw.text((STAGE_X + STAGE_W - 303, STAGE_Y + 21), "RIGHT: NASA NISAR L2 GUNW", font=F_SM, fill=AMBER)

        # Wipe percentage pill at bottom of stage
        draw.rounded_rectangle([div_x - 58, STAGE_Y + STAGE_H - 42, div_x + 58, STAGE_Y + STAGE_H - 12], radius=6, fill=(10, 16, 30), outline=CYAN, width=1)
        draw.text((div_x - 45, STAGE_Y + STAGE_H - 35), f"WIPE: {int(wipe_f*100):02d}%", font=F_SM, fill=WHITE)

    # --- RIGHT TELEMETRY SIDEBAR ---
    RX, RY, RW, RH = 912, 76, 340, 520
    draw.rounded_rectangle([RX, RY, RX + RW, RY + RH], radius=10, fill=CARD, outline=BORDER, width=2)

    draw.text((RX + 18, RY + 16), "ACTIVE STUDY CORRIDOR", font=F_XS, fill=MUTED)
    draw.text((RX + 18, RY + 36), "Goksu Delta, Turkey", font=F_MED, fill=WHITE)
    draw.text((RX + 18, RY + 68), "36.32 N, 33.98 E  |  Basin Flood", font=F_XS, fill=CYAN)
    draw.line([(RX + 16, RY + 96), (RX + RW - 16, RY + 96)], fill=BORDER, width=1)

    metrics = [
        ("BACKSCATTER DELTA", "-6.02 dB", RED),
        ("COHERENCE DROP", "0.640", AMBER),
        ("METEOMATICS RAIN", "42.59 mm/24h", CYAN),
        ("FLOOD CONFIDENCE", "74.53%", EMERALD),
    ]
    my = RY + 112
    for lbl, val, col in metrics:
        draw.text((RX + 18, my), lbl, font=F_XS, fill=MUTED)
        draw.text((RX + 18, my + 18), val, font=F_MED, fill=col)
        my += 58

    draw.line([(RX + 16, RY + 346), (RX + RW - 16, RY + 346)], fill=BORDER, width=1)

    # 24-Byte Packet Box
    locked = t >= 7.2
    pkt_outline = EMERALD if locked else CYAN
    draw.rounded_rectangle([RX + 14, RY + 360, RX + RW - 14, RY + 504], radius=8, fill=(8, 14, 26), outline=pkt_outline, width=2)
    status_txt = "24-BYTE PACKET [CRC-16 OK]" if locked else "ENCODING 24-BYTE EDGE..."
    draw.text((RX + 24, RY + 370), status_txt, font=F_SM, fill=pkt_outline)
    draw.text((RX + 24, RY + 398), "ab89d56a ae471142", font=F_MONO, fill=WHITE)
    draw.text((RX + 24, RY + 422), "85eb0742 c1a8c0c0", font=F_MONO, fill=WHITE)
    draw.text((RX + 24, RY + 446), "0ad7233f 01911971", font=F_MONO, fill=CYAN)
    draw.text((RX + 24, RY + 476), "orbitalsar.space", font=F_SM, fill=EMERALD)

    # --- PAYOFF BANNER (7.4s - 10.0s) ---
    if t >= 7.4:
        draw.rounded_rectangle([STAGE_X + 28, STAGE_Y + 375, STAGE_X + STAGE_W - 28, STAGE_Y + STAGE_H - 54], radius=10, fill=(8, 15, 30), outline=EMERALD, width=2)
        draw.text((STAGE_X + 46, STAGE_Y + 388), "4 CORRIDORS: GOKSU DELTA | HAYWARD FAULT | AMAZON | ALASKA", font=F_SM, fill=EMERALD)
        draw.text((STAGE_X + 46, STAGE_Y + 420), "LIVE: orbitalsar.space  |  github.com/pCwOrM/orbitalsar-reflex", font=F_CTA, fill=WHITE)

    # --- BOTTOM SPECTRUM BAR (53-TET PHOTONIC AUDIO) ---
    BY = 612
    draw.rounded_rectangle([32, BY, W - 28, H - 14], radius=8, fill=CARD, outline=BORDER, width=1)
    draw.text((48, BY + 10), "53-TET PHOTONIC SAR SONIFICATION  (f0 = 110 Hz  |  RIEMANN-ZERO HILBERT ENVELOPE)", font=F_XS, fill=CYAN)

    # Compute FFT for current frame audio slice
    center_s = int((t + 0.016) * sr)
    win = 2048
    s0 = max(0, center_s - win // 2)
    s1 = min(len(audio_mono), s0 + win)
    chunk = audio_mono[s0:s1]
    if len(chunk) < win:
        chunk = np.pad(chunk, (0, win - len(chunk)))
    spec = np.abs(np.fft.rfft(chunk * np.hanning(win)))[:64]
    spec = np.log1p(spec)
    max_s = max(float(np.max(spec)), 1e-5)
    bars = spec / max_s

    bar_x0 = 48
    bar_w = 14
    gap = 4
    base_y = H - 24
    max_bh = 48
    for bi, bv in enumerate(bars):
        bh = int(4 + bv * max_bh)
        bx = bar_x0 + bi * (bar_w + gap)
        if bx + bar_w > W - 44:
            break
        col = CYAN if bi < 28 else (EMERALD if bi < 46 else AMBER)
        draw.rectangle([bx, base_y - bh, bx + bar_w, base_y], fill=col)

    frame.save(f"{OUT_DIR}/frame_{f_idx:04d}.png")

print("All frames rendered. Muxing with ffmpeg...")
out_mp4 = "spaceapps_2026/orbitalsar-reflex/assets/orbitalsar_reflex_demo.mp4"
cmd = [
    "ffmpeg", "-y",
    "-framerate", str(FPS),
    "-i", f"{OUT_DIR}/frame_%04d.png",
    "-i", "scratch/orbitalsar_video/orbitalsar_53tet_audio.wav",
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium",
    "-c:a", "aac", "-b:a", "192k", "-shortest",
    out_mp4
]
subprocess.run(cmd, check=True)
print(f"SUCCESS: {out_mp4} created!")
