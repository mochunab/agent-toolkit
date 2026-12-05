---
name: qa-flow
description: Use when the user wants to test a feature or a release end to end — acceptance test (AT), full verification of a change and everything it touches (FV), or pre-release regression test (RT), alone or combined. Works without a PRD — it maps the impact from code diffs, issues and docs, writes test cases whose expected results name their source, plans test data, runs scripts first (Playwright, Maestro) and agent or human checks only where scripts cannot, records every verdict right away with honest grades, and builds a result report. Triggers include "QA 해줘", "테스트 돌려줘", "AT 해볼까", "FV 돌리자", "회귀 테스트", "RT 돌려줘", "배포 전 점검", "영향 범위 파악해줘", "TC 만들어줘", "테스트 케이스 써줘", "/qa-flow". Not for writing unit tests inside the codebase or for code review.
---

# qa-flow — AT·FV·RT 전체 흐름

바꾼 것이 의도대로 되는지, 그 변경이 무엇을 건드리는지, 출시 전에 핵심 흐름이 그대로인지를 같은 순서로 확인한다.
기획서(PRD)가 없어도 코드·이슈·문서에서 영향 범위를 찾아 테스트 케이스(TC)를 쓴다.

판정 기준은 하나다. **실제로 본 것만 통과로 적는다.**

이 문서에서 「사용자」는 이 스킬에 일을 시키는 사람이고, 「이용자」는 테스트하는 서비스를 쓰는 사람이다.

## 파일 구성

| 파일 | 내용 |
|---|---|
| `references/impact-analysis.md` | 영향 범위 조사. PRD가 없을 때 기대 동작을 세우는 법 포함 |
| `references/test-cases.md` | TC 쓰기. 모드별 출처, 칸, 회귀 목록, TC 리뷰 |
| `references/execution.md` | 데이터 준비·실행·실패 처리 |
| `references/recording.md` | 판정 등급, 기록 명령, 결과지, 되돌아가기 |
| `references/handoff.md` | 세션을 넘길 때 인계서 |
| `assets/templates/` | impact·tc·data-prep·baseline·regression-suite 빈 양식 |
| `scripts/qa.py` | 실행 폴더 만들기·기록·집계·결과지. Python 3.9 이상, 설치할 것 없음 |

아래에서 `QA`는 `python3 <이 스킬 폴더>/scripts/qa.py`다. 스킬 폴더는 스킬을 불렀을 때 안내되는 기준 폴더다.

## 0. 시작 — 모드 고르기

| 모드 | 묻는 것 | 항목 출처 | 기대 결과 기준 |
|---|---|---|---|
| AT 인수 테스트 | 바꾼 것이 의도대로 되나 | 수용 기준(문서) 또는 기대 동작 메모 | 문서·사용자 확인 |
| FV 기능 전체 검증 | 바꾼 것과, 그 변경이 닿는 기존 기능이 맞나 | AT 항목 + 영향 범위 표 | 문서·코드·사용자 확인 |
| RT 회귀 테스트 | 출시 전에 핵심 흐름이 그대로인가 | 회귀 목록에서 고른 항목 | 지금 운영 동작 |

- 모드는 섞을 수 있다(AT+FV, FV+RT). 사용자가 정하지 않았으면 한 번만 묻는다. 추천은 작은 수정 AT, 화면·데이터 여러 곳에 닿는 변경 FV, 출시 직전 RT다
- 시작할 때 모르는 것을 **한 번에** 묻는다
  - 대상: 브랜치·PR·커밋 범위, 또는 기능 설명
  - 문서: PRD·이슈·디자인이 있나
  - 환경: 이름(개발·스테이징·운영)과, 그 환경 데이터가 운영 데이터이거나 남과 같이 쓰는 데이터인가
  - 도구: 브라우저 자동화, Playwright, Maestro, 실물폰 조작(mobile-mcp), `gh`(GitHub CLI) 중 쓸 수 있는 것
- 실행 폴더를 만든다. 프로젝트 안 `qa/<날짜>-<기능>/`을 권한다

```bash
QA init qa/2026-12-01-checkout --mode FV,RT --env staging [--shared] --title "결제 화면 개편"
```

`--shared`는 그 환경 데이터가 운영 데이터이거나 남과 같이 쓰는 데이터일 때 붙인다. 기준선 표(`baseline.md`)가 함께 생긴다.

## 단계

