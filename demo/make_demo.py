#!/usr/bin/env python3
"""PayGuard demo video generator — 1280x720, captions, pink/lavender."""
import subprocess, os
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, DUR = 1280, 720, 24, 56
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
def f(sz, bold=True): return ImageFont.truetype(FB if bold else FR, sz)
BG = (24, 10, 38); PINK = (255, 105, 180); LAV = (180, 140, 255); WHITE = (255, 255, 255)
MUT = (215, 200, 235); CARD = (255, 255, 255); DARK = (35, 20, 55)
RED = (220, 38, 60); GREEN = (22, 163, 74); AMBER = (245, 158, 11); GREY = (120, 100, 140)
OUT = os.path.dirname(os.path.abspath(__file__))

def ease(x): x = max(0, min(1, x)); return 1 - (1 - x) ** 3
def wrap(d, text, font, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) <= maxw: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines
def center(d, y, s, font, fill=WHITE): d.text((W // 2, y), s, font=font, fill=fill, anchor="ma")
def rr(d, box, r, fill, outline=None, width=1): d.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)

def base(t):
    img = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(img, "RGBA")
    for i in range(H):
        c = (int(24 + 18 * i / H), int(10 + 8 * i / H), int(38 + 30 * i / H)); d.line([(0, i), (W, i)], fill=c)
    for i in range(28):
        x = (i * 173 + int(t * 18 * (1 + i % 3))) % W; y = (i * 97 + 40) % H; r = 2 + (i % 3)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 170, 220, 70))
    d.text((48, 32), "PayGuard", font=f(26), fill=PINK)
    d.text((W - 48, 36), "by Anushka Talari", font=f(20, False), fill=MUT, anchor="ra")
    rr(d, [48, H - 34, W - 48, H - 26], 4, (255, 255, 255, 45))
    rr(d, [48, H - 34, 48 + max(10, (W - 96) * t / DUR), H - 26], 4, PINK)
    return img, d

def caption(d, s):
    rr(d, [170, H - 108, W - 170, H - 48], 18, (0, 0, 0, 165))
    center(d, H - 94, s, f(27), WHITE)

def phone(d, x, y, lines, accent):
    rr(d, [x + 8, y + 10, x + 368, y + 410], 34, (0, 0, 0, 90))
    rr(d, [x, y, x + 360, y + 400], 34, CARD)
    rr(d, [x, y, x + 360, y + 64], 34, accent); d.rectangle([x, y + 36, x + 360, y + 64], fill=accent)
    d.text((x + 180, y + 16), "Shop App", font=f(25), fill=WHITE, anchor="ma")
    yy = y + 92
    for s, sz, col, bold in lines:
        for ln in wrap(d, s, f(sz, bold), 300):
            d.text((x + 180, yy), ln, font=f(sz, bold), fill=col, anchor="ma"); yy += sz + 10
        yy += 8
    return yy

