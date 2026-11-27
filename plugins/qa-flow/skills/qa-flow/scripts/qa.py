#!/usr/bin/env python3
"""qa.py — run folder, verdict log, summary and report for the qa-flow skill (AT / FV / RT).

Python 3.9+, standard library only.

  qa.py init    <run> --mode AT,FV,RT --env <name> [--shared] [--title "..."]
  qa.py check   <run>
  qa.py record  <run> <ID> <PASS|FAIL|PENDING|SKIP> [--grade G] [--note "..."] [--evidence PATH]...
                [--by script|agent|human] [--checked] [--issue URL] [--gate-off "reason"]
  qa.py summary <run> [--json]
  qa.py todo    <run>
  qa.py report  <run>

Verdicts are appended to <run>/results.jsonl; the last record per ID is the current verdict.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import difflib
import html
import json
import mimetypes
import re
import shutil
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
TPL = SKILL / 'assets' / 'templates'
MODES = ('AT', 'FV', 'RT')
# grade: (status, label, note required, goes to the "look again" list)
GRADES = {
    'measured': ('PASS', '실측 PASS', False, False),
    'substitute': ('PASS', '대체 근거 PASS', True, True),
    'partial': ('PENDING', '일부 확인', True, True),
    'proxy': ('PENDING', '갈음', True, True),
    'blocked': ('PENDING', '막힘', True, False),
    'fail': ('FAIL', 'FAIL', True, False),
    'skip': ('SKIP', '제외', True, False),
}
DEFAULT_GRADE = {'PASS': 'measured', 'PENDING': 'blocked', 'FAIL': 'fail', 'SKIP': 'skip'}
HINT = {
    'partial': '기대 결과를 일부만 본 것은 PASS가 아니다 → PENDING --grade partial',
    'proxy': '다른 환경·기기 결과로 대신한 것은 PASS가 아니다 → PENDING --grade proxy',
    'substitute': '코드·가짜 응답·남의 캡처로 판정한 것 → PASS --grade substitute',
    'measured': '실제로 다 본 것 → PASS',
    'blocked': '못 본 것 → PENDING --grade blocked',
}
AS = {'PASS': 'PASS로', 'PENDING': 'PENDING으로', 'FAIL': 'FAIL로', 'SKIP': 'SKIP으로'}
ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9_.-]*$')
IMAGE_EXT = ('.png', '.jpg', '.jpeg', '.webp', '.gif')


def die(msg: str, code: int = 1):
    print(f'qa: {msg}', file=sys.stderr)
    sys.exit(code)


def warn(msg: str):
    print(f'qa 경고: {msg}', file=sys.stderr)


def now() -> str:
    return dt.datetime.now().isoformat(sep=' ', timespec='seconds')


def load_run(d: Path) -> dict:
    f = d / 'run.json'
    if not f.exists():
        die(f'{d}에 run.json이 없다. 먼저 `qa.py init {d} --mode ... --env ...`')
    return json.loads(f.read_text(encoding='utf-8'))


# --- markdown tables -------------------------------------------------------
def strip_comments(s: str) -> str:
    return re.sub(r'<!--.*?-->', '', s, flags=re.S)


def cells(line: str) -> list:
    return [c.strip() for c in re.split(r'(?<!\\)\|', line.strip().strip('|'))]


def is_sep(line: str) -> bool:
    t = line.strip()
    return t.startswith('|') and '-' in t and set(t) <= set('|:- ')


def plain(s: str) -> str:
    return re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', s).replace('\\|', '|').replace('`', '').replace('**', '').strip()


def parse_tc(path: Path):
    """tc.md → (rows {id: {column: value}}, problems, details {id: [lines]})."""
    if not path.exists():
        return {}, [f'{path.name} 없음'], {}
    lines = strip_comments(path.read_text(encoding='utf-8')).splitlines()
    rows, problems, details = {}, [], {}
    i = 0
    while i < len(lines):
        if lines[i].strip().startswith('|') and i + 1 < len(lines) and is_sep(lines[i + 1]):
            head = [plain(c) for c in cells(lines[i])]
            col = next((k for k, h in enumerate(head) if h.upper() == 'ID'), None)
            i += 2
            while i < len(lines) and lines[i].strip().startswith('|'):
                c = cells(lines[i])
                tid = plain(c[col]) if col is not None and col < len(c) else ''
                if tid:
                    if not ID_RE.match(tid):
                        problems.append(f'ID 형식이 맞지 않음(영문·숫자·-·.): {tid}')
                    elif tid in rows:
                        problems.append(f'ID 중복: {tid}')
                    else:
                        rows[tid] = {h: plain(v) for h, v in zip(head, c)}
                i += 1
            continue
        i += 1
    cur = None
    for line in lines:
        m = re.match(r'^#{2,4}\s+([A-Za-z0-9][A-Za-z0-9_.-]*)', line)
        if m:
            cur = m.group(1) if m.group(1) in rows else None
            if cur:
                details[cur] = []
            continue
        if cur:
            details[cur].append(line)
    return rows, problems, details


def data_rows(text: str) -> int:
    n, in_table = 0, False
    for line in strip_comments(text).splitlines():
        if is_sep(line):
            in_table = True
        elif in_table and line.strip().startswith('|'):
            n += 1
        else:
            in_table = False
    return n


def section_rows(f: Path, heading: str) -> int:
    """data rows of tables under `## <heading>` (until the next ## heading)."""
    m = re.search(rf'(?ms)^##\s+{re.escape(heading)}[^\n]*\n(.*?)(?=^##\s|\Z)', strip_comments(f.read_text(encoding='utf-8')))
    return data_rows(m.group(1)) if m else 0


# what must be filled for a plan file to count: impact.md needs the "영향 받는 곳" table, others any table row
REQUIRED_SECTION = {'impact.md': '영향 받는 곳'}


def plan_state(d: Path, name: str) -> str:
    f = d / name
    if not f.exists():
        return '없음'
    n = section_rows(f, REQUIRED_SECTION[name]) if name in REQUIRED_SECTION else data_rows(f.read_text(encoding='utf-8'))
    return '작성됨' if n else ('「영향 받는 곳」 표 비어 있음' if name in REQUIRED_SECTION else '빈 양식')


# --- records ---------------------------------------------------------------
def records(d: Path) -> list:
    f = d / 'results.jsonl'
    if not f.exists():
        return []
    out = []
    for n, line in enumerate(f.read_text(encoding='utf-8').splitlines(), 1):
        if line.strip():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                warn(f'results.jsonl {n}번째 줄을 읽지 못해 건너뛴다')
    return out


def append(d: Path, rec: dict):
    with open(d / 'results.jsonl', 'a', encoding='utf-8') as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + '\n')


