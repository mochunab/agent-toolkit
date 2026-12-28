"""반투명 워터마크 모델 추정 — 같은 로고가 찍힌 사진 여러 장에서 픽셀별 투명도(α)와 색(W)을 계산한다.

원리: 찍힌 색 I = (1 - α)·J + α·W  (J = 로고 밑 원래 색, α = 투명도, W = 로고 색)
      ① 여러 사진의 밝기 변화(기울기) 중앙값으로 배경을 지워 로고 위치(영향권)를 자동 탐지한다.
      ② 영향권 바깥 테두리 값을 라플라스 방정식으로 안쪽에 매끄럽게 이어 붙여 J를 1차 짐작한다.
      ③ 사진 여러 장의 (J, I) 쌍에 픽셀마다 직선 I = β·J + C (β = 1 - α, C = α·W)를 맞춘다.
         로고 색은 0~255 범위로 제한하고, F 검정으로 데이터가 지지하는 가장 단순한 모델을 고른다.
      ④ 현재 모델로 걷어낸 결과에서 옅은 잔상만 정리(TV 잡음 제거)해 J 짐작을 고치고 다시 맞춘다(--refine).

사용:
    python estimate_template.py <모델 저장 폴더> <사진 파일 또는 폴더...> [옵션]

예시:
    python estimate_template.py ./models ./photos/*.jpg
    python estimate_template.py ./models ./photos --preset bottom-right
    python estimate_template.py ./models ./photos --anchor 0.5,0.5 --half-box 0.15,0.10 --color
"""
import argparse
import os
import sys

import cv2
import numpy as np
from PIL import Image
from scipy import sparse
from scipy.fft import dstn, idstn
from scipy.ndimage import binary_dilation, binary_opening, gaussian_filter
from scipy.sparse.linalg import splu

IMAGE_EXT = (".jpg", ".jpeg", ".png", ".webp")
PRESETS = {
    "center": ((0.50, 0.50), (0.15, 0.10)),
    "bottom-right": ((0.86, 0.90), (0.13, 0.08)),
    "bottom-left": ((0.14, 0.90), (0.13, 0.08)),
    "top-right": ((0.86, 0.10), (0.13, 0.08)),
    "top-left": ((0.14, 0.10), (0.13, 0.08)),
}
DEFAULT_ANCHOR = PRESETS["center"][0]
DEFAULT_HALF_BOX = PRESETS["center"][1]

GROW_REF = 10  # 자동 탐지된 로고 영역을 넉넉히 넓히는 폭 (기준 너비 1536px)
MAX_ALPHA = 0.65  # 추정 투명도 상한 (이보다 큰 값은 잡음으로 간주)
FOREIGN_WEIGHT = 0.5  # 다른 너비 사진을 크기 변환해 합칠 때의 가중치
F_MIN = 6.0  # 더 복잡한 픽셀 모델을 채택하는 F 검정 기준 (클수록 보수적)
TV_LAMBDA = 6.0  # 재추정(--refine) 시 잔상 정리 세기 (밝기 단위)
REFINE = 4  # 재추정 반복 횟수
MIN_PHOTOS = 10  # 너비별 독립 모델을 만들기 위한 최소 사진 수
RGB2Y = np.array([0.299, 0.587, 0.114], dtype=np.float64)


def collect_images(inputs):
    """파일·폴더 인자 목록을 정렬된 이미지 경로 목록으로 펼친다."""
    paths = []
    for item in inputs:
        if os.path.isdir(item):
            for name in sorted(os.listdir(item)):
                if name.lower().endswith(IMAGE_EXT):
                    paths.append(os.path.join(item, name))
        elif os.path.isfile(item) and item.lower().endswith(IMAGE_EXT):
            paths.append(item)
    return paths


def load_rgb(path):
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.float64)


def parse_pair(text, name):
    try:
        a, b = (float(x.strip()) for x in text.split(","))
    except ValueError:
        sys.exit(f"--{name} 형식이 잘못됨: {text!r} (예: 0.5,0.5)")
    return (a, b)