| # | 단계 | AT | FV | RT | 남는 것 | 사람이 정할 것 |
|---|---|---|---|---|---|---|
| 01 | 영향 범위 조사 | 문서 없을 때 「바뀐 것」·「기대 동작」만 | ● | ● | `impact.md` | 표 확인 |
| 02 | TC 쓰기 | ● | ● | 회귀 목록에서 고르기 | `tc.md` | 「코드 추정」 기대 결과 확인 |
| 03 | TC 리뷰 | — | ● | 선택 | 리뷰 반영 | 갈음·대체 근거 동의 |
| 04 | 계획 | ● | ● | ● | `data-prep.md`, 스크립트, (`baseline.md`) | 준비표 확인 |
| 05 | 데이터 준비 | ● | ● | ● | 계정·시험 데이터 | 결제, 비밀번호 |
| 06 | 실행 | ● | ● | ● | 증거(`evidence/<ID>.png`) | 애매한 판정 |
| 07 | 기록 | ● | ● | ● | `results.jsonl` | — |
| 08 | 실패·재확인 | ● | ● | ● | 버그 이슈 | 이슈 등록 승인 |
| 09 | 결과지 | ● | ● | ● | `report.html`·`report.md` | — |
| 10 | 결과 리뷰 | — | ● | ● | 리뷰 의견 | 공유 대상·승인 |
| 11 | 다음 환경 | — | ● | 출시 후 확인 | 원복 점검 | 배포 요청 |

**01 영향 범위 조사** — `references/impact-analysis.md`. 바뀐 것에서 출발해 닿는 곳을 찾고, 근거(파일·커밋·이슈)를 단 표 하나를 만든다. 사용자에게 보여 주고 직접 읽어 볼 행 2~3개를 짚은 뒤 확인받는다. 확인 전에 TC로 넘어가지 않는다.

**02 TC 쓰기** — `references/test-cases.md`. TC마다 기대 결과의 근거(문서·코드 추정·사용자 확인·현재 동작), 판정 환경, 필요한 데이터, 대기 시간, 실행 방법(스크립트·에이전트·사람)을 적는다. 「코드 추정」 기대 결과는 질문으로 묶어 사용자에게 한 번에 확인받는다. 쓴 뒤 `QA check <폴더>`.

**03 TC 리뷰(FV)** — 맥락 없는 서브에이전트에게 빠진 검증과 근거 없는 TC를 찾게 한다(`references/test-cases.md` 「TC 리뷰」). 같이 일하는 사람이 있으면 리뷰 요청 글 초안을 만든다. 다른 환경·기기 결과로 대신할 TC(갈음)와 코드·가짜 응답으로 판정할 TC(대체 근거)는 이때 목록으로 동의를 받는다. 리뷰가 안 끝나도 실행은 시작할 수 있다. 리뷰로 TC가 바뀌면 되돌아가기 A다.

**04 계획** — 첫 판정 전에 한다.
- `data-prep.md`: 계정·상태·데이터마다 만드는 방법과 대기 시간을 모은다. 남에게 부탁할 것은 글 하나로 묶는다. 부탁할 사람이 없으면 직접 할 일로 적는다
- 스크립트: 「스크립트」 TC를 Playwright(웹)·Maestro(앱)·HTTP 요청으로 만든다
- 대기 TC 먼저: 배치(정해진 시각에 도는 작업)·자정·24시간처럼 시간이 걸리는 TC는 첫날 세팅한다. 그 배치가 어떤 데이터를 대상으로 삼는지 코드로 확인하고 데이터를 맞춘다
- `--shared` 환경이면 `baseline.md`에 건드릴 데이터의 원래 값과 원복 방법을 적는다

**05 데이터 준비 · 06 실행 · 08 실패** — `references/execution.md`.
- 반복 실행할 TC는 스크립트(Playwright·Maestro 등 자동 실행 코드)가 기본이다
- 스크립트는 첫 실행 때 한 번 화면과 대조한다. 기대 결과를 정말 확인하는지 검수한 뒤 판정에 쓴다
- 스크립트로 못 만드는 것만 에이전트가 화면을 보고 조작한다
- 사람은 결제·남의 기기·비밀번호 입력만 한다

**07 기록** — `references/recording.md`. 판정 하나마다 바로 기록한다. 모았다가 끝에 쓰지 않는다.