def latest(recs: list) -> dict:
    cur = {}
    for r in recs:
        if r.get('id'):
            cur[r['id']] = r
    return cur


def tally(rows: dict, cur: dict) -> dict:
    c = {g: 0 for g in GRADES}
    for tid in rows:
        if tid in cur:
            c[cur[tid]['grade']] += 1
    return c


def summary_line(rows: dict, cur: dict) -> str:
    c = tally(rows, cur)
    line = f"기록 {sum(c.values())}/{len(rows)} · " + ' · '.join(f'{GRADES[g][1]} {c[g]}' for g in GRADES)
    orphans = [t for t in cur if t not in rows]
    return line + (f' · TC 문서에 없음 {len(orphans)}(집계 제외)' if orphans else '')


def gate_problems(d: Path, run: dict, rows: dict) -> list:
    p = [] if rows else ['tc.md 목록 표에 TC가 없다']
    if set(run['modes']) & {'FV', 'RT'}:
        p += [f'{n} {plan_state(d, n)}' for n in ('impact.md', 'data-prep.md') if plan_state(d, n) != '작성됨']
    return p


# --- commands --------------------------------------------------------------
def cmd_init(a):
    d = Path(a.run)
    modes = [m.strip().upper() for m in a.mode.split(',') if m.strip()]
    if not modes or any(m not in MODES for m in modes):
        die(f'--mode는 AT·FV·RT 중에서 쉼표로 고른다: {a.mode}')
    if (d / 'run.json').exists():
        die(f'{d}는 이미 실행 폴더다')
    (d / 'evidence').mkdir(parents=True, exist_ok=True)
    run = {'title': a.title or d.name, 'modes': modes, 'env': a.env, 'shared': a.shared, 'created': now()}
    (d / 'run.json').write_text(json.dumps(run, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    made = []
    for name in ['impact.md', 'tc.md', 'data-prep.md'] + (['baseline.md'] if a.shared else []):
        if not (d / name).exists():
            shutil.copy(TPL / name, d / name)
            made.append(name)
    if 'RT' in modes and not (d.parent / 'regression-suite.md').exists():
        shutil.copy(TPL / 'regression-suite.md', d.parent / 'regression-suite.md')
        made.append(str(d.parent / 'regression-suite.md'))
    print(f'실행 폴더 {d} · 모드 {"+".join(modes)} · 환경 {a.env}' + (' · 공유 데이터' if a.shared else ''))
    print('만든 파일: ' + ', '.join(made))


def cmd_check(a):
    d = Path(a.run)
    run = load_run(d)
    rows, problems, details = parse_tc(d / 'tc.md')
    cur = latest(records(d))
    print(f'{run["title"]} · 모드 {"+".join(run["modes"])} · 환경 {run["env"]}' + (' · 공유 데이터' if run.get('shared') else ''))
    print(f'TC {len(rows)}건' + (f' (상세 없음 {len([t for t in rows if t not in details])}건)' if rows else ''))
    for p in problems:
        print(f'  문제: {p}')
    files = ['impact.md', 'data-prep.md'] + (['baseline.md'] if run.get('shared') else [])
    print('계획 파일: ' + ', '.join(f'{n} {plan_state(d, n)}' for n in files))
    orphans = [t for t in cur if t not in rows]
    if orphans:
        print(f'TC 문서에 없음(집계 제외): {", ".join(orphans)}')
    if not any('id' in r for r in records(d)):
        gp = gate_problems(d, run, rows)
        print('계획 관문: ' + ('통과 — 첫 기록 가능' if not gp else '막힘 — ' + '; '.join(gp)))
    else:
        print(summary_line(rows, cur))
    if problems:
        sys.exit(1)


def resolve_evidence(d: Path, e: str) -> str:
    """Path relative to the run folder. Files outside it are copied into evidence/ so the report stays portable."""
    for p in (d / e, Path(e), Path.cwd() / e):
        if p.is_file():
            p = p.resolve()
            try:
                return str(p.relative_to(d.resolve()))
            except ValueError:
                dest = d / 'evidence' / p.name
                n = 2
                while dest.exists() and dest.read_bytes() != p.read_bytes():
                    dest = d / 'evidence' / f'{p.stem}-{n}{p.suffix}'
                    n += 1
                dest.parent.mkdir(exist_ok=True)
                shutil.copy2(p, dest)
                return str(dest.relative_to(d))
    die(f'증거 파일이 없다: {e}')


def cmd_record(a):
    d = Path(a.run)
    run = load_run(d)
    rows, _, _ = parse_tc(d / 'tc.md')
    status = a.status.upper()
    if status not in DEFAULT_GRADE:
        die('판정은 PASS·FAIL·PENDING·SKIP 중 하나다')
    if a.id not in rows:
        near = difflib.get_close_matches(a.id, list(rows), n=3)
        die(f'{a.id}는 tc.md 목록 표에 없다' + (f'. 비슷한 ID: {", ".join(near)}' if near else '')
            + '. 새 TC면 목록 표에 먼저 넣는다')
    grade = a.grade or DEFAULT_GRADE[status]
    want, label, need_note, _ = GRADES[grade]
    if want != status:
        die(f'「{label}」 등급은 {AS[want]}만 적는다. {HINT.get(grade, "")}')
    if need_note and not (a.note or '').strip():
        die(f'「{label}」 등급은 --note가 필요하다(근거·본 것과 못 본 것·막힌 이유)')
    if grade == 'measured' and not (a.note or '').strip() and not a.evidence:
        die('실측 PASS는 근거가 있어야 한다. --evidence <캡처·로그> 또는 --note "<환경·본 것>"')
    recs = records(d)
    if not any('id' in r for r in recs):
        gp = gate_problems(d, run, rows)
        if gp and not a.gate_off:
            die('계획 관문: ' + '; '.join(gp) + '. 04 계획을 먼저 끝낸다. 급하면 --gate-off "<이유>"', 2)
        if gp:
            append(d, {'t': now(), 'event': 'gate-off', 'reason': a.gate_off, 'problems': gp})
            warn('계획 관문을 넘었다: ' + '; '.join(gp) + f' — 이유: {a.gate_off}. 사용자에게 알린다')
    if run.get('shared') and plan_state(d, 'baseline.md') != '작성됨':
        warn('공유·운영 데이터 실행인데 baseline.md가 비어 있다. 건드리기 전에 원래 값과 원복 방법을 적는다')
    if a.by == 'script' and not a.checked and not any(r.get('id') == a.id and r.get('checked') for r in recs):
        warn(f'{a.id}: 스크립트 결과를 화면과 대조한 기록이 없다. 첫 실행은 화면과 대조하고 --checked를 붙인다')
    rec = {'t': now(), 'id': a.id, 'status': status, 'grade': grade, 'note': (a.note or '').strip(), 'by': a.by}
    ev = [resolve_evidence(d, e) for e in a.evidence or []]
    if ev:
        rec['evidence'] = ev
    if a.checked:
        rec['checked'] = True
    if a.issue:
        rec['issue'] = a.issue
    append(d, rec)
    prev = latest(recs).get(a.id)
    changed = f' (이전 {GRADES[prev["grade"]][1]} → 바뀜)' if prev and prev['grade'] != grade else ''
    print(f'{a.id} {label}{changed}')
    if status == 'FAIL' and not a.issue:
        print('  다음: 버그 이슈 초안 → 사용자 확인 → 등록 → --issue를 붙여 다시 기록')
    print(summary_line(rows, latest(recs + [rec])))


def cmd_summary(a):
    d = Path(a.run)
    load_run(d)
    rows, _, _ = parse_tc(d / 'tc.md')
    cur = latest(records(d))
    if a.json:
        c = tally(rows, cur)
        print(json.dumps({'total': len(rows), 'done': sum(c.values()), **{GRADES[g][1]: c[g] for g in GRADES}}, ensure_ascii=False))
    else:
        print(summary_line(rows, cur))


def cmd_todo(a):
    d = Path(a.run)
    load_run(d)
    rows, _, _ = parse_tc(d / 'tc.md')
    cur = latest(records(d))
    groups = {'미실행': [], 'FAIL — 수정 뒤 다시 돌린다': [], '다시 볼 것 — 실제 확인 필요': [], '막힘': []}
    for tid, row in rows.items():
        r = cur.get(tid)
        title = row.get('제목', '')
        if not r:
            groups['미실행'].append(f'{tid} {title}')
        elif r['grade'] == 'fail':
            groups['FAIL — 수정 뒤 다시 돌린다'].append(f'{tid} {title} — {r.get("issue") or "이슈 없음"}')
        elif GRADES[r['grade']][3]:
            groups['다시 볼 것 — 실제 확인 필요'].append(f'{tid} [{GRADES[r["grade"]][1]}] {r["note"]}')
        elif r['grade'] == 'blocked':
            groups['막힘'].append(f'{tid} {r["note"]}')
    for name, items in groups.items():
        print(f'{name} {len(items)}')
        for it in items:
            print(f'  {it}')


# --- report ----------------------------------------------------------------
def evidence_for(d: Path, tid: str, rec: dict | None) -> list:
    out = list((rec or {}).get('evidence', []))
    ev = d / 'evidence'
    if ev.is_dir():
        for p in sorted(ev.iterdir()):
            if p.suffix.lower() in IMAGE_EXT and (p.stem == tid or re.fullmatch(re.escape(tid) + r'-\d+', p.stem)):
                rel = str(p.relative_to(d))
                if rel not in out:
                    out.append(rel)
    return out


def expected(lines: list) -> str:
    """'- 기대 결과: ...' plus indented or numbered lines right below it."""
    out, on = [], False
    for line in lines:
        if not on and re.match(r'^\s*[-*]\s*기대 결과', line):
            on = True
            first = re.sub(r'^\s*[-*]\s*기대 결과\s*[:：]?\s*', '', line).strip()
            if first:
                out.append(first)
        elif on and line.strip() and (line[0] in ' \t' or re.match(r'^\s*(\d+[.)]|[①-⑳])', line)):
            out.append(line.strip().lstrip('-* ').strip())
        elif on:
            break
    return ' / '.join(out)


def md_cell(s: str) -> str:
    return (s or '').replace('|', '\\|').replace('\n', ' ')


CSS = """
:root{--bg:#f7f7f5;--card:#fff;--ink:#1d1d1b;--mute:#6b6b66;--line:#e3e2dd;--pass:#1f7a4d;--sub:#3d6fb4;
--pend:#b26a00;--fail:#c0392b;--skip:#888}
@media (prefers-color-scheme:dark){:root{--bg:#161615;--card:#20201e;--ink:#ecebe6;--mute:#a3a29c;--line:#34332f;
--pass:#4cc38a;--sub:#7aa7e8;--pend:#f0a640;--fail:#ff6b5b;--skip:#9a9a9a}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 -apple-system,BlinkMacSystemFont,
"Apple SD Gothic Neo","Noto Sans KR",sans-serif}main{max-width:960px;margin:0 auto;padding:24px 16px 64px}
h1{font-size:22px;margin:0 0 4px}.meta{color:var(--mute);font-size:13px}.tiles{display:flex;flex-wrap:wrap;gap:8px;margin:16px 0}
.tile{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:8px 12px;min-width:96px}
.tile b{display:block;font-size:20px}.tile span{font-size:12px;color:var(--mute)}
.filters{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0 16px}.filters button{border:1px solid var(--line);background:var(--card);
color:var(--ink);border-radius:999px;padding:4px 12px;cursor:pointer;font:inherit;font-size:13px}.filters button.on{border-color:var(--ink)}
section{margin:20px 0}h2{font-size:16px;margin:0 0 8px}table{border-collapse:collapse;width:100%;font-size:13px}
td,th{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}
details.card{background:var(--card);border:1px solid var(--line);border-left:4px solid var(--skip);border-radius:8px;margin:8px 0;padding:0 14px}
details.card>summary{cursor:pointer;padding:10px 0;list-style:none}details.card>summary::-webkit-details-marker{display:none}
.card .id{font-weight:600;margin-right:6px}.badge{font-size:12px;border-radius:4px;padding:1px 6px;margin-left:6px;color:#fff;background:var(--skip)}
.card.g-measured{border-left-color:var(--pass)}.g-measured .badge{background:var(--pass)}.card.g-substitute{border-left-color:var(--sub)}
.g-substitute .badge{background:var(--sub)}.card.g-partial,.card.g-proxy,.card.g-blocked{border-left-color:var(--pend)}
.g-partial .badge,.g-proxy .badge,.g-blocked .badge{background:var(--pend)}.card.g-fail{border-left-color:var(--fail)}.g-fail .badge{background:var(--fail)}
@media (prefers-color-scheme:dark){.badge{color:#111}}
.body{padding:0 0 12px;font-size:14px}.body p{margin:4px 0}.k{color:var(--mute);margin-right:6px}
.shots summary{cursor:pointer;color:var(--sub);font-size:13px;margin-top:6px}.shots img{max-width:100%;border:1px solid var(--line);border-radius:6px;margin:6px 0}
.hist{color:var(--mute);font-size:12px;margin:4px 0 0;padding-left:18px}a{color:var(--sub)}
"""

JS = """
document.querySelectorAll('.filters button').forEach(b=>b.onclick=()=>{
 document.querySelectorAll('.filters button').forEach(x=>x.classList.toggle('on',x===b));
 const f=b.dataset.f;document.querySelectorAll('details.card').forEach(c=>{
  c.style.display=(f==='all'||c.dataset.f.split(' ').includes(f))?'':'none'})});
"""


def img_tag(d: Path, rel: str) -> str:
    p = Path(rel) if Path(rel).is_absolute() else d / rel
    if not p.exists():
        return f'<p class="k">파일 없음: {html.escape(rel)}</p>'
    mime = mimetypes.guess_type(p.name)[0] or 'image/png'
    data = base64.b64encode(p.read_bytes()).decode()
    return f'<img alt="{html.escape(rel)}" src="data:{mime};base64,{data}">'


def link(url: str) -> str:
    u = html.escape(url)
    return f'<a href="{u}">{u}</a>' if re.match(r'^https?://', url) else u


def cmd_report(a):
    d = Path(a.run)
    run = load_run(d)
    rows, _, details = parse_tc(d / 'tc.md')
    recs = records(d)
    cur = latest(recs)
    hist = {}
    for r in recs:
        if r.get('id'):
            hist.setdefault(r['id'], []).append(r)
    gates = [r for r in recs if r.get('event') == 'gate-off']
    c = tally(rows, cur)
    pending_n = len(rows) - sum(c.values())
    line = summary_line(rows, cur)
    look = [t for t in rows if t in cur and GRADES[cur[t]['grade']][3]]
    fails = [t for t in rows if t in cur and cur[t]['grade'] == 'fail']
    head = f'모드 {"+".join(run["modes"])} · 환경 {run["env"]}' + (' · 공유 데이터' if run.get('shared') else '') + f' · 만든 시각 {now()}'

    # markdown
    md = [f'# 결과지 — {run["title"]}', '', f'- {head}', f'- {line}', '', '| 등급 | 건수 |', '|---|---|']
    md += [f'| {GRADES[g][1]} | {c[g]} |' for g in GRADES] + [f'| 미실행 | {pending_n} |', '']
    if look:
        md += ['## 다시 볼 목록', '', '| ID | 등급 | 비고 |', '|---|---|---|']
        md += [f'| {t} | {GRADES[cur[t]["grade"]][1]} | {md_cell(cur[t]["note"])} |' for t in look] + ['']
    if fails:
        md += ['## FAIL', '', '| ID | 제목 | 이슈 | 비고 |', '|---|---|---|---|']
        md += [f'| {t} | {md_cell(rows[t].get("제목", ""))} | {md_cell(cur[t].get("issue", ""))} | {md_cell(cur[t]["note"])} |' for t in fails] + ['']
    if gates:
        md += ['## 관문을 넘은 기록', ''] + [f'- {g["t"]} — {g["reason"]} ({"; ".join(g["problems"])})' for g in gates] + ['']
    md += ['## 항목별', '']
    for t, row in rows.items():
        r = cur.get(t)
        md.append(f'### {t} · {GRADES[r["grade"]][1] if r else "미실행"} — {row.get("제목", "")}')
        if expected(details.get(t, [])):
            md.append(f'- 기대 결과: {expected(details[t])}')
        if r:
            md.append(f'- 비고: {r["note"] or "-"} ({r["by"]}, {r["t"]})')
            if r.get('issue'):
                md.append(f'- 이슈: {r["issue"]}')
        shots = evidence_for(d, t, r)
        if shots:
            md += ['', f'<details><summary>캡처 {len(shots)}장</summary>', '']
            md += [f'![{t}]({s})' for s in shots] + ['', '</details>']
        md.append('')
    (d / 'report.md').write_text('\n'.join(md), encoding='utf-8')

    # html
    e = html.escape
    tiles = ''.join(f'<div class="tile"><b>{c[g]}</b><span>{GRADES[g][1]}</span></div>' for g in GRADES)
    tiles += f'<div class="tile"><b>{pending_n}</b><span>미실행</span></div>'
    cards = []
    for t, row in rows.items():
        r = cur.get(t)
        g = r['grade'] if r else 'none'
        tags = ['all', g] + (['look'] if r and GRADES[g][3] else []) + (['pending'] if r and GRADES[g][0] == 'PENDING' else [])
        is_open = ' open' if g == 'fail' or (r and GRADES[g][0] == 'PENDING') else ''
        body = [f'<p><span class="k">모드·환경·실행</span>{e(row.get("모드", "-"))} · {e(row.get("환경", run["env"]))} · {e(row.get("실행", "-"))}</p>']
        if expected(details.get(t, [])):
            body.append(f'<p><span class="k">기대 결과</span>{e(expected(details[t]))}</p>')
        if r:
            body.append(f'<p><span class="k">비고</span>{e(r["note"] or "-")} <span class="k">({e(r["by"])}, {e(r["t"])})</span></p>')
            if r.get('issue'):
                body.append(f'<p><span class="k">이슈</span>{link(r["issue"])}</p>')
            if len(hist.get(t, [])) > 1:
                body.append('<ul class="hist">' + ''.join(f'<li>{e(h["t"])} {e(GRADES[h["grade"]][1])} — {e(h["note"])}</li>' for h in hist[t][:-1]) + '</ul>')
        shots = evidence_for(d, t, r)
        if shots:
            body.append(f'<details class="shots"><summary>캡처 {len(shots)}장</summary>' + ''.join(img_tag(d, s) for s in shots) + '</details>')
        badge = GRADES[g][1] if r else '미실행'
        cards.append(f'<details class="card g-{g}" data-f="{" ".join(tags)}"{is_open}><summary><span class="id">{e(t)}</span>'
                     f'{e(row.get("제목", ""))}<span class="badge">{e(badge)}</span></summary><div class="body">{"".join(body)}</div></details>')
    extra = ''
    if look:
        extra += '<section><h2>다시 볼 목록</h2><table><tr><th>ID</th><th>등급</th><th>비고</th></tr>' + ''.join(
            f'<tr><td>{e(t)}</td><td>{e(GRADES[cur[t]["grade"]][1])}</td><td>{e(cur[t]["note"])}</td></tr>' for t in look) + '</table></section>'
    if gates:
        extra += '<section><h2>관문을 넘은 기록</h2><ul>' + ''.join(
            f'<li>{e(g["t"])} — {e(g["reason"])} ({e("; ".join(g["problems"]))})</li>' for g in gates) + '</ul></section>'
    page = (f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>결과지 — {e(run["title"])}</title><style>{CSS}</style></head><body><main>'
            f'<h1>결과지 — {e(run["title"])}</h1><div class="meta">{e(head)}<br>{e(line)}</div><div class="tiles">{tiles}</div>{extra}'
            '<section><h2>항목별</h2><div class="filters"><button class="on" data-f="all">전체</button><button data-f="fail">FAIL</button>'
            '<button data-f="pending">미완료</button><button data-f="look">다시 볼 것</button><button data-f="none">미실행</button></div>'
            f'{"".join(cards)}</section></main><script>{JS}</script></body></html>')
    out = d / 'report.html'
    out.write_text(page, encoding='utf-8')
    size = out.stat().st_size / 1e6
    print(f'{out} ({size:.1f}MB)\n{d / "report.md"}\n{line}')
    if size > 15:
        warn('결과지가 15MB를 넘는다. 캡처 크기를 줄인다(예: 긴 변 1000px)')


def main():
    p = argparse.ArgumentParser(prog='qa.py', description='qa-flow 실행 폴더·기록·집계·결과지')
    s = p.add_subparsers(dest='cmd', required=True)
    i = s.add_parser('init', help='실행 폴더와 빈 양식 만들기')
    i.add_argument('run')
    i.add_argument('--mode', required=True, help='AT,FV,RT 중 쉼표로')
    i.add_argument('--env', required=True, help='판정 환경 이름(dev·staging·prod 등)')
    i.add_argument('--shared', action='store_true', help='운영 데이터나 남과 같이 쓰는 데이터를 건드린다')
    i.add_argument('--title')
    for name, fn in (('check', 'TC 목록·계획 파일 검사'), ('todo', '남은 일 목록'), ('report', '결과지 HTML·MD 만들기')):
        s.add_parser(name, help=fn).add_argument('run')
    sm = s.add_parser('summary', help='기록 현황 한 줄')
    sm.add_argument('run')
    sm.add_argument('--json', action='store_true')
    r = s.add_parser('record', help='판정 하나 기록')
    r.add_argument('run')
    r.add_argument('id')
    r.add_argument('status', help='PASS·FAIL·PENDING·SKIP')
    r.add_argument('--grade', choices=[g for g in GRADES if g not in ('fail', 'skip')])
    r.add_argument('--note')
    r.add_argument('--evidence', action='append')
    r.add_argument('--by', choices=['script', 'agent', 'human'], default='agent')
    r.add_argument('--checked', action='store_true', help='스크립트 결과를 화면과 대조했다')
    r.add_argument('--issue')
    r.add_argument('--gate-off', dest='gate_off', metavar='REASON')
    a = p.parse_args()
    {'init': cmd_init, 'check': cmd_check, 'record': cmd_record, 'summary': cmd_summary,
     'todo': cmd_todo, 'report': cmd_report}[a.cmd](a)


if __name__ == '__main__':
    main()