def box(w, h, anchor=DEFAULT_ANCHOR, half_box=DEFAULT_HALF_BOX):
    """로고 탐색 영역 (x0, y0, x1, y1). 너비가 같으면 영역 크기가 같다."""
    hw = round(half_box[0] * w)
    hh = round(half_box[1] * w)
    bw, bh = 2 * hw, 2 * hh
    if bw <= 8 or bh <= 8 or bw > w or bh > h:
        return None
    cx = round(anchor[0] * w)
    cy = round(anchor[1] * h)
    x0 = max(0, min(w - bw, cx - hw))
    y0 = max(0, min(h - bh, cy - hh))
    return x0, y0, x0 + bw, y0 + bh


def model_anchor_halfbox(model):
    anchor = tuple(float(v) for v in model["anchor"]) if "anchor" in model else DEFAULT_ANCHOR
    half_box = tuple(float(v) for v in model["half_box"]) if "half_box" in model else DEFAULT_HALF_BOX
    return anchor, half_box


def model_box(w, h, model):
    anchor, half_box = model_anchor_halfbox(model)
    return box(w, h, anchor, half_box)


def alpha_2d(model):
    """2D 평균 투명도 지도 (bh, bw)."""
    b = model["beta"]
    return (1.0 - b.mean(axis=2)) if b.ndim == 3 else (1.0 - b)


def beta_3d(model):
    """RGB 브로드캐스트용 (bh, bw, 1) 또는 (bh, bw, 3) 형태 β."""
    b = model["beta"]
    return b if b.ndim == 3 else b[..., None]


def c_lum(model):
    """밝기 기준 α·W 지도 (bh, bw)."""
    c = model["C"]
    return c @ RGB2Y if c.ndim == 3 else c


def load_mask(mask_path, bw, bh, w, grow_ref=GROW_REF):
    """사용자 지정 마스크(.png/.jpg/.npy)를 영향권(bool 배열)으로 변환한다."""
    if mask_path.endswith(".npy"):
        arr = np.load(mask_path).astype(np.float32)
        if arr.max() > 1.0:
            arr = arr / 255.0
    else:
        arr = np.asarray(Image.open(mask_path).convert("L"), dtype=np.float32) / 255.0
    resized = cv2.resize(arr, (bw, bh), interpolation=cv2.INTER_LINEAR)
    grow = max(2, round(grow_ref * w / 1536))
    om = binary_dilation(resized > 0.05, np.ones((2 * grow + 1, 2 * grow + 1), dtype=bool))
    om[:2], om[-2:], om[:, :2], om[:, -2:] = False, False, False, False
    return om


def detect_support(crops, w, grow_ref=GROW_REF):
    """여러 사진의 영역(N, bh, bw[, 3])에서 로고 위치(영향권)를 자동 탐지한다.

    배경은 사진마다 달라 기울기 중앙값에서 상쇄되고, 고정된 로고의 경계와 내부만 남는다.
    컬러(RGB) 입력이면 3채널 각각의 기울기·편차를 합산해 밝기 대비가 적은 유채색 로고도 탐지한다.
    """
    channels = [crops[..., ch] for ch in range(crops.shape[-1])] if crops.ndim == 4 else [crops]
    bh, bw = channels[0].shape[1:3]
    lam = (2.0 * np.cos(np.pi * np.arange(1, bh - 1)[:, None] / (bh - 1)) - 2.0) + (
        2.0 * np.cos(np.pi * np.arange(1, bw - 1)[None, :] / (bw - 1)) - 2.0
    )

    mag_sq = np.zeros((bh, bw), dtype=np.float64)
    val_sq = np.zeros((bh, bw), dtype=np.float64)
    for ch_crops in channels:
        gx = np.median(np.diff(ch_crops, axis=2)[:, :-1, :], axis=0)
        gy = np.median(np.diff(ch_crops, axis=1)[:, :, :-1], axis=0)
        mag_sq[:-1, :-1] += gx * gx + gy * gy

        fx = np.zeros((bh, bw), dtype=np.float64)
        fy = np.zeros((bh, bw), dtype=np.float64)
        fx[:-1, :-1], fy[:-1, :-1] = gx, gy
        div = np.zeros((bh, bw), dtype=np.float64)
        div[:, 1:] += fx[:, 1:] - fx[:, :-1]
        div[1:, :] += fy[1:, :] - fy[:-1, :]
        delta = np.zeros((bh, bw), dtype=np.float64)
        delta[1:-1, 1:-1] = idstn(dstn(div[1:-1, 1:-1], type=1) / lam, type=1)
        val_sq += delta * delta

    mag = np.sqrt(mag_sq / len(channels))
    val = np.sqrt(val_sq / len(channels))

    mag_noise = 1.4826 * np.median(mag)
    val_noise = 1.4826 * np.median(val)
    mag_hit = mag > max(1.0, 5.0 * mag_noise, 0.12 * float(mag.max()))
    val_hit = val > max(2.0, 5.0 * val_noise, 0.12 * float(val.max()))
    seed = mag_hit | val_hit

    cleaned = binary_opening(seed, np.ones((2, 2), dtype=bool))
    if cleaned.sum() >= 16:
        seed = cleaned

    grow = max(3, round(grow_ref * w / 1536))
    om = binary_dilation(seed, np.ones((2 * grow + 1, 2 * grow + 1), dtype=bool))
    om[:2], om[-2:], om[:, :2], om[:, -2:] = False, False, False, False
    if om.sum() < 16:
        sys.exit(
            "탐색 영역 안에서 일관된 워터마크 신호를 찾지 못했습니다. "
            "--preset 또는 --anchor / --half-box 로 로고 위치를 맞추고, 같은 워터마크가 찍힌 사진 10장 이상을 넣어 주세요."
        )
    return om


