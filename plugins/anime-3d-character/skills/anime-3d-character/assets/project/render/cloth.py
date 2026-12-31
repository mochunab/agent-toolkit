"""Paint for the outfit. Prints follow sheet coordinates so they match refs/sheet.jpg."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent.parent / "outfit"))
from materials import sm, mix, hexc, noise, dot, cloth, metal, flat, add
from base import K, YS
XY = lambda c: (np.abs(c["P"][:, 0]) * K, YS(c["P"][:, 1]))
ln = lambda d, w=.55: sm(w + .25, w - .25, np.abs(d))
def two(c, base, shade, d=None, cut=(-.02, .06)): d = dot(c) if d is None else d; return mix(hexc(shade), hexc(base), sm(*cut, d) * (1 - c["sh"]))

def jacket(c):
    X, ys = XY(c); z = c["P"][:, 2]; arm = c["pid"] >= 3; u, t = c["uv"].T; d = dot(c) - .10
    yb = np.where(arm, 206 + (79 - X) * .64, 209 + (54 - X) * .57); dark = ys < yb; strip = (np.abs(z + .022) < .0155) & (ys < 175) & (X > 22); lining = (~arm) & (z > 0) & (X < 24 + (190 - ys) * .55); dark &= ~(strip | lining)
    lit = sm(-.02, .05, d) * (1 - c["sh"]); soft = sm(.30, .55, d); cream = mix(mix(hexc("c3b6aa"), hexc("eae1d3"), lit), hexc("f6f0e6"), soft * lit); coal = mix(mix(hexc("26252a"), hexc("393839"), lit), hexc("454446"), soft * lit); col = np.where(dark[:, None], coal, cream)
    seam = ln(ys - yb) * ~(strip | lining); band = np.where(arm, ln((t - .2905) * K, .5), ln(ys - 281.2, .5)); placket = (~arm) * (z > 0) * ln(X - 31, .3) * (ys > 200) * .55; col = mix(col, hexc("2a2325"), np.clip(seam + band + placket, 0, 1)); edge = (ln(np.abs(z + .022) - .0155, .0011)) * (ys < 175) * (X > 22); col = mix(col, hexc("2a2325"), edge * .9)
    return np.where(c["back"][:, None], mix(hexc("8d8178"), hexc("b9ada1"), lit), col)
def collar(c):
    v = c["uv"][:, 1]; out = v >= 0; lit = sm(-.05, .05, dot(c) - .02) * (1 - .8 * c["sh"]); a = mix(hexc("cbbfb2"), hexc("f3ecdf"), lit); b = mix(hexc("a99c92"), hexc("d3c8bb"), lit); col = np.where((out ^ c["back"])[:, None], a, b); rim = sm(.945, .955, v) + sm(.978, .984, np.abs(c["uv"][:, 0])) * out; return mix(col, mix(hexc("7f95a3"), hexc("a9c0cb"), lit), np.clip(rim, 0, 1) * out)
def top(c):
    X, ys = XY(c); d = dot(c); lit = sm(.02, .10, d - .12) * (1 - c["sh"]); col = mix(hexc("211f2a"), hexc("343340"), lit); col = mix(col, hexc("42414f"), .75 * sm(.55, .75, d) * lit); neck = ys < 153.5
    col = np.where(neck[:, None], mix(hexc("1b1a20"), hexc("29282f"), lit), col); under = np.exp(-((ys - 218 - .012 * X ** 2) / 5) ** 2) * (c["P"][:, 2] > .02) * (X < 24); return mix(col, hexc("23212c"), .7 * sm(.3, .6, under))
def skirt(c):
    p = np.mod(c["uv"][:, 0], 1); ys = c["uv"][:, 1]; band = ys < 297; d = dot(c); lit = sm(-.05, .08, d - .10) * (1 - c["sh"]); col = mix(hexc("26252f"), hexc("3b3a43"), lit); col = mix(col, hexc("4a4953"), .8 * lit * sm(.25, .75, p) * sm(.35, .7, d)); col = mix(col, hexc("23222b"), .75 * sm(.80, .97, p) * ~band); col = mix(col, hexc("23222b"), .35 * sm(.16, .0, p) * ~band)
    col = np.where(band[:, None], mix(hexc("26252d"), hexc("3a3942"), lit), col); col = mix(col, hexc("15141a"), .9 * ln(ys - 297, .5)); col = mix(col, hexc("1b1a21"), .5 * ln(ys - 402.5, .3)); return np.where(c["back"][:, None], hexc("1c1b22"), col)
def sockb(c): v = c["uv"][:, 1]; f = c["V"][:, 2]; col = mix(hexc("1c1b1f"), hexc("33312f"), sm(-.02, .06, dot(c)) * (1 - c["sh"])); col = mix(col, hexc("4c4743"), .55 * sm(.80, .98, f)); return mix(col, hexc("111014"), ln(YS(c["P"][:, 1]) - 459.5, .35) * .8)
def sockw(c): ys = YS(c["P"][:, 1]); col = two(c, "f7f7fa", "c9c8d8", dot(c) - .08); rib = .12 * sm(.6, .9, noise(c["uv"][:, 0] * 60)); col = mix(col, hexc("b9b8c9"), rib); return mix(col, hexc("2c2b30"), sm(612.3, 612.8, ys) * sm(619.4, 618.9, ys))
def shoe(c):
    q, ph = c["uv"].T; side = np.abs(np.cos(ph)); y = c["P"][:, 1]; lit = sm(-.03, .06, dot(c) - .06) * (1 - c["sh"]); pick = lambda a, b: mix(hexc(a), hexc(b), lit); col = pick("a99c91", "d8cdc0"); toe = q - .80 + 1.6 * (y - .045); mud = q - .70 + 2.4 * (y - .035); col = np.where((mud > 0)[:, None], pick("b3a69a", "e4dacd"), col); col = np.where((toe > 0)[:, None], pick("b8aca0", "ece4d8"), col)
    heel = np.maximum(q - .15 - .8 * (y - .05), y - .073); col = np.where((heel < 0)[:, None], pick("1f1e22", "343338"), col); k = q - .8 * (y - .055); s = side > .35; a, b = np.abs(k - .46) - .105, np.abs(y - .062) - .0125; box = np.maximum(a, b * 6); col = np.where(((box < 0) & s)[:, None], pick("1e1d21", "302f34"), col); cut = (np.abs(k - .475) < .018) & (box < 0) & s; col = np.where(cut[:, None], pick("a99c91", "d8cdc0"), col)
    a2, b2 = np.abs(k - .465) - .115, np.abs(y - .0435) - .0052; m = np.maximum(a2, b2 * 6); col = np.where(((m < 0) & s)[:, None], pick("5fae95", "9fe3c8"), col); eye = (np.abs(ph - np.pi / 2) - np.interp(q, [.42, .74], [.78, .60])); ey = (q > .40) & (q < .76)
    line = np.maximum.reduce([ln(toe, .0035), ln(mud, .0035) * (toe < 0), ln(heel, .0018), ln(box, .003) * s, ln(m, .003) * s, ln(eye, .02) * ey, ln(q - .76, .004) * (eye < 0)]); return mix(col, hexc("3a2f2e"), .9 * line)
def ln(d, w=.55): return sm(w * 1.45, w * .55, np.abs(d))
TOE = .088
def sole(c):
    f, y = c["uv"].T; lit = sm(-.05, .05, dot(c) + .02) * (1 - .7 * c["sh"]); wave = -.0035 + .0028 * np.sin(f * 21); dark = (y < wave) | ((f > .86) & (y < .016 - 26 * (np.mod(np.abs(c["P"][:, 0]), 1) - TOE) ** 2)); col = mix(hexc("b3a89c"), hexc("eee7db"), lit); col = mix(col, hexc("a2968a"), .8 * sm(.0035, .001, np.abs(y - .013 - .003 * np.sin(f * 15 + 1)))); return np.where(dark[:, None], mix(hexc("222126"), hexc("37363b"), lit), col)
def glass(c): t = c["V"][:, 0] + c["V"][:, 1]; return mix(hexc("15151a"), hexc("3a4148"), sm(.2, .25, t) * sm(.55, .5, t))
def hard(c): return two(c, "4a4a50", "2a2a2f", dot(c) - .15)
add("jacket", fn=jacket, line=2, gap=.0045, ink="241f22"); add("collar", fn=collar, gap=.003, ink="241f22"); add("zip", fn=lambda c: two(c, "a4bccb", "6f8795"), gap=.001, ink="2a2c33"); add("top", fn=top, gap=.005, ink="121118")
add("skirt", fn=skirt, gap=.0035, ink="121117"); add("belt", fn=lambda c: mix(two(c, "2c2b2f", "19181b"), hexc("46454a"), .6 * sm(.55, .7, dot(c))), line=2, gap=.002, ink="0c0b0e"); add("hard", fn=hard, line=2, gap=.0015, ink="0f0e12"); add("glass", fn=glass, line=2, ink="0f0e12")
add("sockb", fn=sockb, gap=.006, ink="0f0e10"); add("sockw", fn=sockw, gap=.006, ink="38353f"); add("shoe", fn=shoe, gap=.004, ink="2b2424"); add("sole", fn=sole, gap=.004, ink="1f1b1d"); add("pad", fn=lambda c: two(c, "ddd2c5", "ab9e93"), line=2, gap=.003, ink="2b2424"); add("lace", fn=lambda c: two(c, "efe8dd", "b5a99d"), line=2, gap=.0012, ink="4a3f3d")
add("mintpart", fn=lambda c: mix(two(c, "7fd6b8", "4a9c86"), hexc("c4f5e2"), sm(.62, .8, dot(c))), line=2, gap=.001, ink="1f3a35"); add("dark", fn=lambda c: two(c, "3a393d", "232226"), line=2, gap=.001, ink="17161a"); add("pocket", fn=lambda c: two(c, "3b3a3e", "26252a"), line=2, gap=.0015, ink="141317")
