# 07 기록 · 09 결과지 · 되돌아가기

## 판정 등급

PASS를 근거에 따라 나누고, PASS가 아닌 것을 PASS로 적지 않는다.
대체 근거로 판정하거나 일부만 본 것을 PASS로 적으면, 리뷰에서 내려가고 결과 전체의 신뢰가 떨어진다.

| 등급 | `--grade` | 상태 | 언제 | 비고 |
|---|---|---|---|---|
| 실측 PASS | `measured`(기본) | PASS | 그 환경 실제 화면·데이터로 기대 결과를 모두 봄. 스크립트 포함 | 비고나 증거 중 하나는 **필수** |
| 대체 근거 PASS | `substitute` | PASS | 코드, 가짜 응답, 남이 찍은 캡처로 판정 | **필수**. 근거 종류. 「다시 볼 목록」에 오른다 |
| 일부 확인 | `partial` | PENDING | 기대 결과 중 일부만 봄 | **필수**. 본 것·못 본 것 |
| 갈음 | `proxy` | PENDING | 다른 환경·기기 결과로 대신 | **필수**. 어느 결과로, 누가 동의(날짜) |
| 막힘 | `blocked`(PENDING 기본) | PENDING | 데이터·권한·배포가 없어 못 봄 | **필수**. 막힌 이유 |
| FAIL | — | FAIL | 기대와 다름 | **필수**. `--issue` 권장 |
| 제외 | — | SKIP | 이번 범위에서 뺌 | **필수**. 이유 |

`qa.py`는 등급과 상태가 어긋나는 조합(「일부 확인」·「갈음」을 PASS로, 「대체 근거」를 PENDING으로)과 근거 없는 기록을 막는다. 일부만 보고 등급 없이 PASS로 적는 것까지는 알 수 없다. 등급은 판정한 쪽이 정직하게 고른다.

## 기록 명령

```bash
QA record <폴더> <ID> <PASS|FAIL|PENDING|SKIP> [옵션]
  --grade measured|substitute|partial|proxy|blocked
  --note "<한 줄>"           # 환경·근거·막힌 이유
  --evidence <경로>          # 여러 번 줄 수 있다. 실행 폴더 밖 파일은 evidence/로 복사해 저장
  --by script|agent|human    # 누가 실행했나. 기본 agent
  --checked                  # 스크립트 결과를 화면과 대조했다(첫 실행 검수)
  --issue <주소>             # FAIL이면 버그 이슈
  --gate-off "<이유>"        # 계획 관문을 넘을 때만
```

예:

```bash
QA record qa/2026-12-01-checkout FV-012 PASS --by script --checked --evidence evidence/FV-012.png --note "staging, chromium"
QA record qa/2026-12-01-checkout FV-014 PASS --grade substitute --note "대체 근거(가짜 응답) — 실제 쿠폰 만료는 못 만듦"
QA record qa/2026-12-01-checkout FV-020 PENDING --grade partial --note "일부만 확인 — 목록 반영은 봄, 알림 메일은 못 봄"
QA record qa/2026-12-01-checkout FV-031 PENDING --grade proxy --note "안드로이드 결과로 갈음 — 사용자 동의(12/1)"
QA record qa/2026-12-01-checkout FV-040 FAIL --issue https://github.com/<owner>/<repo>/issues/123 --note "할인 전 금액이 결제됨"
```

| 명령 | 하는 일 |
|---|---|
| `QA check <폴더>` | TC 목록 표 검사(ID 중복·형식), 계획 파일 상태, TC 문서에 없는 기록 |
| `QA summary <폴더>` | 기록 현황 한 줄. 등급별 숫자 |
| `QA todo <폴더>` | 미실행·FAIL·다시 볼 것·막힘 목록 |
| `QA report <폴더>` | `report.html`(캡처가 들어간 한 파일)과 `report.md` |

## 기록 규칙

- **판정 하나마다 바로** 기록한다. 모았다가 끝에 쓰면 그동안 진행 상황이 안 보이고, 세션이 끊기면 판정이 사라진다
- 묶음(계정 하나·화면 하나)이 끝날 때마다 `QA summary` 한 줄을 사용자에게 알린다
- 기록은 **메인 세션 한 곳**에서만 한다. 서브에이전트는 판정과 증거만 돌려준다
- `results.jsonl`은 덧붙이기만 하는 기록이다. 손으로 고치지 않는다. 같은 ID를 다시 기록하면 마지막 기록이 현재 판정이 되고, 앞 기록은 이력으로 남는다

## 09 결과지

```bash
QA report <폴더>
```

- `report.html`: 캡처가 파일 안에 들어가 그대로 보내도 보인다. 실패·대기 카드만 펼쳐 둔다. 캡처는 「캡처 N장」 안에 접혀 있다. 판정별로 거를 수 있다
- `report.md`: 저장소·PR에 올리기 좋은 형식. 캡처는 상대 경로로 건다
- 캡처는 `evidence/<ID>.png`, `<ID>-2.png` 이름이면 기록에 `--evidence`가 없어도 붙는다
- 맨 위 숫자가 `QA summary`와 같아야 끝이다
- 결과지에 「다시 볼 목록」(대체 근거·일부 확인·갈음)과 「관문을 넘은 기록」이 따로 나온다. 결과 리뷰 때 이 목록을 함께 넘긴다
- 결과를 PR로 남길 때는 `report.md`·`tc.md`·`impact.md`·`evidence/`를 올린다. `report.html`은 캡처가 많으면 수 MB라 저장소에 올리지 않는다

## 되돌아가기

| 경우 | 할 일 |
|---|---|
| A TC가 바뀜 | `tc.md`를 고친다 → `QA check`. 지운 TC의 기록은 지워지지 않고 「TC 문서에 없음」으로 집계에서 빠진다. 데이터가 바뀌면 `data-prep.md`도 고친다 |
| B 판정이 바뀜 | 새 판정을 이유와 함께 `QA record`로 다시 적는다 → `QA report`. 결과지만 고치지 않는다 |
| C 버그가 고쳐짐 | `QA todo`의 FAIL을 다시 돌린다 → 새 판정 기록 |
| D 다음 환경 | 새 실행 폴더를 `QA init`으로 만들고 04 계획부터. 이전 환경 결과로 대신할 TC는 「갈음」으로 적는다 |