def pill(d, x, y, w, text, fill, col=WHITE, sz=24):
    rr(d, [x, y, x + w, y + 58], 29, fill)
    d.text((x + w // 2, y + 15), text, font=f(sz), fill=col, anchor="ma")

def frame(t):
    img, d = base(t)
    if t < 6:  # title
        p = ease(t / 1.0); y = 195 - int(30 * (1 - p))
        center(d, y, "Pay once.", f(68)); center(d, y + 82, "Never twice.", f(68), PINK)
        center(d, y + 185, "Even if the app freezes or the server crashes.", f(30, False), MUT)
        pill(d, 440, 515, 400, "PayGuard  demo", PINK, WHITE, 30)
        caption(d, "A payment system that never charges twice")
    elif t < 14:  # pay freeze tap again
        center(d, 82, "1. You pay Rs 500... the app freezes", f(42))
        stage = t - 6
        lines = [("Amount", 22, GREY, False), ("Rs 500", 52, DARK, True)]
        if stage < 2.5:
            lines += [("Tap Pay", 26, PINK, True)]
            accent = PINK
        elif stage < 5:
            dots = "." * (1 + int(stage * 2) % 3)
            lines += [("Processing" + dots, 28, AMBER, True), ("App frozen. No answer.", 23, GREY, False)]
            accent = AMBER
        else:
            lines += [("You tap Pay AGAIN", 28, RED, True), ("Without protection:", 23, GREY, False),
                      ("charged TWICE", 30, RED, True)]
            accent = RED
        phone(d, 460, 155, lines, accent)
        caption(d, "Freeze + tap again = double charge risk")
    elif t < 22:  # idempotency
        center(d, 82, "2. Every payment gets one unique key", f(42))
        rr(d, [170, 160, 1110, 250], 20, (255, 255, 255, 240))
        d.text((210, 182), "Idempotency-Key:", font=f(26), fill=DARK)
        d.text((1070, 182), "pay_8f3a...c21", font=f(26), fill=PINK, anchor="ra")
        d.text((210, 214), "Saved in Postgres: UNIQUE(merchant, key)", font=f(21, False), fill=GREY)
        rows = [("First tap", "PENDING  ->  bank  ->  SUCCESS", GREEN),
                ("Tap again (same key)", "Returns saved result. No new charge.", GREEN),
                ("Same key, different amount", "409 error. Blocked.", RED)]
        for i, (a, b, c) in enumerate(rows):
            if t - 14 < 1.2 + i * 1.6: continue
            y = 285 + i * 82
            rr(d, [170, y, 1110, y + 66], 16, (255, 255, 255, 240))
            d.text((205, y + 18), a, font=f(25), fill=DARK)
            d.text((1075, y + 18), b, font=f(23), fill=c, anchor="ra")
        caption(d, "100 same requests at once = exactly 1 charge")
    elif t < 32:  # kill server
        center(d, 82, "3. Worse: server crashes mid-payment", f(42))
        # flow boxes
        boxes = [("Shop App", PINK), ("PayGuard", LAV), ("Bank", (90, 90, 200))]
        for i, (name, col) in enumerate(boxes):
            x = 150 + i * 360
            dead = i == 1 and t >= 27
            rr(d, [x, 210, x + 300, 350], 24, (70, 60, 85) if dead else (255, 255, 255, 240))
            d.text((x + 150, 240), name, font=f(30), fill=MUT if dead else DARK, anchor="ma")
            sub = "CRASHED" if dead else ["sends Rs 500", "saves PENDING first", "takes the money"][i]
            d.text((x + 150, 292), sub, font=f(22, False), fill=RED if dead else GREY, anchor="ma")
            if i < 2:
                d.text((x + 330, 262), "->", font=f(34), fill=PINK, anchor="ma")
        if t < 25:
            caption(d, "Bank took the money...")
        elif t < 27:
            pill(d, 490, 420, 300, "KILL SERVER", RED, WHITE, 28)
            caption(d, "...but PayGuard crashed before saving SUCCESS")
        else:
            center(d, 430, "Did the bank charge? We don't know yet.", f(30), AMBER)
            caption(d, "Guessing FAILED would charge again. Dangerous.")
    elif t < 40:  # UNKNOWN recovery
        center(d, 82, "4. Mark UNKNOWN. Then ask the bank.", f(42))
        steps = [("Status saved", "UNKNOWN  (never FAILED on timeout)", AMBER),
                 ("Recovery job wakes up", "Finds stuck PENDING / UNKNOWN", LAV),
                 ("Asks bank, same payment ID", "Bank remembers: already charged", PINK),
                 ("Final status", "SUCCESS  —  charged exactly once", GREEN)]
        for i, (a, b, c) in enumerate(steps):
            if t - 32 < i * 1.7: continue
            y = 175 + i * 92
            rr(d, [170, y, 1110, y + 76], 18, (255, 255, 255, 240))
            d.ellipse([200, y + 18, 240, y + 58], fill=c)
            d.text((220, y + 25), str(i + 1), font=f(22), fill=WHITE, anchor="ma")
            d.text((265, y + 12), a, font=f(26), fill=DARK)
            d.text((265, y + 44), b, font=f(21, False), fill=GREY)
        caption(d, "Same ID to the bank = safe recovery, no double charge")
    elif t < 48:  # chaos proof
        center(d, 82, "5. Proof: chaos test", f(44))
        p = ease((t - 40) / 3.5)
        n = int(20000 * p)
        rr(d, [120, 170, 620, 520], 28, (232, 250, 238))
        d.text((370, 205), f"{n:,}", font=f(64), fill=DARK, anchor="ma")
        d.text((370, 285), "payments", font=f(28, False), fill=GREY, anchor="ma")
        d.text((370, 350), "0", font=f(84), fill=GREEN, anchor="ma")
        d.text((370, 450), "double charges", font=f(30), fill=GREEN, anchor="ma")
        rows = ["20% duplicate requests", "5% crash after bank charge",
                "Recovery fixed every UNKNOWN", "Ledger balanced: debit = credit",
                "Reconciliation vs bank CSV: clean", "9/9 tests pass"]
        for i, r in enumerate(rows):
            if t - 40 < 1 + i * 0.9: continue
            y = 180 + i * 58
            rr(d, [660, y, 1160, y + 48], 14, (255, 255, 255, 240))
            d.text((690, y + 11), "✓  " + r, font=f(22), fill=DARK)
        caption(d, "Killed servers during payments. Still zero doubles.")
    else:  # end
        center(d, 135, "PayGuard", f(74), PINK)
        center(d, 230, "Built by Anushka Talari", f(36))
        center(d, 300, "Software Developer · AI/ML Engineer · Bengaluru", f(27, False), MUT)
        center(d, 355, "Java · Spring Boot · Postgres · Redis · Kafka", f(26), LAV)
        rr(d, [300, 415, 980, 493], 39, (255, 255, 255, 240))
        center(d, 437, "github.com/TalariAnushka/payguard", f(28), DARK)
        center(d, 530, "Pay once. Never twice.", f(32), WHITE)
        caption(d, "The reliability layer inside real payment systems")
    return img

if __name__ == "__main__":
    mp4 = os.path.join(OUT, "payguard-demo.mp4")
    cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
           "-preset", "medium", "-movflags", "+faststart", mp4]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    for i in range(DUR * FPS):
        p.stdin.write(frame(i / FPS).tobytes())
    p.stdin.close(); err = p.stderr.read().decode(); p.wait()
    print("mp4 rc", p.returncode, err[-300:])
    # thumbnail at chaos-proof moment
    frame(46).save(os.path.join(OUT, "thumbnail.png"))
    # GIF 640 wide, 10 fps
    gif = os.path.join(OUT, "payguard-demo.gif")
    subprocess.run(["ffmpeg", "-y", "-i", mp4, "-vf", "fps=10,scale=640:-1:flags=lanczos,split[s0][s1];[s0]palettegen[p];[s1][p]paletteuse",
                    "-loop", "0", gif], check=True, capture_output=True)
    print("done", mp4, gif)