```bash
QA record <폴더> FV-012 PASS --evidence evidence/FV-012.png --note "스테이징, 크롬"
QA record <폴더> FV-020 PENDING --grade partial --note "일부만 확인 — 목록은 봤고 알림은 못 봄"
QA summary <폴더>
```

**09 결과지** — `QA report <폴더>`. 결과지 숫자가 `QA summary`와 같아야 끝이다.

**10 결과 리뷰 · 11 다음 환경**
- 결과지와 함께 「다시 볼 목록」(대체 근거·일부 확인·갈음)을 넘긴다. 혼자 하는 프로젝트면 사용자가 결과지와 이 목록을 직접 읽고 끝낸다
- 다음 환경은 새 실행 폴더를 만들어 04 계획부터 다시 돈다. `--shared` 환경이 끝나면 `baseline.md`로 원복을 점검한다
- RT의 출시 후 확인: 출시한 뒤 「다시 볼 목록」만 운영에서 확인하고, 회귀 목록의 「마지막 확인」을 고친다

## 되돌아가기

| 경우 | 돌아갈 곳 | 할 일 |
|---|---|---|
| A TC가 바뀜(리뷰 반영·추가·제외) | 04 계획 | `tc.md`를 고치고 `QA check`. 지운 TC의 기록은 「TC 문서에 없음」으로 집계에서 빠진다. 필요한 데이터가 바뀌면 준비표도 고친다 |
| B 판정이 바뀜(재판정·FAIL 철회) | 07 기록 | 새 판정을 이유와 함께 다시 `QA record`. 결과지는 그다음에 다시 만든다 |
| C 버그가 고쳐짐 | 06 실행 | `QA todo`로 FAIL 목록을 뽑아 다시 돌린다 |
| D 다음 환경 | 04 계획 | 새 실행 폴더. 끝나면 원복 점검 |

## 관문 — `qa.py`가 지킨다

| 관문 | 언제 | 하는 일 |
|---|---|---|
| 계획 | 첫 기록 | FV·RT인데 `impact.md`의 「영향 받는 곳」 표나 `data-prep.md` 표가 비어 있으면 **기록을 막는다**. `tc.md`에 TC가 없어도 막는다 |
| 등급 | 매 기록 | 등급과 상태가 어긋나면(「일부 확인」을 PASS로 등) 막는다. 비고·증거가 없는 실측 PASS, 비고가 없는 나머지 등급, TC 문서에 없는 ID도 막는다 |
| 공유 데이터 | 매 기록 | `--shared` 실행인데 `baseline.md`가 비어 있으면 **경고만** 한다 |
| 스크립트 검수 | 스크립트 판정 | `--by script` 첫 기록에 `--checked`(화면과 대조함)가 없으면 경고한다 |

급할 때는 `--gate-off "<이유>"`로 계획 관문을 넘는다. 이유는 기록에 남고 결과지에 보인다. 넘었으면 사용자에게 한 줄로 알린다.

## 사람이 하는 일

에이전트가 대신하지 않는다. 대부분 되돌리기 어렵거나 다른 사람에게 나간다.

- 영향 범위 표·데이터 준비표 확인. 무엇을 어디까지 볼지는 사람이 정한다
- 남에게 나가는 글(리뷰 요청·개발 요청·결과 공유) 전송, 버그 이슈 등록 승인
- 결제, 비밀번호·인증번호 입력(사용자가 맡긴 테스트 계정은 예외), 남의 기기로 받는 확인
- 문서에 기준이 없는 애매한 판정과 범위 결정

## 하지 않는 것

- 기대 결과를 일부만 보고 PASS로 적기
- 스크립트의 확인 단계가 건너뛰어진 「통과」를 PASS로 적기
- 운영·공유 데이터에서 결제·환불·계정 삭제·실제 이용자에게 가는 발송, 남의 계정 본인인증
- 사용자의 브라우저·실물 폰에 시험 탭을 남기기, 그 브라우저를 자동 캡처로 통째로 찍기. 탭은 끝날 때 닫고 시작 전후 탭 수를 맞춘다(`references/execution.md` 「실물 안드로이드 폰」)
- 결과 파일(`results.jsonl`)을 손으로 고치기. 판정을 바꿀 때는 다시 `QA record`
- 여러 세션·서브에이전트가 같은 실행 폴더에 동시에 기록하기. 서브에이전트는 판정과 증거만 돌려주고 기록은 메인이 한다
- 세션을 넘길 때 절차를 인계서에 복사하기. `references/handoff.md`대로 상태만 적는다
