"""반투명 워터마크(로고) 제거 — 로고 자리를 생성형 AI로 다시 그리지 않고, 알파 합성식을 역산해 걷어낸다.

원리: 찍힌 색 I = (1 - α)·J + α·W. 픽셀별 투명도(α)와 로고 색 성분(α·W)을 알면
      J = (I - α·W) / (1 - α) 로 로고 아래 원래 그림을 복원한다.

사용:
    python remove_watermark.py <사진 파일 또는 폴더> <출력 폴더> [--models 모델 폴더] [--jpeg] [--no-cleanup]

- 모델(wm_model_w<너비>.npz)은 estimate_template.py 로 만든다. 같은 너비 모델이 있으면 바로 쓰고,
  없으면 가까운 너비 모델을 늘리거나 줄인 뒤 사진마다 크기·위치·선명도를 소수점 단위로 맞춘다.
- 걷어낸 뒤 로고 테두리에 남는 옅은 압축 흔적은 무늬가 적은 영역에 한해 경계 보존 매끈화로 정리한다.
- 출력 폴더에 판정표.csv 를 남긴다 — 워터마크 없음 / 복원 / 확인 필요 / 건너뜀.
"""
import argparse
import csv
import glob
import os
import sys

import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation, gaussian_filter, sobel
from scipy.optimize import minimize

import estimate_template as et

HERE = os.path.dirname(os.path.abspath(__file__))
DETECT_MIN = 0.06  # 로고 일치도가 이보다 낮으면 워터마크 없는 사진으로 판정
RESIDUE_MAX = 0.10  # 제거 후 일치도가 이보다 높으면 「확인 필요」
CONSIST_MAX = 12.0  # 재합성 원본 일치 오차(밝기 단위, 상위 1%) 상한
CLEAN_LAMBDA = 5.0  # 테두리 잔상 정리 세기 (밝기 단위)
TEX_FLAT, TEX_BUSY = 1.5, 4.0  # 잔무늬 세기 구간: 이하이면 정리 적용, 이상이면 원본 질감 유지


def collect(path):
    if os.path.isdir(path):
        return sorted(os.path.join(path, f) for f in os.listdir(path) if f.lower().endswith(et.IMAGE_EXT))
    return [path]


def load_models(folder):
    models = {}
    for p in glob.glob(os.path.join(folder, "wm_model_w*.npz")):
        m = et.load(p)
        models[int(m["width"])] = m
    if not models:
        sys.exit(f"모델 파일(wm_model_w*.npz)이 없음: {folder}")
    return models


def highpass(a, s=2.0):
    return a - gaussian_filter(a, s)


def logo_score(crop, model):
    """영역 안에 모델 로고 모양이 얼마나 보이는지 측정한다 (0 = 안 보임, 1 = 뚜렷)."""
    om = model["support"]
    if model["beta"].ndim == 3 and crop.ndim == 3:
        alpha = 1.0 - model["beta"]
        bg = np.stack([gaussian_filter(crop[..., ch], 4) for ch in range(3)], axis=2)
        expect = model["C"] - alpha * bg
        a = np.concatenate([highpass(crop[..., ch])[om] for ch in range(3)])
        b = np.concatenate([highpass(expect[..., ch])[om] for ch in range(3)])
    else:
        lum = crop @ et.RGB2Y if crop.ndim == 3 else crop
        alpha = et.alpha_2d(model)
        expect = et.c_lum(model) - alpha * gaussian_filter(lum, 4)
        a, b = highpass(lum)[om], highpass(expect)[om]
    a, b = a - a.mean(), b - b.mean()
    return float((a * b).sum() / (np.sqrt((a * a).sum() * (b * b).sum()) + 1e-9))


def _warp_2d(arr, m, size, blur, sharp):
    src = gaussian_filter(arr, blur) if blur > 0 else arr
    out = cv2.warpAffine(src.astype(np.float32), m, size, flags=cv2.INTER_LINEAR)
    if sharp:
        out = out + sharp * (out - gaussian_filter(out, 0.8))
    return out


