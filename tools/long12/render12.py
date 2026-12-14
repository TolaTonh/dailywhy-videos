"""16:9 long-form, full-screen photo style. Usage: render2.py <f0> <f1> <out.mp4> | render2.py preview t1 t2 ..."""
import sys, json, math, subprocess
sys.path.insert(0, "/home/claude/shorts")
from engine import FB, FX, FS, ease, back, clamp, mix, wrap, caption_chunks
from PIL import Image, ImageDraw, ImageEnhance
W, H, FPS = 1920, 1080, 30
ACC, RED, GREEN, WHITE, BG = (255, 196, 70), (255, 110, 95), (110, 230, 150), (245, 247, 250), (10, 16, 30)
D = "/home/claude/shorts/long12/"; PH = "/home/claude/shorts/photos/px_%s.jpg"
S = json.load(open(D + "script.json")); TM = json.load(open(D + "long12_timing.json")); SENTS = TM["sentences"]; DUR = TM["duration"]
CHS = {c["key"]: c for c in S["chapters"]}; ORDER = [c["key"] for c in S["chapters"]]
STORY = [k for k in ORDER if CHS[k]["year"]]
PHOTOS = {
 "intro": "3768652 230976 5800210 25915231 3768654 12463499 41099746 20179536",
 "colors": "230976 5800210 20179536 11785247 19898947 30756546 368690 33805267",
 "red": "25915231 5800210 11785247 20179536 19898947 2019833 27046715 41113115",
 "black": "25915231 20179536 5800210 11785247 33366061 15273870 1098745 41113115",
 "numbers": "230976 35488291 30756546 18090304 41099746 6308947 39747248 20179536",
 "aim": "35488291 39747248 230976 8281079 30756546 368690 32856535 41099746",
 "approach": "3768652 8281079 730778 35488291 3768654 12463499 39747248",
 "papi": "3768652 35488291 8281079 730778 3768654 39747248 41099746 12463499",
 "runway": "3768654 3768652 12463499 230976 38355845 730778 39747248 8281079",
 "taxi": "38355845 12463499 11785247 41113115 14999417 12257586 19898947 1098745",
 "outro": "3768652 41099746 15273870 33805267",
}
BLUE = (100, 160, 255)
OVER = {
 ("colors", 1): [(470, "WHITE = RUNWAY", WHITE, 170)],
 ("colors", 2): [(470, "YELLOW = TAXIWAY", ACC, 160)],
 ("red", 1): [(470, "RED = STOP", RED, 220)],
 ("red", 5): [(430, "4 YELLOW LINES", ACC, 170), (640, "2 SOLID \u00b7 2 DASHED", WHITE, 100)],
 ("black", 1): [(470, "BLACK = YOU ARE HERE", ACC, 140)],
 ("black", 7): [(470, "RED \u00b7 BLACK \u00b7 YELLOW", ACC, 150)],
 ("numbers", 2): [(470, "270\u00b0 \u2192 27", ACC, 230)],
 ("numbers", 4): [(470, "L \u00b7 C \u00b7 R", ACC, 240)],
 ("numbers", 7): [(430, "4 \u00b7 8 \u00b7 12 \u00b7 16", ACC, 200), (650, "STRIPES = WIDTH", WHITE, 110)],
 ("aim", 1): [(470, "~1,000 FT", ACC, 240)],
 ("aim", 3): [(470, "EVERY 500 FT", ACC, 220)],
 ("aim", 6): [(470, "LAST SIGN: 950+ FT", ACC, 160)],
 ("approach", 2): [(470, "2,400\u20133,000 FT", ACC, 200)],
 ("approach", 5): [(470, "TWICE A SECOND", ACC, 180)],
 ("papi", 3): [(430, "2 WHITE + 2 RED", ACC, 180), (650, "ON THE GLIDE PATH (~3\u00b0)", WHITE, 100)],
 ("papi", 4): [(470, "TOO HIGH", RED, 220)],
 ("papi", 5): [(470, "TOO LOW", RED, 220)],
 ("runway", 0): [(470, "EDGE: WHITE", WHITE, 200)],
 ("runway", 1): [(470, "LAST 2,000 FT: YELLOW", ACC, 140)],
 ("runway", 4): [(470, "ALL RED = THE END", RED, 170)],
 ("runway", 5): [(470, "GREEN = START", GREEN, 190)],
 ("runway", 6): [(470, "RED = END", RED, 220)],
 ("taxi", 1): [(470, "BLUE = TAXIWAY EDGE", BLUE, 150)],
 ("taxi", 2): [(470, "GREEN = CENTERLINE", GREEN, 150)],
 ("taxi", 5): [(470, "WHITE + GREEN", ACC, 200)],
 ("taxi", 6): [(470, "24\u201330 FLASHES / MIN", ACC, 160)],
}
_A = dict(kind="Manual", source="FAA Aeronautical Information Manual")
SRC = {
 ("red", 6): dict(_A, title="Section 3. Airport Marking Aids and Signs", fact=["The solid lines are always on the side where the aircraft must hold"]),
 ("papi", 7): dict(_A, title="Section 1. Airport Lighting Aids", fact=["Visible from about 5 miles during the day and up to 20 miles at night"]),
}
# ---- build shot list: (start, end, photo, chapter, local, zoom_in) ----
SHOTS = []; CARDT = {}
for ck in ORDER:
    ss = [x for x in SENTS if x["chapter"] == ck]; ph = PHOTOS[ck].split(); pi = 0
    for j, x in enumerate(ss):
        t0 = x["start"] - 0.15; nxt = ss[j + 1]["start"] - 0.15 if j + 1 < len(ss) else None
        if nxt is None:
            k = ORDER.index(ck); nxt = ([y for y in SENTS if y["chapter"] == ORDER[k + 1]][0]["start"] - 1.3) if k + 1 < len(ORDER) else DUR
        n = 2 if (nxt - t0) > 6.5 and (ck, j) not in OVER and (ck, j) not in SRC else 1
        for q in range(n):
            a = t0 + (nxt - t0) * q / n; b = t0 + (nxt - t0) * (q + 1) / n
            SHOTS.append((a, b, ph[pi % len(ph)], ck, j, len(SHOTS) % 2 == 0)); pi += 1
    if CHS[ck]["year"]: CARDT[ck] = ss[0]["start"] - 1.3
