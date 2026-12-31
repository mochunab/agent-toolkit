"""Image I/O, silhouette extraction, IoU/ratio metrics, and overlay helpers for 3d-qa."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

IMG_EXTS = {".png", ".jpg", ".jpeg", ".webp"}


# Fonts with Korean glyphs. Without one, labels switch to English (see tr()).
KOREAN_FONTS = (
    "/System/Library/Fonts/AppleSDGothicNeo.ttc",
    "C:/Windows/Fonts/malgun.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
)


@lru_cache(maxsize=1)
def korean_font_path() -> str | None:
    for path in (os.environ.get("QA3D_FONT", ""), *KOREAN_FONTS):
        if path and Path(path).is_file():
            try:
                ImageFont.truetype(path, 14)
                return path
            except OSError:
                continue
    return None


def tr(ko: str, en: str) -> str:
    """Korean label when a Korean font exists, otherwise English."""
    return ko if korean_font_path() else en


def load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    path = korean_font_path()
    if path:
        return ImageFont.truetype(path, size)
    try:
        return ImageFont.load_default(size)  # Pillow 10.1+
    except TypeError:
        return ImageFont.load_default()


def imread_unicode(path: Path, flags: int = cv2.IMREAD_UNCHANGED) -> np.ndarray:
    buf = np.fromfile(str(path), dtype=np.uint8)
    img = cv2.imdecode(buf, flags)
    if img is None:
        raise SystemExit(f"이미지를 읽지 못했습니다: {path}")
    return img


def imwrite_unicode(path: Path, bgr: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    ext = path.suffix.lower() or ".png"
    ok, enc = cv2.imencode(ext, bgr)
    if not ok:
        raise SystemExit(f"이미지 저장 실패: {path}")
    enc.tofile(str(path))


def to_bgr_and_alpha(img: np.ndarray) -> tuple[np.ndarray, np.ndarray | None]:
    if img.ndim == 2:
        return cv2.cvtColor(img, cv2.COLOR_GRAY2BGR), None
    if img.shape[2] == 4:
        return img[:, :, :3].copy(), img[:, :, 3].copy()
    return img[:, :, :3].copy(), None


def extract_silhouette(img: np.ndarray, bg_thresh: float = 28.0, keep_main: bool = False) -> np.ndarray:
    """Return boolean foreground mask using alpha channel or border Lab flood-fill."""
    bgr, alpha = to_bgr_and_alpha(img)
    h, w = bgr.shape[:2]

    if alpha is not None and np.any(alpha < 245):
        mask = alpha >= 128
    else:
        lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
        th, cw = max(4, h // 30), max(4, w // 12)
        top_strip = lab[:th, :, :].reshape(-1, 3)
        corners = np.concatenate(
            [lab[: th * 2, :cw, :].reshape(-1, 3), lab[: th * 2, -cw:, :].reshape(-1, 3)],
            axis=0,
        )
        bg_med = np.median(np.concatenate([top_strip, corners], axis=0), axis=0)

        diff = lab - bg_med
        chroma_d = np.hypot(diff[:, :, 1], diff[:, :, 2])
        luma_d = np.abs(diff[:, :, 0])
        dist = np.where(
            (chroma_d < 7.0) & (luma_d < 45.0),
            luma_d * 0.65 + chroma_d * 1.4,
            np.hypot(luma_d * 0.9, chroma_d * 1.4),
        )

        td = top_strip - bg_med
        top_dist = np.hypot(np.abs(td[:, 0]) * 0.9, np.hypot(td[:, 1], td[:, 2]) * 1.4)
        med_d = float(np.median(top_dist))
        mad = float(np.median(np.abs(top_dist - med_d)))
        thr = min(bg_thresh + 12.0, max(bg_thresh, med_d + 5.0 * mad))
        wall = (dist > thr).astype(np.uint8)

        flood = np.zeros((h + 2, w + 2), dtype=np.uint8)
        bg_seed = (wall == 0).astype(np.uint8)
        for x in range(w):
            if bg_seed[0, x] and flood[1, x + 1] == 0:
                cv2.floodFill(bg_seed, flood, (x, 0), 2)
            if bg_seed[h - 1, x] and flood[h, x + 1] == 0:
                cv2.floodFill(bg_seed, flood, (x, h - 1), 2)
        for y in range(h):
            if bg_seed[y, 0] and flood[y + 1, 1] == 0:
                cv2.floodFill(bg_seed, flood, (0, y), 2)
            if bg_seed[y, w - 1] and flood[y + 1, w] == 0:
                cv2.floodFill(bg_seed, flood, (w - 1, y), 2)
        mask = bg_seed != 2

    u8 = mask.astype(np.uint8) * 255
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    u8 = cv2.morphologyEx(u8, cv2.MORPH_CLOSE, k, iterations=1)
    u8 = cv2.morphologyEx(u8, cv2.MORPH_OPEN, k, iterations=1)

    if keep_main:
        n_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(u8, connectivity=8)
        if n_labels > 1:
            cx0, cy0 = w * 0.5, h * 0.5
            best_lbl, best_score = 1, -1.0
            for lbl in range(1, n_labels):
                area = float(stats[lbl, cv2.CC_STAT_AREA])
                cx, cy = centroids[lbl]
                dist_norm = np.hypot((cx - cx0) / max(w, 1), (cy - cy0) / max(h, 1))
                score = area / (1.0 + 3.0 * dist_norm)
                if score > best_score:
                    best_lbl, best_score = lbl, score
            main_area = float(stats[best_lbl, cv2.CC_STAT_AREA])
            keep = np.zeros_like(u8)
            for lbl in range(1, n_labels):
                area = float(stats[lbl, cv2.CC_STAT_AREA])
                x, _, bw, _, _ = stats[lbl]
                touches_lr = (x == 0 or x + bw >= w) and bw < w * 0.22
                if lbl == best_lbl or (area >= main_area * 0.03 and not touches_lr):
                    keep[labels == lbl] = 255
            u8 = keep

    return u8 > 0


def mask_bbox(mask: np.ndarray) -> tuple[int, int, int, int] | None:
    ys, xs = np.where(mask)
    if len(xs) == 0:
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def iou_score(a: np.ndarray, b: np.ndarray) -> float:
    inter = int(np.logical_and(a, b).sum())
    union = int(np.logical_or(a, b).sum())
    return (inter / union) if union > 0 else 0.0


def normalized_shape_iou(ma: np.ndarray, mb: np.ndarray, size: int = 256) -> float:
    """Align both silhouettes by bounding-box center & height to measure pure shape IoU."""
    ba, bb = mask_bbox(ma), mask_bbox(mb)
    if ba is None or bb is None:
        return 0.0

    def norm_canvas(m: np.ndarray, b: tuple[int, int, int, int]) -> np.ndarray:
        x0, y0, x1, y1 = b
        crop = m[y0:y1, x0:x1].astype(np.uint8) * 255
        ch, cw = crop.shape
        scale = (size * 0.85) / max(ch, cw, 1)
        nw, nh = max(1, int(round(cw * scale))), max(1, int(round(ch * scale)))
        rs = cv2.resize(crop, (nw, nh), interpolation=cv2.INTER_NEAREST)
        canvas = np.zeros((size, size), dtype=np.uint8)
        ox, oy = (size - nw) // 2, (size - nh) // 2
        canvas[oy : oy + nh, ox : ox + nw] = rs
        return canvas > 0

    return iou_score(norm_canvas(ma, ba), norm_canvas(mb, bb))


def band_width_diffs(ma: np.ndarray, mb: np.ndarray) -> list[tuple[str, float]]:
    """Compare relative widths at top(head), mid(torso), bottom(legs) bands."""
    ba, bb = mask_bbox(ma), mask_bbox(mb)
    if ba is None or bb is None:
        return []
    out = []
    for name, lo, hi in (("상단", 0.10, 0.35), ("중단", 0.40, 0.65), ("하단", 0.70, 0.92)):
        def band_w(m: np.ndarray, b: tuple[int, int, int, int]) -> float:
            _, y0, _, y1 = b
            bh = max(1, y1 - y0)
            sl = m[y0 + int(bh * lo) : y0 + int(bh * hi), :]
            widths = [float(xs[-1] - xs[0]) for row in sl if len(xs := np.where(row)[0]) > 1]
            return (float(np.median(widths)) / bh) if widths else 0.0

        wa, wb = band_w(ma, ba), band_w(mb, bb)
        diff_pct = ((wb - wa) / wa * 100.0) if wa > 1e-4 else 0.0
        out.append((name, diff_pct))
    return out


def worst_region_crop(img: np.ndarray, err_map: np.ndarray, target_size: tuple[int, int]) -> np.ndarray:
    """Find densest error window via box filter and return zoomed crop."""
    h, w = err_map.shape[:2]
    win = max(24, min(h, w) // 4)
    blurred = cv2.boxFilter(err_map.astype(np.float32), -1, (win, win))
    _, max_val, _, max_loc = cv2.minMaxLoc(blurred)
    cx, cy = (max_loc[0], max_loc[1]) if max_val > 0 else (w // 2, h // 2)
    half = int(win * 0.8)
    x0, y0 = max(0, cx - half), max(0, cy - half)
    x1, y1 = min(w, x0 + half * 2), min(h, y0 + half * 2)
    x0, y0 = max(0, x1 - half * 2), max(0, y1 - half * 2)
    crop = img[y0:y1, x0:x1]
    return cv2.resize(crop, target_size, interpolation=cv2.INTER_NEAREST if crop.shape[0] < 80 else cv2.INTER_LINEAR)


def label_tile(bgr: np.ndarray, text: str, bg_color: tuple[int, int, int] = (28, 28, 32)) -> np.ndarray:
    pil = Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(pil)
    font = load_font(max(14, bgr.shape[1] // 22))
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.rectangle([0, 0, min(pil.width, tw + 16), th + 12], fill=bg_color)
    draw.text((8, 5), text, fill=(255, 255, 255), font=font)
    return cv2.cvtColor(np.asarray(pil), cv2.COLOR_RGB2BGR)


def stack_rows(rows: list[np.ndarray], gap: int = 6) -> np.ndarray:
    max_w = max(r.shape[1] for r in rows)
    padded = []
    for idx, r in enumerate(rows):
        if r.shape[1] < max_w:
            r = np.hstack([r, np.full((r.shape[0], max_w - r.shape[1], 3), 20, dtype=np.uint8)])
        padded.append(r)
        if idx < len(rows) - 1:
            padded.append(np.full((gap, max_w, 3), 15, dtype=np.uint8))
    return np.vstack(padded)


def make_ref_overlay(ref_bgr: np.ndarray, m_ref: np.ndarray, m_ren: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return overlay BGR (Green=match, Blue=ref-only, Red=3D-only) and binary error map."""
    gray = cv2.cvtColor(ref_bgr, cv2.COLOR_BGR2GRAY)
    base = cv2.cvtColor((gray * 0.35 + 25).astype(np.uint8), cv2.COLOR_GRAY2BGR)
    both = np.logical_and(m_ref, m_ren)
    ref_only = np.logical_and(m_ref, ~m_ren)
    ren_only = np.logical_and(~m_ref, m_ren)

    vis = base.copy()
    vis[both] = (vis[both] * 0.45 + np.array([70, 195, 90]) * 0.55).astype(np.uint8)
    vis[ref_only] = (vis[ref_only] * 0.2 + np.array([240, 130, 40]) * 0.8).astype(np.uint8)
    vis[ren_only] = (vis[ren_only] * 0.2 + np.array([55, 65, 245]) * 0.8).astype(np.uint8)

    c_ref, _ = cv2.findContours(m_ref.astype(np.uint8) * 255, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    c_ren, _ = cv2.findContours(m_ren.astype(np.uint8) * 255, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(vis, c_ref, -1, (255, 180, 60), 2)
    cv2.drawContours(vis, c_ren, -1, (70, 90, 255), 2)

    err = np.logical_or(ref_only, ren_only).astype(np.uint8) * 255
    return vis, err