class Filler:
    """영향권 바깥 테두리 값을 안쪽으로 매끄럽게 이어 붙인다 (라플라스 방정식)."""

    def __init__(self, om):
        h, w = om.shape
        ys, xs = np.nonzero(om)
        n = len(ys)
        idx = -np.ones((h, w), dtype=np.int64)
        idx[ys, xs] = np.arange(n)
        rows, cols, vals, brow, bcol = [np.arange(n)], [np.arange(n)], [np.full(n, 4.0)], [], []
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            ny, nx = ys + dy, xs + dx
            inside = om[ny, nx]
            rows.append(np.nonzero(inside)[0])
            cols.append(idx[ny[inside], nx[inside]])
            vals.append(-np.ones(inside.sum()))
            brow.append(np.nonzero(~inside)[0])
            bcol.append(ny[~inside] * w + nx[~inside])
        a = sparse.csc_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(n, n))
        self.lu = splu(a)
        br, bc = np.concatenate(brow), np.concatenate(bcol)
        self.b = sparse.csr_matrix((np.ones(len(br)), (br, bc)), shape=(n, h * w))

    def __call__(self, img):
        flat = img.reshape(img.shape[0] * img.shape[1], -1)
        return self.lu.solve(np.asarray(self.b @ flat))


def crop_roi(img, w, anchor, half_box, warps=None, margin=16):
    """너비 w 기준 탐색 영역을 자른다. 다른 너비 사진은 warps[원래 너비]로 옮겨 온다."""
    h_k, w_k = img.shape[:2]
    b = box(w_k, h_k, anchor, half_box)
    if b is None:
        return None, 0.0
    x0, y0, x1, y1 = b
    if w_k == w:
        return img[y0:y1, x0:x1], 1.0
    m = np.array(warps[w_k], dtype=np.float64)
    m[:, 2] -= m[:, :2] @ [margin, margin]
    pad_spec = ((margin, margin), (margin, margin)) + (((0, 0),) if img.ndim == 3 else ())
    padded = np.pad(img, pad_spec, mode="reflect")
    src = padded[y0 : y1 + 2 * margin, x0 : x1 + 2 * margin]
    s = np.sqrt(abs(np.linalg.det(m[:, :2])))
    if s < 1.0:
        sigma = 0.6 * np.sqrt(1.0 / s**2 - 1.0)
        if src.ndim == 3:
            src = np.stack([gaussian_filter(src[..., ch], sigma) for ch in range(3)], axis=2)
        else:
            src = gaussian_filter(src, sigma)
    bw, bh = 2 * round(half_box[0] * w), 2 * round(half_box[1] * w)
    warped = cv2.warpAffine(src, m, (bw, bh), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    return warped, FOREIGN_WEIGHT


def estimate(
    paths,
    width=None,
    anchor=DEFAULT_ANCHOR,
    half_box=DEFAULT_HALF_BOX,
    warps=None,
    mask_path=None,
    color=False,
    iters=6,
    refine=0,
    tv=TV_LAMBDA,
):
    """너비 width 사진용 워터마크 모델 추정."""
    if width is None:
        widths = {Image.open(p).size[0] for p in paths}
        if len(widths) != 1:
            sys.exit(f"사진 너비가 섞여 있음: {widths} — 같은 너비끼리 넣거나 build_models 를 사용하세요.")
        width = widths.pop()
    w = width
    bw, bh = 2 * round(half_box[0] * w), 2 * round(half_box[1] * w)

    crops_rgb, crops_lum, kw = [], [], []
    for p in paths:
        rgb = load_rgb(p)
        crop, k = crop_roi(rgb, w, anchor, half_box, warps)
        if crop is None:
            continue
        crops_rgb.append(crop)
        crops_lum.append(crop @ RGB2Y)
        kw.append(k)
    if len(crops_lum) < 3:
        sys.exit(f"너비 {w} 모델 추정용 유효 사진이 부족함 ({len(crops_lum)}장)")

    crops_lum = np.stack(crops_lum)
    crops_rgb = np.stack(crops_rgb)
    om = load_mask(mask_path, bw, bh, w) if mask_path else detect_support(crops_rgb if color else crops_lum, w)
    fill = Filler(om)

    rough_in, prior = [], []
    for lum, k in zip(crops_lum, kw):
        rough = np.abs(lum - gaussian_filter(lum, 1.5))
        rough = gaussian_filter(np.where(om, 0.0, rough), 3) / np.maximum(gaussian_filter((~om).astype(float), 3), 1e-3)
        r = fill(rough)[:, 0]
        rough_in.append(r)
        prior.append(k / (1.0 + (r / 2.0) ** 2))
    prior = np.stack(prior)
    refine_prior = np.stack([k / (1.0 + (r / 8.0) ** 2) for k, r in zip(kw, rough_in)])

    if not color:
        j_init = np.stack([fill(lum)[:, 0] for lum in crops_lum])
        beta, c, wt = _fit_channel(crops_lum, j_init, om, prior, refine_prior, iters, refine, tv)
        beta_map = np.ones((bh, bw), dtype=np.float32)
        c_map = np.zeros((bh, bw), dtype=np.float32)
        used = np.zeros((bh, bw), dtype=np.float32)
        beta_map[om], c_map[om], used[om] = beta, c, wt.sum(0)
        c_out = np.repeat(c_map[..., None], 3, axis=2)
    else:
        beta_map = np.ones((bh, bw, 3), dtype=np.float32)
        c_out = np.zeros((bh, bw, 3), dtype=np.float32)
        used = np.zeros((bh, bw), dtype=np.float32)
        for ch in range(3):
            ch_crops = crops_rgb[..., ch]
            j_init = np.stack([fill(img)[:, 0] for img in ch_crops])
            beta, c, wt = _fit_channel(ch_crops, j_init, om, prior, refine_prior, iters, refine, tv)
            beta_map[om, ch] = beta
            c_out[om, ch] = c
            used[om] += wt.sum(0) / 3.0

    return {
        "beta": beta_map,
        "C": c_out,
        "used": used,
        "support": om,
        "width": np.int64(w),
        "n": np.int64(len(crops_lum)),
        "anchor": np.array(anchor, dtype=np.float64),
        "half_box": np.array(half_box, dtype=np.float64),
    }


def _fit_channel(crops, j_init, om, prior, refine_prior, iters, refine, tv):
    i_y = crops[:, om]
    beta, c, wt = _fit_robust(i_y, j_init, prior, iters)
    for _ in range(refine):
        bm, cm = np.ones(om.shape), np.zeros(om.shape)
        bm[om], cm[om] = beta, c
        j_y = np.stack([tv_denoise((crop - cm) / bm, tv)[om] for crop in crops])
        beta, c, wt = _fit_robust(i_y, j_y, refine_prior, iters)
    return beta, c, wt


def _fit_robust(i_y, j_y, prior, iters):
    wt = prior.copy()
    for _ in range(iters):
        beta, c = fit_line(i_y, j_y, wt)
        res = i_y - (beta * j_y + c)
        scale = 1.4826 * np.median(np.abs(res), 0) + 1.0
        u = res / (4.685 * scale)
        wt = prior * np.where(np.abs(u) < 1.0, (1.0 - u**2) ** 2, 0.0)
    return beta, c, wt


def tv_denoise(f, lam, n_iter=60):
    """경계는 살리고 옅은 무늬만 지운다 (총변동 잡음 제거, Chambolle 2004)."""
    px, py = np.zeros_like(f), np.zeros_like(f)

    def div(px_, py_):
        d = np.zeros_like(px_)
        d[:, :-1] += px_[:, :-1]
        d[:, 1:] -= px_[:, :-1]
        d[:-1, :] += py_[:-1, :]
        d[1:, :] -= py_[:-1, :]
        return d

    for _ in range(n_iter):
        u = div(px, py) - f / lam
        gx, gy = np.zeros_like(u), np.zeros_like(u)
        gx[:, :-1] = u[:, 1:] - u[:, :-1]
        gy[:-1, :] = u[1:, :] - u[:-1, :]
        norm = 1.0 + 0.125 * np.hypot(gx, gy)
        px, py = (px + 0.125 * gx) / norm, (py + 0.125 * gy) / norm
    return f - lam * div(px, py)


def fit_line(i_y, j_y, wt):
    """픽셀마다 I = β·J + C 를 맞춘다. 로고 색이 0~255 사이이므로 0 ≤ C ≤ 255·(1-β) 로 제한한다."""
    sw = wt.sum(0) + 1e-9
    sse = lambda b, c: (wt * (i_y - b * j_y - c) ** 2).sum(0)
    lo = 1.0 - MAX_ALPHA

    jm, im = (wt * j_y).sum(0) / sw, (wt * i_y).sum(0) / sw
    dj = j_y - jm
    b0 = (wt * dj * (i_y - im)).sum(0) / np.maximum((wt * dj * dj).sum(0), 1e-6)
    c0 = im - b0 * jm
    ok0 = (b0 >= lo) & (b0 <= 1.0) & (c0 >= 0.0) & (c0 <= 255.0 * (1.0 - b0))

    # 흰색 경계 (W = 255)
    k = 255.0 - j_y
    a1 = np.clip((wt * (i_y - j_y) * k).sum(0) / np.maximum((wt * k * k).sum(0), 1e-6), 0.0, MAX_ALPHA)
    b1, c1 = 1.0 - a1, 255.0 * a1

    # 검정 경계 (W = 0)
    b2 = np.clip((wt * i_y * j_y).sum(0) / np.maximum((wt * j_y * j_y).sum(0), 1e-6), lo, 1.0)
    c2 = np.zeros_like(b2)

    n = sw**2 / np.maximum((wt**2).sum(0), 1e-9)
    e0 = (wt * (i_y - j_y) ** 2).sum(0)
    e1f, e1s = sse(b1, c1), sse(b2, c2)
    shadow = e1s < e1f
    b_1, c_1, e1 = np.where(shadow, b2, b1), np.where(shadow, c2, c1), np.minimum(e1f, e1s)
    e2 = np.where(ok0, sse(b0, c0), e1)

    one = (e0 - e1) / np.maximum(e1 / np.maximum(n - 1.0, 1.0), 1e-6) > F_MIN
    two = ok0 & one & ((e1 - e2) / np.maximum(e2 / np.maximum(n - 2.0, 1.0), 1e-6) > F_MIN)
    return np.where(two, b0, np.where(one, b_1, 1.0)), np.where(two, c0, np.where(one, c_1, 0.0))


def register(ma, mb):
    """두 너비의 모델 사이 위치·크기 관계 (영역 좌표 → 영역 좌표)."""
    a, b = [alpha_2d(m).astype(np.float32) for m in (ma, mb)]
    s = float(mb["width"]) / float(ma["width"])
    (ha, wa), (hb, wb) = a.shape, b.shape
    m0 = np.array([[s, 0.0, wb / 2.0 - s * wa / 2.0], [0.0, s, hb / 2.0 - s * ha / 2.0]], dtype=np.float32)
    inv = cv2.invertAffineTransform(m0).astype(np.float32)
    crit = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-7)
    try:
        _, inv = cv2.findTransformECC(b, a, inv, cv2.MOTION_AFFINE, crit, None, 5)
    except cv2.error:
        pass  # ECC 수렴 실패 시 비례 초기값 유지
    m = cv2.invertAffineTransform(inv)
    wa_i, wb_i = int(ma["width"]), int(mb["width"])
    return {wb_i: {wa_i: m}, wa_i: {wb_i: cv2.invertAffineTransform(m)}}