SHOTS[0] = (0.0,) + SHOTS[0][1:]
import sys as _s; _s.path.insert(0, '/home/claude/shorts')
import copy
DISP = copy.deepcopy(SENTS)
for x in DISP:
    for a_, b_ in (("nine dash twenty-seven", "9-27"), ("PAPI", "PAPI")): x["text"] = x["text"].replace(a_, b_)
CHUNKS = caption_chunks(DISP, maxwords=8)
_c = {}
def load(pid):
    if pid not in _c:
        im = Image.open(PH % pid).convert("RGB"); im.thumbnail((2400, 2400)); _c[pid] = im
        if len(_c) > 6: _c.pop(next(iter(_c)))
    return _c[pid]
GR = Image.new("RGBA", (W, H), (0, 0, 0, 255)); g = Image.new("L", (1, H))
for y in range(H): g.putpixel((0, y), int(min(255, max(0, 1 - y / 300) ** 1.4 * 170 + max(0, (y - 620) / 460) ** 1.2 * 225)))
GR.putalpha(g.resize((W, H)))
def photo(pid, p, zin, dim=0.15):
    src = load(pid); sw, sh = src.size; ar = W / H
    cw, ch = (sw, sw / ar) if sw / sh < ar else (sh * ar, sh)
    z = 1.0 + 0.10 * (p if zin else 1 - p); cw, ch = cw / z, ch / z
    cx, cy = sw / 2, sh * (0.45 if sh > sw else 0.5); cy = min(max(cy, ch / 2), sh - ch / 2)
    im = src.resize((W, H), Image.BILINEAR, box=(cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2))
    return ImageEnhance.Brightness(im).enhance(1 - dim).convert("RGBA")
