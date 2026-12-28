"""학습용 사진 선별 — 기존 모델과 같은 워터마크가 포함된 사진만 골라 목록을 만든다.

사용:
    python screen.py <사진 폴더> [--models 모델 폴더] [--min-size 400] [--threshold 0.06]

출력:
    <사진 폴더>/선별.csv      (사진별 크기·형식·로고 일치도)
    <사진 폴더>/선별_목록.txt (기준 이상 일치하는 사진 경로)
"""
import argparse
import collections
import glob
import os
import sys

from PIL import Image

import estimate_template as et
import remove_watermark as rw

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", help="후보 사진이 들어 있는 폴더")
    ap.add_argument("--models", default=HERE, help="wm_model_w*.npz 가 있는 폴더 (기본: 스크립트 폴더)")
    ap.add_argument("--min-size", type=int, default=400, help="최소 짧은 변 길이 px (기본: 400)")
    ap.add_argument("--threshold", type=float, default=rw.DETECT_MIN, help=f"선별 일치도 하한 (기본: {rw.DETECT_MIN})")
    args = ap.parse_args()

    models = rw.load_models(args.models)
    ref_model = next(iter(models.values()))
    files = sorted(f for f in glob.glob(os.path.join(args.folder, "*")) if f.lower().endswith(et.IMAGE_EXT))
    if not files:
        sys.exit(f"폴더에서 이미지 파일을 찾지 못했습니다: {args.folder}")

    rows, keep = [], []
    for f in files:
        im = Image.open(f)
        w, h = im.size
        info = {"사진": os.path.basename(f), "크기": f"{w}x{h}", "형식": im.format or "", "일치도": ""}
        b = et.model_box(w, h, ref_model)
        if min(w, h) >= args.min_size and b is not None:
            img = et.load_rgb(f)
            x0, y0, x1, y1 = b
            crop = img[y0:y1, x0:x1]
            model = models[w] if w in models else rw.fit_model(crop, models, w)[0]
            score = rw.logo_score(crop, model)
            info["일치도"] = score
            if score >= args.threshold:
                keep.append(f)
        rows.append(info)
        score_str = "" if info["일치도"] == "" else f"{info['일치도']:.2f}"
        print(f"{info['사진']:24s} {info['크기']:10s} 일치도 {score_str}", flush=True)

    rw.write_table(rows, os.path.join(args.folder, "선별.csv"), ["사진", "크기", "형식", "일치도"])
    with open(os.path.join(args.folder, "선별_목록.txt"), "w", encoding="utf-8") as fp:
        fp.write("\n".join(keep) + ("\n" if keep else ""))

    widths = collections.Counter(Image.open(f).size[0] for f in keep)
    print(f"\n선별 결과: {len(keep)} / {len(rows)}장 (너비별 {dict(widths)})")


if __name__ == "__main__":
    main()
