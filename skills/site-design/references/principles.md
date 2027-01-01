# 원칙: 흔한 모양에서 벗어나기

> 왜 AI UI가 어색한지, 그걸 고치는 메타 원칙, 그리고 "일관되지만 generic한" 함정을 깨는 법.
> 자매 문서: [토큰](./tokens.md) · [체크리스트](./checklist.md)
> 출처 글: [AI UI가 어색한 이유와 한 가지 원칙](https://dev.to/kiwibreaksme/aiga-mandeun-uiga-eodinga-eosaeghan-iyu-geurigo-geugeol-gocineun-han-gaji-weoncig-5e4p) · [디자이너 없이 토스급 UI](https://dev.to/kiwibreaksme/dijaineo-eobsi-baibeukodingeuro-toseugeub-ui-mandeuneun-beob-5c0g) (kiwibreaksme)

---

## 한 줄 진단

AI UI가 어색한 건 **부품이 못생겨서가 아니라 부품끼리 안 맞아서**다.
LLM은 UI를 **국소적으로(locally)** 생성한다 — 각 컴포넌트가 학습 데이터의 평균값으로 회귀하니 전체를 묶는 결정의 연속성이 없다 → 정합성(coherence) 붕괴.

> "부품들이 서로 안 맞는 겁니다. 그리고 한번 보이기 시작하면, 다시는 안 보이게 할 수가 없어요."

---

## 메타 원칙

> **디자인 축마다 값(또는 패밀리) 하나만 정하고, 토큰으로 박아서, 어디서나 적용한다.**
> = "모서리를 각지게 했으면 다 각지게 가야지. 끝까지."

사람 디자이너는 결정 몇 개를 머리에 들고 끝까지 적용한다. AI엔 그 연속성이 없으니 **제약을 토큰으로 명시 강제**한다. → 토큰 구조·생성 규칙은 [토큰](./tokens.md), 축별 체크는 [체크리스트](./checklist.md).

---

## ⚠️ 정합성만으론 부족하다 — 3개의 직교 축

정합성(축마다 같음)은 산출물을 **내부적으로 일관**되게 만들 뿐. 그것만 지키면 **"일관되게 generic한" UI**가 나온다. 기준는 직교하는 세 축을 함께 강제한다:

| 축 | 무엇 | 어디 |
|---|---|---|
| **정합성** | 내부 일관성 (값 통일) | [체크리스트 §A 8축](./checklist.md) + [토큰](./tokens.md) |
| **밀어내기** | 디폴트 분포에서 탈출 (de-generic) | ↓ 이 문서 |
| **필수 탑재** | 생성 시점에만 박히는 물리·상태·a11y | [체크리스트 §B~H](./checklist.md) |

---

## 밀어내기 (De-genericize)

AI 기본 미감은 주제 불문 한 점으로 수렴한다. 의도적으로 분포를 밀어내야 한다.

- **안티패턴 네거티브 리스트** — 피할 패턴을 명시(부정형으로). 트랜스포머는 추론 시 부정을 실제 수행 → 해당 패턴 확률 가중치↓. 막연한 "예쁘게"보다 강력. [prg.sh purple gradient](https://prg.sh/ramblings/Why-Your-AI-Keeps-Building-the-Same-Purple-Gradient-Website)
- **전형적 AI 룩 거부** — 주제와 무관하게 나오면 거부: ①Inter/Roboto + 흰 배경 + 보라 그라데이션 + 아이콘 3박스 ②크림 배경+세리프+테라코타 ③near-black+단일 네온 ④신문형 헤어라인. [Anthropic frontend-design](https://github.com/anthropics/skills/tree/main/skills/frontend-design)
- **AI 기본색 버릇 피하기** — 「장인·음식·따뜻한·빈티지」만 들어도 베이지·크림 + 녹·테라코타로 간다. 기술 주제면 어두운 회색 + 보라 네온으로 간다. 요청이 그 색을 콕 집지 않았으면 더 넓게 고른다: 대담한 색 블록, 짙은 숲·잉크·바다색, 차가운 돌·은색, 밝은 파스텔, 갤러리 흰색. [Gemini frontend-design](https://github.com/google-gemini/demolab/blob/main/skills/gemini-frontend-design/SKILL.md)
- **첫 화면은 형식에 맞춘다** — 뉴스·블로그·대시보드·문서·검색·도구·이력서는 히어로 배너 없이 바로 내용으로 연다. 진짜 기사·컨트롤·데이터를 화면 높이 배너 아래로 밀지 않는다.
  - 히어로가 맞는 페이지(브랜드·제품·스토어·행사·포트폴리오·긴 이야기)도 「왼쪽 제목 + 오른쪽 이미지」 반반 틀은 쓰지 않는다. 제목과 주 비주얼이 화면 폭 전체·가운데·깊이를 차지한다.
  - 히어로 보조 문구는 1~2줄(25단어 안쪽), 주 버튼은 1개. 히어로 바닥에 지표 3~4칸 줄을 붙이지 않는다.
- **첫 화면 기세를 바닥까지** — 둘째 화면부터 흔한 3열 카드 줄로 떨어지지 않는다. 색·표면·인터랙션의 공을 바닥글까지 유지한다. 장식 UI·카피 금지 목록은 [체크리스트 §I](./checklist.md).
- **극단 미학 1개 시드 강제 — "중립" 금지** — 모델은 안전한 중앙값을 고른다. brutalist/editorial/retro-futuristic 등 명시 시드로 분포를 한쪽으로 이동.
- **모티프/세계관 우선** — 비주얼 스펙 전에 정서적 모티프를 **서술적(비처방적)**으로 부여. 토큰은 "무엇을"만 정하고 "왜 그렇게 느껴져야 하나"를 안 줌. [visily generic 해법](https://www.visily.ai/blog/how-to-make-ai-designs-less-generic/)
- **signature element 한 곳 집중** — 대담함은 한 요소에만, 주변은 절제. "외출 전 액세서리 하나 빼기". 모든 게 강하면 위계 붕괴 → "노력형 AI" 티.
- **다중 변형 동시 생성** — 방향을 고르는 단계에서 서로 다른 3개를 글로 먼저 비교한다. 만드는 것은 고른 하나다. 첫 생성은 로컬 최댓값(디폴트)에 안착. [superdesign](https://github.com/superdesigndev/superdesign)

---

## 미학 영속화 · 검증

한 번 정한 미학을 코드처럼 고정하고, 디폴트 회귀를 잡는다. (디자인 고유 항목만.)

- **설치 가능한 단일 출처** — 디자인 시스템을 권고가 아니라 registry+CLI로 설치 가능한 단일 출처로(shadcn Open Code: 컴포넌트를 잠긴 추상 아닌 소유 코드로). 흩어지면 변형마다 일관성 붕괴. [ui.shadcn.com/docs/registry](https://ui.shadcn.com/docs/registry)
- **standing rules 파일화** — 확정 미학을 룰 파일(`.cursor/rules/*.mdc`)·스킬 문서에 박아 매 요청 재프롬프트 없이 영속. 룰은 ≤500줄·구체 예시·파일 참조(내용 복붙 금지). [cursor rules](https://docs.cursor.com/context/rules)
- **별도 세션 self-critique** — "이 디자인이 generic한 AI 산출물로 보이는 지점 3가지". 같은 모델 자기비판은 self-bias로 자기 출력 편애 → 분리해야 디폴트 회귀를 잡음. [Self-Refine](https://arxiv.org/abs/2303.17651)

---

> **결론: "예쁜 부품이 예쁜 UI를 만들지 않는다. 서로 맞는 부품이 만든다."**
> 정합성으로 묶고(토큰·체크리스트 §A), 디폴트에서 밀어내고(밀어내기), 생성 시점에 물리·상태·a11y를 박는다(체크리스트 §B~H). 세 축을 함께 강제할 때 AI가 "재현 가능한 좋은 디자인"을 생성한다.