def stext(d, x, y, s, f, col, sw=8): d.text((x, y), s, font=f, fill=col, anchor="mm", stroke_width=sw, stroke_fill=(0, 0, 0))
def fsz(sz, k=1.0): return FB[150].font_variant(size=max(8, int(sz * k)))
def frame(t):
    si = max(i for i, s_ in enumerate(SHOTS) if s_[0] <= t); a, b, pid, ck, j, zin = SHOTS[si]
    card = None
    for k_, ct in CARDT.items():
        if ct <= t < ct + 2.6: card = (k_, t - ct)
    over = OVER.get((ck, j)); sent = [x for x in SENTS if x["chapter"] == ck and x["local"] == j][0]
    lesson = sent["text"].startswith("Lesson")
    if card: pid = PHOTOS[card[0]].split()[0]
    im = photo(pid, clamp((t - a) / max(b - a, 0.1)), zin, 0.55 if (card or lesson) else (0.4 if over else 0.15))
    srcs = SRC.get((ck, j))
    if srcs and not card:
        import doccard2 as DC
        im = DC.frame(max(0.0, t - a), dict(srcs, photo=pid), (W, H), "dark", max(b - a, 1.0), u=1.12).convert("RGBA")
    im.alpha_composite(GR); d = ImageDraw.Draw(im)
    if card:
        k_, tc = card; c = CHS[k_]; n = STORY.index(k_) + 1; p = clamp(back(tc / 0.45), 0.05, 1.1)
        stext(d, W / 2, 300, f"CHAPTER {n} OF 9", FX[58], WHITE, 5)
        stext(d, W / 2, 500, c["year"], fsz(300 if len(c["year"]) <= 5 else 210 if len(c["year"]) <= 9 else 170, p), ACC, 14)
        if tc > 0.5: stext(d, W / 2, 720, c["card"], fsz(96, clamp(back((tc - 0.5) / 0.35), 0.05, 1.08)), RED, 10)
    elif lesson:
        ts = t - sent["start"]; head, body = sent["text"].split(". ", 1); p = clamp(back(ts / 0.4), 0.05, 1.1)
        bw = d.textlength(head.upper(), font=fsz(84)) + 90
        d.rounded_rectangle([W / 2 - bw / 2, 330, W / 2 + bw / 2, 460], radius=60, fill=ACC)
        d.text((W / 2, 395), head.upper(), font=fsz(84), fill=(20, 20, 25), anchor="mm")
        if ts > 1.0:
            lines = wrap(body.upper(), fsz(96), 1600, d)
            for li, ln in enumerate(lines): stext(d, W / 2, 600 + li * 115, " ".join(ln), fsz(96, clamp(back((ts - 1.0) / 0.35), 0.05, 1.06)), WHITE, 10)
    elif over:
        ts = t - sent["start"]
        for oi, (y, text, col, size) in enumerate(over):
            dl = 0.5 + oi * 0.5
            if ts > dl: stext(d, W / 2, y, text, fsz(size, clamp(back((ts - dl) / 0.3), 0.05, 1.08)), col, 12)
    # badge, chapter, progress
    d.rounded_rectangle([40, 36, 40 + d.textlength("DAILY WHY", font=FX[36]) + 40, 92], radius=28, fill=(0, 0, 0))
    d.text((60, 64), "DAILY", font=FX[36], fill=WHITE, anchor="lm"); d.text((60 + d.textlength("DAILY ", font=FX[36]), 64), "WHY", font=FX[36], fill=ACC, anchor="lm")
    if not card:
        nm = CHS[ck]["name"].upper(); cw_ = d.textlength(nm, font=FX[36]) + 50
        d.rounded_rectangle([W - 40 - cw_, 36, W - 40, 92], radius=28, fill=(0, 0, 0)); d.text((W - 40 - cw_ / 2, 64), nm, font=FX[36], fill=ACC, anchor="mm")
    d.rectangle([0, H - 8, W, H], fill=(0, 0, 0)); d.rectangle([0, H - 8, int(W * t / DUR), H], fill=ACC)
    cur = [c for c in CHUNKS if c["start"] - 0.05 <= t < c["hold"]]
    if cur and not card:
        c = cur[-1]; f_ = FX[58].font_variant(size=50); words = [w_ for w_, _, _ in c["words"]]
        lines = wrap(" ".join(words), f_, 1500, d); lh = 66; ytop = 950 - (len(lines) - 1) * lh / 2
        boxw = max(d.textlength(" ".join(l), font=f_) for l in lines) + 60
        d.rounded_rectangle([W / 2 - boxw / 2, ytop - 46, W / 2 + boxw / 2, ytop + (len(lines) - 1) * lh + 46], radius=24, fill=(0, 0, 0))
        wi = 0
        for li, ln in enumerate(lines):
            lw = d.textlength(" ".join(ln), font=f_); x = W / 2 - lw / 2; y = ytop + li * lh
            for w_ in ln:
                _, ws, we = c["words"][wi]; wi += 1
                col = ACC if ws <= t < we + 0.08 else (WHITE if t >= ws else (150, 152, 158))
                d.text((x, y), w_, font=f_, fill=col, anchor="lm"); x += d.textlength(w_ + " ", font=f_)
    return im.convert("RGB")
if __name__ == "__main__":
    if sys.argv[1] == "preview":
        for ts in sys.argv[2:]:
            frame(float(ts)).resize((640, 360)).save(f"/tmp/claude-0/-home-claude/9d670411-ef6e-51b8-9718-147962d89438/scratchpad/L12_{int(float(ts)*10):05d}.jpg")
    elif sys.argv[1] == "info":
        print(len(SHOTS), "shots", round(DUR / len(SHOTS), 1), "s avg"); print(CARDT)
    else:
        f0, f1, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                               "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
        for fi in range(f0, f1): ff.stdin.write(frame(fi / FPS).tobytes())
        ff.stdin.close(); ff.wait()