def warp_model(model, w, s, dx, dy, sharp=0.0):
    """다른 너비 모델을 너비 w 사진용으로 변환한다 (크기 s배, 중심 기준 dx·dy px 이동, 선명도 sharp)."""
    anchor, half_box = et.model_anchor_halfbox(model)
    src_h, src_w = model["support"].shape
    bw, bh = 2 * round(half_box[0] * w), 2 * round(half_box[1] * w)
    m = np.array([[s, 0.0, bw / 2.0 - s * src_w / 2.0 + dx], [0.0, s, bh / 2.0 - s * src_h / 2.0 + dy]], dtype=np.float64)
    blur = 0.6 * np.sqrt(max(1.0 / s**2 - 1.0, 0.0))

    if model["beta"].ndim == 3:
        alphas = [np.clip(_warp_2d(1.0 - model["beta"][..., ch], m, (bw, bh), blur, sharp), 0.0, et.MAX_ALPHA) for ch in range(3)]
        beta_out = 1.0 - np.stack(alphas, axis=2)
        cs = [np.clip(_warp_2d(model["C"][..., ch], m, (bw, bh), blur, sharp), 0.0, 255.0) for ch in range(3)]
        c_out = np.stack(cs, axis=2)
    else:
        alpha = np.clip(_warp_2d(1.0 - model["beta"], m, (bw, bh), blur, sharp), 0.0, et.MAX_ALPHA)
        beta_out = 1.0 - alpha
        c_ch = np.clip(_warp_2d(model["C"][..., 0], m, (bw, bh), blur, sharp), 0.0, 255.0)
        c_out = np.repeat(c_ch[..., None], 3, axis=2)

    sup = cv2.warpAffine(model["support"].astype(np.float32), m, (bw, bh), flags=cv2.INTER_LINEAR) > 0.01
    return {
        "beta": beta_out,
        "C": c_out,
        "support": sup,
        "anchor": np.array(anchor, dtype=np.float64),
        "half_box": np.array(half_box, dtype=np.float64),
    }


def residual_energy(crop, model):
    om = model["support"]
    if model["beta"].ndim == 3 and crop.ndim == 3:
        j = (crop - model["C"]) / model["beta"]
        return float(np.mean([highpass(j[..., ch], 1.5)[om] ** 2 for ch in range(3)]))
    lum = crop @ et.RGB2Y if crop.ndim == 3 else crop
    beta_l = 1.0 - et.alpha_2d(model)
    j = (lum - et.c_lum(model)) / beta_l
    return float((highpass(j, 1.5)[om] ** 2).mean())


def fit_model(crop, models, w):
    """너비가 다른 사진에 가장 잘 맞는 모델을 찾아 크기·위치·선명도를 소수점 단위로 최적화한다."""
    best = None
    for base in models.values():
        s0 = w / float(base["width"])
        for k in np.arange(0.99, 1.0101, 0.005):
            for dx in range(-2, 3):
                for dy in range(-2, 3):
                    p = (s0 * k, float(dx), float(dy), 0.0)
                    e = residual_energy(crop, warp_model(base, w, *p))
                    if best is None or e < best[0]:
                        best = (e, base, p)
    _, base, p = best
    energy = lambda q: residual_energy(crop, warp_model(base, w, *q))
    simplex = [
        p,
        (p[0] * 1.002, p[1], p[2], p[3]),
        (p[0], p[1] + 0.5, p[2], p[3]),
        (p[0], p[1], p[2] + 0.5, p[3]),
        (p[0], p[1], p[2], 0.3),
    ]
    res = minimize(energy, p, method="Nelder-Mead", options={"xatol": 0.02, "fatol": 1e-3, "initial_simplex": simplex})
    return warp_model(base, w, *res.x), int(base["width"]), res.x


def remove(img, model):
    h, w = img.shape[:2]
    x0, y0, x1, y1 = et.model_box(w, h, model)
    out = img.copy()
    out[y0:y1, x0:x1] = (img[y0:y1, x0:x1] - model["C"]) / et.beta_3d(model)
    return np.clip(out, 0.0, 255.0)


def cleanup(out, model):
    """로고 테두리 띠에서 무늬가 적은 평탄 영역의 압축 흔적만 경계 보존 매끈화로 완화한다."""
    h, w = out.shape[:2]
    x0, y0, x1, y1 = et.model_box(w, h, model)
    rgb = out[y0:y1, x0:x1]
    y = rgb @ et.RGB2Y
    a = et.alpha_2d(model).astype(float)
    band = binary_dilation(np.hypot(sobel(a, 0), sobel(a, 1)) / 8.0 > 0.03, iterations=2) & model["support"]
    tex = gaussian_filter(np.abs(highpass(y, 1.5)) * ~band, 4) / np.maximum(gaussian_filter((~band).astype(float), 4), 1e-3)
    wgt = gaussian_filter(band.astype(float), 1) * np.clip((TEX_BUSY - tex) / (TEX_BUSY - TEX_FLAT), 0.0, 1.0)
    res = out.copy()
    res[y0:y1, x0:x1] = np.clip(rgb + (wgt * (et.tv_denoise(y, CLEAN_LAMBDA) - y))[..., None], 0.0, 255.0)
    return res


