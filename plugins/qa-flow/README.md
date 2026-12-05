# QA Flow (AT·FV·RT 테스트 흐름)

기능을 출시하기 전 테스트를 **영향 범위 조사 → TC 쓰기 → 계획 → 실행 → 기록 → 결과지** 순서로 끝까지 진행한다.
기획서(PRD)가 없는 프로젝트에서도 코드·이슈·문서로 영향 범위를 찾아 테스트 케이스(TC)를 쓴다.
에이전트 지침은 [SKILL.md](skills/qa-flow/SKILL.md)에 있다.

| 모드 | 묻는 것 |
|---|---|
| AT (인수 테스트) | 바꾼 것이 의도대로 되나 |
| FV (기능 전체 검증) | 바꾼 것과, 그 변경이 닿는 기존 기능이 맞나 |
| RT (회귀 테스트) | 출시 전에 핵심 흐름이 그대로인가 |

모드는 하나만 고르거나 섞어서(AT+FV, FV+RT) 쓴다.

## 흐름

```
01 영향 범위 조사 → 02 TC 쓰기 → 03 TC 리뷰 → 04 계획 → 05 데이터 준비 → 06 실행
   (FV·RT)                         (FV)
→ 07 기록(판정마다) → 08 실패·재확인 → 09 결과지 → 10 결과 리뷰 → 11 다음 환경

되돌아가기  A TC가 바뀜 → 04   B 판정이 바뀜 → 07   C 버그가 고쳐짐 → 06   D 다음 환경 → 04
```

혼자 하는 프로젝트면 03·10 리뷰는 맥락 없는 서브에이전트 검토와 본인 확인으로 대신한다.

그림으로 보려면 [flow.html](flow.html)을 내려받아 브라우저로 연다. GitHub 화면에서는 HTML이 코드로 보인다. 탭 여섯 개(큰 그림·열한 단계·되돌아가기·환경·사람이 하는 일·자주 막히는 곳)가 있고, AT·FV·RT별로 흐름을 걸러 볼 수 있다.

이 흐름에서 지키는 것:

- **PRD가 없어도 근거를 남긴다.** TC마다 기대 결과의 출처(문서·사용자 확인·현재 동작·코드 추정)를 적는다. 「코드 추정」은 실행 전에 사용자에게 확인받는다
- **스크립트가 기본이다.** 반복할 TC는 Playwright·Maestro 스크립트로 돌린다. 첫 실행은 화면과 대조해 검수한다. 스크립트로 못 만드는 것만 에이전트가 화면을 보고, 결제·남의 기기만 사람이 한다
- **본 것만 PASS다.** 판정을 실측 PASS·대체 근거 PASS·일부 확인·갈음·막힘·FAIL·제외로 나눈다. 등급과 판정이 어긋나거나 근거가 없는 기록은 기록 스크립트가 막는다
- **계획 없이 시작하지 않는다.** FV·RT는 영향 범위 표(「영향 받는 곳」)와 데이터 준비표가 비어 있으면 첫 기록이 막힌다

| 파일 | 내용 |
|---|---|
| [flow.html](flow.html) | 사람이 보는 흐름 그림. 지도·단계·되돌아가기·환경·사람이 하는 일·자주 막히는 곳 |
| [SKILL.md](skills/qa-flow/SKILL.md) | 모드 고르기, 열한 단계, 되돌아가기, 관문, 사람이 하는 일 |
| [impact-analysis.md](skills/qa-flow/references/impact-analysis.md) | 영향 범위 조사. PRD 없이 기대 동작을 세우는 법 |
| [test-cases.md](skills/qa-flow/references/test-cases.md) | TC 쓰기, 실행 방법 정하기, 회귀 목록, TC 리뷰 |
| [execution.md](skills/qa-flow/references/execution.md) | 데이터 준비, 실행, 운영·공유 데이터 규칙, 실패 처리 |
| [recording.md](skills/qa-flow/references/recording.md) | 판정 등급, 기록 명령, 결과지 |
| [handoff.md](skills/qa-flow/references/handoff.md) | 세션을 넘길 때 인계서 |
| [templates](skills/qa-flow/assets/templates/) | 영향 범위·TC·데이터 준비·기준선·회귀 목록 빈 양식 |
| [qa.py](skills/qa-flow/scripts/qa.py) | 실행 폴더 만들기, 판정 기록, 집계, 결과지(HTML·MD) |

