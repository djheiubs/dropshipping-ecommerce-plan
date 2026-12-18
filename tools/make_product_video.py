#!/usr/bin/env python3
"""Maak een verticale productvideo (1080x1920, ~15 s) voor TECHPULSE SHOP.

Gebruik:
  python3 make_product_video.py --out video.mp4 \
      --title "Outdoor LED Speaker" --price "€89.06" \
      --hook "Party in your backyard?" \
      --line "Dual 3-inch drivers" --line "Color-changing LED lights" --line "Rechargeable via USB" \
      --image URL_OF_PATH [--image ...]

Beelden: 1 tot 4 productfoto's (URL of pad). Elke foto krijgt een langzame zoom
op een vervaagde achtergrond. De muziek is een eigen, simpele beat die het script
zelf genereert (geen auteursrechtelijk beschermde muziek).
"""
import argparse, math, os, struct, subprocess, sys, tempfile, urllib.request, wave
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30
FONT_DIR = "/usr/share/fonts/opentype/inter"
NEON = (176, 92, 255)      # paars
NEON2 = (0, 214, 255)      # cyaan
PINK = (255, 64, 160)


def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


def load_image(src, tmp):
    if src.startswith("http"):
        path = os.path.join(tmp, f"src{abs(hash(src))}.img")
        req = urllib.request.Request(src, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as r, open(path, "wb") as f:
            f.write(r.read())
        src = path
    return Image.open(src).convert("RGB")


def wrap(draw, text, fnt, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=fnt) <= max_w:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def centered(draw, y, text, fnt, fill, max_w=W - 140, stroke=0, stroke_fill=(0, 0, 0), spacing=12):
    for line in wrap(draw, text, fnt, max_w):
        w = draw.textlength(line, font=fnt)
        draw.text(((W - w) / 2, y), line, font=fnt, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
        y += fnt.size + spacing
    return y


def pill(draw, cx, y, text, fnt, bg, fg=(255, 255, 255), pad=(36, 18)):
    tw = draw.textlength(text, font=fnt)
    x0, x1 = cx - tw / 2 - pad[0], cx + tw / 2 + pad[0]
    draw.rounded_rectangle([x0, y, x1, y + fnt.size + 2 * pad[1]], radius=40, fill=bg)
    draw.text((cx - tw / 2, y + pad[1] - 4), text, font=fnt, fill=fg)
    return y + fnt.size + 2 * pad[1]


def product_layer(img, box_w=960, box_h=960):
    im = img.copy()
    im.thumbnail((box_w, box_h), Image.LANCZOS)
    card = Image.new("RGBA", (im.width + 24, im.height + 24), (255, 255, 255, 0))
    mask = Image.new("L", card.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, card.width - 1, card.height - 1], radius=36, fill=255)
    bgc = Image.new("RGBA", card.size, (255, 255, 255, 255))
    bgc.paste(im, (12, 12))
    card.paste(bgc, (0, 0), mask)
    return card


def background(img):
    bg = img.copy().resize((W, H), Image.LANCZOS) if img.width / img.height > W / H else img.copy()
    # cover-fit
    scale = max(W / bg.width, H / bg.height)
    bg = bg.resize((int(bg.width * scale) + 1, int(bg.height * scale) + 1), Image.LANCZOS)
    left, top = (bg.width - W) // 2, (bg.height - H) // 2
    bg = bg.crop((left, top, left + W, top + H)).filter(ImageFilter.GaussianBlur(40))
    dark = Image.new("RGB", (W, H), (8, 6, 20))
    bg = Image.blend(bg, dark, 0.72)
    # neon gloed
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    g = ImageDraw.Draw(glow)
    g.ellipse([-300, -200, 700, 700], fill=NEON + (90,))
    g.ellipse([500, 1300, 1500, 2200], fill=NEON2 + (80,))
    glow = glow.filter(ImageFilter.GaussianBlur(160))
    out = bg.convert("RGBA")
    out.alpha_composite(glow)
    return out


def slide(img, top_text, bottom_text, idx, total, price=None):
    base = background(img)
    d = ImageDraw.Draw(base)
    # banner bovenaan
    pill(d, W / 2, 110, "OPENING JANUARY 2, 2027", font("Inter-ExtraBold.otf", 40), PINK)
    centered(d, 250, top_text, font("Inter-Black.otf", 88), (255, 255, 255), stroke=3, stroke_fill=(20, 0, 40))
    card = product_layer(img, 900, 880)
    base.alpha_composite(card, ((W - card.width) // 2, 560 + (880 - card.height) // 2))
    y = 1500
    if bottom_text:
        y = centered(d, y, bottom_text, font("Inter-ExtraBold.otf", 64), (255, 255, 255), stroke=2, stroke_fill=(20, 0, 40))
    if price:
        pill(d, W / 2, max(y + 20, 1640), price, font("Inter-Black.otf", 72), NEON2, fg=(10, 10, 30))
    d.text((W / 2 - d.textlength("techpulseshop.nl", font=font("Inter-SemiBold.otf", 40)) / 2, 1820),
           "techpulseshop.nl", font=font("Inter-SemiBold.otf", 40), fill=(230, 230, 255))
    return base.convert("RGB")


def end_card(img, title, price):
    base = background(img)
    d = ImageDraw.Draw(base)
    centered(d, 240, "TECHPULSE SHOP", font("Inter-Black.otf", 110), (255, 255, 255), stroke=3, stroke_fill=(20, 0, 40))
    card = product_layer(img, 700, 680)
    base.alpha_composite(card, ((W - card.width) // 2, 520 + (680 - card.height) // 2))
    y = centered(d, 1260, title, font("Inter-ExtraBold.otf", 60), (255, 255, 255))
    y = pill(d, W / 2, y + 20, price, font("Inter-Black.otf", 72), NEON2, fg=(10, 10, 30))
    y = pill(d, W / 2, y + 40, "OPENS JANUARY 2, 2027", font("Inter-ExtraBold.otf", 52), PINK)
    centered(d, y + 50, "Follow @techpulseshop66 · techpulseshop.nl", font("Inter-SemiBold.otf", 42), (230, 230, 255))
    return base.convert("RGB")


def make_beat(path, seconds, bpm=118, sr=44100):
    """Eigen, simpele elektronische beat (kick, hi-hat, baslijn, akkoordpad)."""
    n = int(seconds * sr)
    beat = 60.0 / bpm
    buf = [0.0] * n
    bass_notes = [55.0, 55.0, 65.41, 49.0]          # A1, A1, C2, G1
    chords = [[220.0, 261.63, 329.63], [220.0, 261.63, 329.63], [261.63, 329.63, 392.0], [196.0, 246.94, 293.66]]
    for i in range(n):
        t = i / sr
        b = t / beat
        pos = b % 1.0
        bar = int(b // 4) % 4
        s = 0.0
        # kick op elke tel
        kt = pos * beat
        if kt < 0.18:
            f = 50 + 90 * math.exp(-kt * 35)
            s += 0.9 * math.sin(2 * math.pi * f * kt) * math.exp(-kt * 14)
        # hi-hat op de achtste
        ht = (b * 2 % 1.0) * beat / 2
        if ht < 0.04 and int(b * 2) % 2 == 1:
            s += 0.12 * (((i * 1103515245 + 12345) >> 8) % 2000 / 1000.0 - 1.0) * math.exp(-ht * 90)
        # bas op achtsten
        bt = (b * 2 % 1.0) * beat / 2
        s += 0.22 * math.sin(2 * math.pi * bass_notes[bar] * t) * math.exp(-bt * 6)
        # zacht akkoordpad
        for fr in chords[bar]:
            s += 0.045 * math.sin(2 * math.pi * fr * t)
        # fade in/out
        env = min(1.0, t / 0.4, (seconds - t) / 1.2)
        buf[i] = max(-1.0, min(1.0, s * 0.6 * max(env, 0)))
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(b"".join(struct.pack("<h", int(v * 32000)) for v in buf))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--price", required=True)
    ap.add_argument("--hook", required=True)
    ap.add_argument("--line", action="append", default=[])
    ap.add_argument("--image", action="append", required=True)
    a = ap.parse_args()
    # het lettertype heeft geen emoji: haal ze weg uit de teksten op beeld
    strip = lambda s: "".join(ch for ch in s if ord(ch) < 0x2190 or 0x2190 <= ord(ch) < 0x2200).strip()
    a.title, a.price, a.hook = strip(a.title), strip(a.price), strip(a.hook)
    a.line = [strip(x) for x in a.line]

    tmp = tempfile.mkdtemp()
    imgs = [load_image(s, tmp) for s in a.image[:4]]
    lines = a.line[:3]
    slides = [slide(imgs[0], a.hook, None, 0, 0)]
    for k, ln in enumerate(lines):
        slides.append(slide(imgs[(k + 1) % len(imgs)], a.title if k == 0 else "", ln, k, len(lines)))
    slides.append(end_card(imgs[0], a.title, a.price))
    durs = [2.6] + [3.0] * len(lines) + [4.0]

    clips = []
    for k, (im, d) in enumerate(zip(slides, durs)):
        p = os.path.join(tmp, f"s{k}.png"); im.save(p)
        c = os.path.join(tmp, f"c{k}.mp4")
        frames = int(d * FPS)
        zoom = f"zoompan=z='1+0.06*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={FPS}"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", p, "-vf",
                        f"scale={W*2}:{H*2},{zoom},format=yuv420p", "-frames:v", str(frames),
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", c], check=True)
        clips.append(c)

    # aan elkaar met korte crossfades
    fade = 0.35
    inputs, filt, last, offset = [], [], "[0:v]", 0.0
    for c in clips:
        inputs += ["-i", c]
    for k in range(1, len(clips)):
        offset += durs[k - 1] - fade
        out = f"[v{k}]"
        filt.append(f"{last}[{k}:v]xfade=transition=fade:duration={fade}:offset={offset:.2f}{out}")
        last = out
    total = sum(durs) - fade * (len(clips) - 1)
    music = os.path.join(tmp, "beat.wav")
    make_beat(music, total)
    cmd = ["ffmpeg", "-v", "error", "-y"] + inputs + ["-i", music, "-filter_complex", ";".join(filt),
           "-map", last, "-map", f"{len(clips)}:a", "-c:v", "libx264", "-preset", "medium", "-crf", "21",
           "-pix_fmt", "yuv420p", "-r", str(FPS), "-c:a", "aac", "-b:a", "160k", "-shortest",
           "-movflags", "+faststart", a.out]
    subprocess.run(cmd, check=True)
    print(f"OK {a.out} {total:.1f}s")


if __name__ == "__main__":
    main()
