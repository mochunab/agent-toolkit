"""Second face pass: trace the ear from refs/face/front_bare.jpg and thin the lashes. Writes ear_job.json."""
import json, pathlib
H = pathlib.Path(__file__).parent
f = json.loads((H / "Fit.json").read_text())
f["parameters"].update(lashT25=.16, lashT50=.14, lashT75=.135, lashH25=.06, lashH50=.06, lashH75=.06)
paths = [
    [[703, 520], [712, 492], [720, 472], [725, 463]],
    [[725, 463], [733, 458], [740, 458], [747, 463]],
    [[747, 463], [753, 475], [756, 495], [755, 510], [750, 525]],
    [[750, 525], [735, 550], [715, 575], [700, 590]],
    [[700, 590], [690, 596], [680, 596]],
    [[680, 596], [688, 570], [696, 545], [703, 520]],
]
job = {"format": "face-lines/v1", "frame": {"left": [327, 489], "right": [709, 489]}, "palette": f["palette"],
       "parameters": f["parameters"], "earPaths": paths}
(H / "ear_job.json").write_text(json.dumps(job, indent=1))