## 필요한 환경

- Claude Code 또는 스킬 폴더를 읽는 에이전트(Codex 등)
- Python 3.9 이상. `qa.py`는 표준 라이브러리만 쓴다
- 있으면 쓰는 것: `git`(영향 범위 조사), `gh`(이슈·PR 조회, 버그 등록), Playwright(웹 스크립트), Maestro(앱 스크립트), [mobile-mcp](https://github.com/mobile-next/mobile-mcp)(안드로이드·아이폰 실물폰을 에이전트가 직접 확인), 브라우저 자동화 MCP(웹을 에이전트가 직접 확인)

다른 QA 플러그인이나 테스트 관리 서비스에 기대지 않는다. 기록과 결과지는 프로젝트 안 실행 폴더에 파일로 남는다.

## 설치

이 플러그인은 **qa-flow 스킬만** 추가한다. 다른 스킬·MCP·훅은 설치되지 않는다.

### Claude Code 플러그인

```bash
claude plugin marketplace add mochunab/agent-toolkit
claude plugin install qa-flow@mochunab-tools --scope user
```

설치 후 호스트 안내에 따라 플러그인을 다시 로드한다.

### 스킬 폴더만 설치 (Codex 등)

```bash
git clone https://github.com/mochunab/agent-toolkit.git
cp -R agent-toolkit/plugins/qa-flow/skills/qa-flow ~/.claude/skills/qa-flow   # Codex는 ~/.codex/skills/qa-flow
```

같은 이름의 스킬이 이미 있으면 먼저 비교·백업한다. 플러그인과 수동 설치를 동시에 하지 않는다.

## 사용 예

에이전트에게 평소 말로 요청한다.

- "이 브랜치 FV 돌리자. PRD는 없어" → 코드 변경에서 영향 범위 표를 만들고 확인받은 뒤 TC를 쓴다
- "결제 화면 개편 AT 해볼까. 기획서는 docs/checkout.md" → 수용 기준으로 TC를 쓰고 실행한다
- "다음 주 출시 전에 RT 돌려줘" → 회귀 목록에서 이번 변경과 겹치는 항목과 P0를 골라 돌린다
- "PR #42 영향 범위만 파악해줘" → 01단계만 하고 `impact.md`를 보여 준다

## 동작 확인

설치 후 아무 프로젝트에서 실행 폴더를 만들고 검사해 본다.

```bash
python3 <스킬 폴더>/scripts/qa.py init qa/try --mode FV --env dev
python3 <스킬 폴더>/scripts/qa.py check qa/try
```

아래 줄이 나오면 정상이다.

```
계획 관문: 막힘 — tc.md 목록 표에 TC가 없다; impact.md 「영향 받는 곳」 표 비어 있음; data-prep.md 빈 양식
```

세 양식을 채우면 「통과 — 첫 기록 가능」으로 바뀐다. 확인이 끝나면 `qa/try` 폴더는 지워도 된다.

`<스킬 폴더>`는 설치 방법에 따라 다르다. 에이전트에게 맡기면 경로는 에이전트가 찾는다.

| 설치 | 스킬 폴더 |
|---|---|
| 플러그인 | `~/.claude/plugins/cache/mochunab-tools/qa-flow/<버전>/skills/qa-flow` |
| 스킬 폴더만 | `~/.claude/skills/qa-flow` |

## 주의

- 운영 데이터나 남과 같이 쓰는 데이터를 건드리는 실행은 `--shared`로 만든다. 기준선 표에 원래 값과 원복 방법을 먼저 적는다
- 버그 이슈 등록, 리뷰 요청처럼 남에게 나가는 일은 에이전트가 초안까지만 하고 사용자가 확인한 뒤 보낸다
- 실행 폴더의 증거 캡처에 개인정보가 찍혔으면 가린 뒤 저장소에 올린다