def save(model, out):
    np.savez_compressed(out, **model)
    alpha = alpha_2d(model)
    scale = max(float(alpha.max()), 0.1)
    Image.fromarray((np.clip(alpha / scale, 0.0, 1.0) * 255).astype("uint8")).save(out.replace(".npz", "_alpha.png"))


def load(path):
    m = np.load(path)
    return {k: m[k] for k in m.files}


def build_models(
    paths,
    anchor=DEFAULT_ANCHOR,
    half_box=DEFAULT_HALF_BOX,
    mask_path=None,
    color=False,
    refine=REFINE,
    min_photos=MIN_PHOTOS,
):
    """너비별 모델 생성. min_photos장 이상인 너비마다 모델을 만들고, 둘 이상이면 크기·위치를 맞춰 합동 학습한다."""
    width = {p: Image.open(p).size[0] for p in paths}
    count = {w: list(width.values()).count(w) for w in set(width.values())}
    widths = sorted((w for w, n in count.items() if n >= min_photos), reverse=True)
    if not widths:
        sys.exit(f"모델을 만들 사진이 부족함 — 너비별 장수 {count}, 한 너비에 {min_photos}장 이상 필요")

    native = {
        w: estimate(
            [p for p in paths if width[p] == w],
            width=w,
            anchor=anchor,
            half_box=half_box,
            mask_path=mask_path,
            color=color,
        )
        for w in widths
    }
    ref = widths[0]
    warps = {w: {} for w in widths}
    for w in widths[1:]:
        r = register(native[w], native[ref])
        warps[ref][w], warps[w][ref] = r[ref][w], r[w][ref]
    for a in widths[1:]:
        for b in widths[1:]:
            if a != b:
                m1, m2 = warps[ref][a], warps[b][ref]
                warps[b][a] = np.hstack([m2[:, :2] @ m1[:, :2], (m2[:, :2] @ m1[:, 2] + m2[:, 2])[:, None]])

    use = [p for p in paths if width[p] in widths]
    return {
        w: estimate(
            use,
            width=w,
            anchor=anchor,
            half_box=half_box,
            warps=warps[w],
            mask_path=mask_path,
            color=color,
            refine=refine,
        )
        for w in widths
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", help="모델(wm_model_w*.npz)을 저장할 폴더")
    ap.add_argument("photos", nargs="+", help="학습용 사진 파일 또는 폴더 (같은 워터마크, 너비당 10장 이상 권장)")
    ap.add_argument("--preset", choices=list(PRESETS), default="center", help="워터마크 위치 프리셋 (기본: center)")
    ap.add_argument("--anchor", help="로고 중심 위치 X,Y (이미지 너비·높이 대비 0~1 비율, 예: 0.5,0.5)")
    ap.add_argument("--half-box", help="탐색 영역 반폭·반높이 HW,HH (이미지 너비 대비 비율, 예: 0.15,0.10)")
    ap.add_argument("--mask", help="(선택) 로고 마스크 이미지(.png/.npy). 생략하면 사진에서 자동 탐지")
    ap.add_argument("--color", action="store_true", help="유채색(컬러) 워터마크일 때 RGB 채널별 추정 사용")
    ap.add_argument("--refine", type=int, default=REFINE, help=f"재추정 반복 횟수 (기본: {REFINE})")
    ap.add_argument("--min-photos", type=int, default=MIN_PHOTOS, help=f"너비별 최소 학습 사진 수 (기본: {MIN_PHOTOS})")
    args = ap.parse_args()

    anchor, half_box = PRESETS[args.preset]
    if args.anchor:
        anchor = parse_pair(args.anchor, "anchor")
    if args.half_box:
        half_box = parse_pair(args.half_box, "half-box")

    files = collect_images(args.photos)
    if not files:
        sys.exit("입력에서 이미지 파일(.jpg/.jpeg/.png/.webp)을 찾지 못했습니다.")

    os.makedirs(args.out, exist_ok=True)
    models = build_models(
        files,
        anchor=anchor,
        half_box=half_box,
        mask_path=args.mask,
        color=args.color,
        refine=args.refine,
        min_photos=args.min_photos,
    )
    for w, m in models.items():
        out_path = os.path.join(args.out, f"wm_model_w{w}.npz")
        save(m, out_path)
        a = alpha_2d(m)[m["support"]]
        active = a[a > 0.05]
        med = float(np.median(active)) if len(active) else 0.0
        print(
            f"모델 저장: {out_path}  (사진 {int(m['n'])}장 사용, "
            f"투명도 최대 {float(a.max()):.2f} / 로고 부분 중앙값 {med:.2f})"
        )


if __name__ == "__main__":
    main()
