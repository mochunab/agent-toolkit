#!/usr/bin/env python3
"""OpenCV visual QA CLI for 3D modeling: ref silhouette IoU, sheet split, and before/after diff heatmaps."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

try:
    import cv2
    import numpy as np
    import PIL  # noqa: F401
except ModuleNotFoundError as exc:
    # Optional: QA3D_PYTHON points at an interpreter that already has the packages.
    fallback = os.environ.pop("QA3D_PYTHON", "")
    if fallback and Path(fallback).expanduser().exists():
        python = str(Path(fallback).expanduser())
        os.execv(python, [python, *sys.argv])
    sys.exit(
        f"필요한 패키지가 없습니다 (missing: {exc.name})\n"
        "  python3 -m pip install opencv-python numpy pillow\n"
        "다른 파이썬에 이미 설치했다면 QA3D_PYTHON=/path/to/python 을 지정하세요."
    )

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vision import (  # noqa: E402
    IMG_EXTS,
    band_width_diffs,
    extract_silhouette,
    imread_unicode,
    imwrite_unicode,
    iou_score,
    label_tile,
    make_ref_overlay,
    mask_bbox,
    normalized_shape_iou,
    stack_rows,
    to_bgr_and_alpha,
    tr,
    worst_region_crop,
)


def analyze_ref_pair(
    ref_img: np.ndarray,
    ren_img: np.ndarray,
    bg_thresh: float = 28.0,
    keep_main: bool = False,
) -> tuple[dict, np.ndarray]:
    """Compare one ref image and one 3D render; return metrics dict and 4-panel row BGR."""
    ref_bgr, _ = to_bgr_and_alpha(ref_img)
    ren_bgr, _ = to_bgr_and_alpha(ren_img)
    if ren_bgr.shape[:2] != ref_bgr.shape[:2]:
        ren_img = cv2.resize(ren_img, (ref_bgr.shape[1], ref_bgr.shape[0]), interpolation=cv2.INTER_AREA)
        ren_bgr, _ = to_bgr_and_alpha(ren_img)

    m_ref = extract_silhouette(ref_img, bg_thresh=bg_thresh, keep_main=keep_main)
    m_ren = extract_silhouette(ren_img, bg_thresh=bg_thresh, keep_main=keep_main)

    aiou = iou_score(m_ref, m_ren) * 100.0
    siou = normalized_shape_iou(m_ref, m_ren) * 100.0
    b_ref, b_ren = mask_bbox(m_ref), mask_bbox(m_ren)
    hw_ref = ((b_ref[3] - b_ref[1]) / max(1, b_ref[2] - b_ref[0])) if b_ref else 0.0
    hw_ren = ((b_ren[3] - b_ren[1]) / max(1, b_ren[2] - b_ren[0])) if b_ren else 0.0
    hw_diff = ((hw_ren - hw_ref) / hw_ref * 100.0) if hw_ref > 1e-4 else 0.0
    bands = band_width_diffs(m_ref, m_ren)

    overlay, err = make_ref_overlay(ref_bgr, m_ref, m_ren)
    tile_h = min(460, ref_bgr.shape[0])
    tile_w = max(180, int(round(tile_h * ref_bgr.shape[1] / max(1, ref_bgr.shape[0]))))
    sz = (tile_w, tile_h)

    zoom = worst_region_crop(overlay, err, sz)
    p1 = label_tile(cv2.resize(ref_bgr, sz, interpolation=cv2.INTER_AREA), tr("기준 (Ref)", "Reference"))
    p2 = label_tile(cv2.resize(ren_bgr, sz, interpolation=cv2.INTER_AREA), tr("3D 렌더", "3D render"))
    p3 = label_tile(
        cv2.resize(overlay, sz, interpolation=cv2.INTER_AREA),
        tr(f"겹침 IoU {aiou:.1f}% (형태 {siou:.1f}%)", f"IoU {aiou:.1f}% (shape {siou:.1f}%)"),
    )
    p4 = label_tile(zoom, tr(f"최대오차 확대 | H/W {hw_diff:+.1f}%", f"Worst area | H/W {hw_diff:+.1f}%"))
    sep = np.full((tile_h, 4, 3), 20, dtype=np.uint8)
    row = np.hstack([p1, sep, p2, sep, p3, sep, p4])

    metrics = {
        "aligned_iou": aiou,
        "shape_iou": siou,
        "hw_ref": hw_ref,
        "hw_ren": hw_ren,
        "hw_diff_pct": hw_diff,
        "bands": bands,
    }
    return metrics, row


def cmd_ref(args: argparse.Namespace) -> int:
    ref_img = imread_unicode(Path(args.ref))
    ren_img = imread_unicode(Path(args.render))
    m, row = analyze_ref_pair(ref_img, ren_img, bg_thresh=args.bg_thresh, keep_main=args.keep_main)
    imwrite_unicode(Path(args.out), row)
    bstr = " · ".join(f"{k} {v:+.1f}%" for k, v in m["bands"])
    print(
        f"[ref] aligned_IoU={m['aligned_iou']:.1f}%  shape_IoU={m['shape_iou']:.1f}%  "
        f"H/W={m['hw_ref']:.2f}->{m['hw_ren']:.2f} ({m['hw_diff_pct']:+.1f}%)  폭차이({bstr})"
    )
    print(f"saved: {args.out}")
    return 0


def cmd_sheet(args: argparse.Namespace) -> int:
    img = imread_unicode(Path(args.sheet))
    h, w = img.shape[:2]
    pairs: list[tuple[str, np.ndarray, np.ndarray]] = []
    if args.layout == "top-bottom":
        half_h = h // 2
        cols = args.cols if args.cols > 0 else max(1, int(round(w / max(1, half_h * 0.6))))
        cw = w // cols
        for i in range(cols):
            x0, x1 = i * cw, (i + 1) * cw if i < cols - 1 else w
            pairs.append((f"각도{i + 1}", img[:half_h, x0:x1], img[half_h : half_h * 2, x0:x1]))
    else:
        half_w = w // 2
        pairs.append(("각도1", img[:, :half_w], img[:, half_w : half_w * 2]))

    rows = []
    for name, a, b in pairs:
        m, r = analyze_ref_pair(a, b, bg_thresh=args.bg_thresh, keep_main=args.keep_main)
        bstr = " · ".join(f"{k} {v:+.1f}%" for k, v in m["bands"])
        print(
            f"[{name}] aligned_IoU={m['aligned_iou']:.1f}%  shape_IoU={m['shape_iou']:.1f}%  "
            f"H/W={m['hw_ref']:.2f}->{m['hw_ren']:.2f} ({m['hw_diff_pct']:+.1f}%)  폭차이({bstr})"
        )
        rows.append(r)

    imwrite_unicode(Path(args.out), stack_rows(rows))
    print(f"saved: {args.out}")
    return 0


def analyze_diff_pair(
    name: str,
    old_bgr: np.ndarray,
    new_bgr: np.ndarray,
    thresh: int = 4,
    ignore_top: int = 0,
) -> tuple[dict, np.ndarray]:
    if new_bgr.shape[:2] != old_bgr.shape[:2]:
        new_bgr = cv2.resize(new_bgr, (old_bgr.shape[1], old_bgr.shape[0]), interpolation=cv2.INTER_AREA)

    diff_max = cv2.absdiff(old_bgr, new_bgr).max(axis=2)
    if ignore_top > 0:
        diff_max[:ignore_top, :] = 0
    changed_mask = diff_max > thresh
    changed_pct = float(changed_mask.mean() * 100.0)
    max_val = int(diff_max.max())
    mean_val = float(diff_max.mean())

    changed_vals = diff_max[changed_mask]
    cap = float(np.percentile(changed_vals, 98)) if len(changed_vals) > 20 else float(max_val)
    scale = 255.0 / max(12.0, cap)
    amp = np.clip(diff_max.astype(np.float32) * scale, 0, 255).astype(np.uint8)
    heat = cv2.applyColorMap(amp, cv2.COLORMAP_TURBO)
    gray3 = cv2.cvtColor((cv2.cvtColor(new_bgr, cv2.COLOR_BGR2GRAY) * 0.45).astype(np.uint8), cv2.COLOR_GRAY2BGR)
    alpha_w = np.clip(amp.astype(np.float32) / 255.0 * 0.88, 0.0, 0.88)[:, :, None]
    blend = (gray3 * (1.0 - alpha_w) + heat * alpha_w).astype(np.uint8)

    tile_h = min(400, old_bgr.shape[0])
    tile_w = max(180, int(round(tile_h * old_bgr.shape[1] / max(1, old_bgr.shape[0]))))
    sz = (tile_w, tile_h)

    zoom = worst_region_crop(blend, diff_max, sz)
    p1 = label_tile(cv2.resize(old_bgr, sz, interpolation=cv2.INTER_AREA), tr(f"{name} 전", f"{name} before"))
    p2 = label_tile(cv2.resize(new_bgr, sz, interpolation=cv2.INTER_AREA), tr(f"{name} 후", f"{name} after"))
    p3 = label_tile(
        cv2.resize(blend, sz, interpolation=cv2.INTER_AREA),
        tr(f"차이 {changed_pct:.2f}% (max {max_val})", f"diff {changed_pct:.2f}% (max {max_val})"),
    )
    p4 = label_tile(zoom, tr("최대변화 확대", "Worst change"))
    sep = np.full((tile_h, 4, 3), 20, dtype=np.uint8)
    row = np.hstack([p1, sep, p2, sep, p3, sep, p4])
    return {"name": name, "changed_pct": changed_pct, "max_diff": max_val, "mean_diff": mean_val}, row


def cmd_diff(args: argparse.Namespace) -> int:
    p_old = Path(args.old)
    allow = {s.strip() for s in args.allow.split(",") if s.strip()} if args.allow else set()

    pairs: list[tuple[str, np.ndarray, np.ndarray]] = []
    if args.pairs > 0:
        img, _ = to_bgr_and_alpha(imread_unicode(p_old))
        h, w = img.shape[:2]
        tw, pad = w // (args.pairs * 2), 6
        for i in range(args.pairs):
            a = img[pad : h - pad, (2 * i) * tw + pad : (2 * i + 1) * tw - pad]
            b = img[pad : h - pad, (2 * i + 1) * tw + pad : (2 * i + 2) * tw - pad]
            pairs.append((f"쌍{i + 1}", a, b))
    else:
        if not args.new:
            raise SystemExit("diff 모드에는 <new> 경로 또는 --pairs N 이 필요합니다.")
        p_new = Path(args.new)
        if p_old.is_dir() and p_new.is_dir():
            old_files = {p.stem: p for p in sorted(p_old.iterdir()) if p.suffix.lower() in IMG_EXTS}
            for p in sorted(p_new.iterdir()):
                if p.suffix.lower() in IMG_EXTS and p.stem in old_files:
                    a, _ = to_bgr_and_alpha(imread_unicode(old_files[p.stem]))
                    b, _ = to_bgr_and_alpha(imread_unicode(p))
                    pairs.append((p.stem, a, b))
            unmatched = sorted(set(old_files) ^ {p.stem for p in p_new.iterdir() if p.suffix.lower() in IMG_EXTS})
            if unmatched:
                print(f"NOTE 한쪽 폴더에만 있어 비교하지 못한 뷰: {', '.join(unmatched)}")
        else:
            a, _ = to_bgr_and_alpha(imread_unicode(p_old))
            b, _ = to_bgr_and_alpha(imread_unicode(p_new))
            pairs.append((p_new.stem, a, b))

    if not pairs:
        raise SystemExit("비교할 이미지 쌍이 없습니다.")

    results: list[tuple[dict, np.ndarray, bool]] = []
    regressions = []
    ignore_top = args.ignore_top if args.ignore_top >= 0 else (44 if args.pairs > 0 else 0)
    for name, a, b in pairs:
        m, row = analyze_diff_pair(name, a, b, thresh=args.thresh, ignore_top=ignore_top)
        is_reg = bool(allow and name not in allow and m["changed_pct"] >= args.warn_pct)
        if is_reg:
            regressions.append(m)
            cv2.rectangle(row, (0, 0), (row.shape[1] - 1, row.shape[0] - 1), (40, 40, 240), 4)
        results.append((m, row, is_reg))

    results.sort(key=lambda x: (not x[2], -x[0]["changed_pct"]))
    for m, _, is_reg in results:
        tag = " [REGRESSION]" if is_reg else ""
        print(f"[{m['name']}]{tag} changed(>{args.thresh})={m['changed_pct']:.2f}%  max={m['max_diff']}  mean={m['mean_diff']:.2f}")

    shown = [r for _, r, _ in results[: args.max_views]]
    imwrite_unicode(Path(args.out), stack_rows(shown))
    print(f"saved: {args.out} (top {len(shown)}/{len(results)} views)")
    if regressions:
        names = ", ".join(f"{r['name']}({r['changed_pct']:.2f}%)" for r in regressions)
        print(f"WARNING 비대상 부위 변화 감지: {names}")
        return 2
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="OpenCV 3D visual QA (silhouette IoU & diff heatmap)")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_ref = sub.add_parser("ref", help="Compare one reference image against one 3D render")
    p_ref.add_argument("ref")
    p_ref.add_argument("render")
    p_ref.add_argument("-o", "--out", required=True)
    p_ref.add_argument("--bg-thresh", type=float, default=28.0)
    p_ref.add_argument("--keep-main", action="store_true")
    p_ref.set_defaults(func=cmd_ref)

    p_sh = sub.add_parser("sheet", help="Split and measure an already-stacked comparison sheet")
    p_sh.add_argument("sheet")
    p_sh.add_argument("-o", "--out", required=True)
    p_sh.add_argument("--layout", choices=("top-bottom", "left-right"), default="top-bottom")
    p_sh.add_argument("--cols", type=int, default=0, help="Columns for top-bottom layout (0=auto)")
    p_sh.add_argument("--bg-thresh", type=float, default=28.0)
    p_sh.add_argument("--keep-main", action="store_true")
    p_sh.set_defaults(func=cmd_sheet)

    p_df = sub.add_parser("diff", help="Compute before/after pixel diff heatmap and regression alerts")
    p_df.add_argument("old", help="Old image, old folder, or stitched before/after sheet (with --pairs)")
    p_df.add_argument("new", nargs="?", help="New image or new folder")
    p_df.add_argument("-o", "--out", required=True)
    p_df.add_argument("--thresh", type=int, default=4, help="Per-pixel max-channel diff threshold (0..255)")
    p_df.add_argument("--allow", default="", help="Comma-separated view names expected to change")
    p_df.add_argument("--warn-pct", type=float, default=0.3, help="Changed %% threshold to flag non-allowed views")
    p_df.add_argument("--max-views", type=int, default=6, help="Max views to render into diagnostic sheet")
    p_df.add_argument("--pairs", type=int, default=0, help="Split a single stitched sheet into N (old,new) pairs")
    p_df.add_argument("--ignore-top", type=int, default=-1, help="Ignore top N px (auto 44px when --pairs>0)")
    p_df.set_defaults(func=cmd_diff)
    return p


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    args = build_parser().parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