def consistency(orig, out, model):
    """결과에 워터마크를 다시 얹었을 때 원본과의 차이 (밝기 단위, 로고 영역 상위 1%)."""
    h, w = orig.shape[:2]
    x0, y0, x1, y1 = et.model_box(w, h, model)
    again = out[y0:y1, x0:x1] * et.beta_3d(model) + model["C"]
    return float(np.percentile(np.abs(again - orig[y0:y1, x0:x1]).max(2)[model["support"]], 99))


def process(path, models, do_cleanup=True):
    """단일 사진 처리. 반환: (결과 이미지, 판정표 행 dict, 적용된 모델)."""
    img = et.load_rgb(path)
    h, w = img.shape[:2]
    ref_model = models[w] if w in models else next(iter(models.values()))
    b = et.model_box(w, h, ref_model)
    if b is None:
        return (
            img,
            {"판정": "건너뜀", "일치도_전": 0.0, "일치도_후": "", "원본_일치_오차": "", "비고": "사진 크기가 탐색 영역보다 작음"},
            None,
        )
    x0, y0, x1, y1 = b
    crop = img[y0:y1, x0:x1]
    note = ""
    if w in models:
        model = models[w]
    else:
        model, bw, (s, dx, dy, sharp) = fit_model(crop, models, w)
        note = f"너비 {bw} 모델 변환 적용 (비례 {s * bw / w:.4f}배, x {dx:+.2f}px, y {dy:+.2f}px, 선명도 {sharp:+.2f})"
    before = logo_score(crop, model)
    if before < DETECT_MIN:
        return img, {"판정": "워터마크 없음", "일치도_전": before, "일치도_후": "", "원본_일치_오차": "", "비고": note}, model
    out = remove(img, model)
    if do_cleanup:
        out = cleanup(out, model)
    return out, judge(img, out, model, before, note), model


def judge(img, out, model, before, note=""):
    h, w = img.shape[:2]
    x0, y0, x1, y1 = et.model_box(w, h, model)
    after = abs(logo_score(out[y0:y1, x0:x1], model))
    gap = consistency(img, out, model)
    label = "확인 필요" if after > RESIDUE_MAX or gap > CONSIST_MAX else "복원"
    return {"판정": label, "일치도_전": before, "일치도_후": after, "원본_일치_오차": gap, "비고": note}


def write_table(rows, path, keys):
    with open(path, "w", encoding="utf-8-sig", newline="") as fp:
        w = csv.writer(fp)
        w.writerow(keys)
        for r in rows:
            w.writerow([f"{r.get(k, ''):.3f}" if isinstance(r.get(k), float) else r.get(k, "") for k in keys])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src", help="워터마크를 제거할 사진 파일 또는 폴더")
    ap.add_argument("out", help="결과 사진과 판정표.csv 를 저장할 폴더")
    ap.add_argument("--models", default=HERE, help="wm_model_w*.npz 가 있는 폴더 (기본: 스크립트 폴더)")
    ap.add_argument("--jpeg", action="store_true", help="결과를 JPEG(품질 95)로 저장 (기본: PNG)")
    ap.add_argument("--no-cleanup", action="store_true", help="테두리 잔상 매끈화를 생략하고 순수 역산 결과만 저장")
    args = ap.parse_args()

    models = load_models(args.models)
    files = collect(args.src)
    if not files:
        sys.exit(f"입력에서 이미지 파일을 찾지 못했습니다: {args.src}")

    os.makedirs(args.out, exist_ok=True)
    rows = []
    for f in files:
        out, row, _ = process(f, models, do_cleanup=not args.no_cleanup)
        base = os.path.splitext(os.path.basename(f))[0]
        dst = os.path.join(args.out, base + (".jpg" if args.jpeg else ".png"))
        Image.fromarray(np.round(out).astype("uint8")).save(dst, **({"quality": 95} if args.jpeg else {}))
        rows.append({"사진": os.path.basename(f), **row})
        after_str = f" → {row['일치도_후']:.2f}" if row["일치도_후"] != "" else ""
        note_str = f"  ({row['비고']})" if row["비고"] else ""
        print(f"{row['판정']:8s} {os.path.basename(f)}  일치도 {row['일치도_전']:.2f}{after_str}{note_str}")

    write_table(rows, os.path.join(args.out, "판정표.csv"), ["사진", "판정", "일치도_전", "일치도_후", "원본_일치_오차", "비고"])


if __name__ == "__main__":
    main()
