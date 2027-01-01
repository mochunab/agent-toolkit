# 빌드 체크리스트

> 산출물마다 통과해야 할 항목. **생성 시점에만 박을 수 있는** 물리·상태·접근성 디테일이 대부분 — 사후 추가가 어렵다.
> 자매 문서: [원칙](./principles.md) · [토큰](./tokens.md)

---

## A. 정합성 8축 (축마다 값 1종)

| 축 | 규칙 | 위반 시 |
|---|---|---|
| 모서리 | 각(0–4) / 부드러움(8–12) / 알약(9999) 택1 | "두 제품 붙인 느낌" |
| 그림자 | 단일 광원·한 스케일·한 색조, opacity~4% | "태양이 둘인 장면" |
| 강조색 | 강조 1 + 의미색 4(의미일 때만) | 무엇도 액션으로 안 읽힘 |
| 간격 | 8pt 그리드 snap | "엉성함" |
| 아이콘 | 한 패밀리·한 fill·한 stroke | "겉도는" 느낌 |
| 타입 스케일 | 모듈러 스케일 1·폰트≤2 | 리듬 파괴 |
| 모션 | duration 세트 + easing 패밀리 1 | "다른 앱" |
| 컨트롤 높이 | 공유 높이 세트(예 40px) | 베이스라인 깨짐 |

**리듬·변주(정합성 위에 얹기):** 같은 카드 레이아웃 연속 2번 금지(히어로→그리드→차트), 정보 계층은 위→아래 작고 빽빽, 동일군 카드 N개 형태 ≥2종(KPI 4개=화살표2+바1+텍스트1). 변주도 **규칙으로** 명시.

---

## B. 상태 매트릭스 (P0 — 최다 누락)

**모든 인터랙티브·데이터 컴포넌트는 7상태 전수 설계.** LLM은 happy-path만 그려 실서비스에서 빈 화면으로 깨짐.

`hover · focus · active · disabled · loading · empty · error`

- **Empty** — 첫사용=온보딩+CTA, 검색없음=대안 제시. "데이터 없음" 단독 금지. [NN-g empty state](https://www.nngroup.com/articles/empty-state-interface-design/)
- **Loading** — 응답 3한계: 0.1s 즉각(인디케이터 불필요)/1s 사고유지/10s+ 진행바 필수. 1s미만 스켈레톤 생략, 2~10s 스켈레톤(실제 레이아웃 모사), 10s+ 진행바. [response times](https://www.nngroup.com/articles/response-times-3-important-limits/) · [skeleton](https://www.nngroup.com/articles/skeleton-screens/)
- **Error** — 무엇/왜+복구경로, 사용자 비난 금지, 입력값 보존, 빈 화면 대신 복구 UI. [error guidelines](https://www.nngroup.com/articles/error-message-guidelines/)
- **Optimistic UI** — 서버 확정 전 즉시 갱신(+롤백 필수).

---

## C. 모션

- **합성 속성만 애니메이션** — `transform`·`opacity`만. width/height/top/left/margin 금지(매 프레임 리플로우 → 저사양 끊김). [ibelick fixing-motion-performance](https://github.com/ibelick/ui-skills)
- **Duration** — 표준 200~300ms, 풀스크린 375~500ms, 진입 225·이탈 195(이탈 더 짧게), **400ms 초과 금지**, 피드백 100ms 내. [M1 motion](https://m1.material.io/motion/duration-easing.html)
- **Easing 방향** — 진입=decelerate(ease-out), 이탈=accelerate(ease-in), 양방향=standard. linear는 회전/진행바만.
- **prefers-reduced-motion** — 끄지 말고 대체(이동/스케일→fade). 의미전달 모션 유지, 장식·자동재생만 정지. [MDN](https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-reduced-motion)
- **의미 vs 장식** — shared axis로 공간/계층 전달. 장식 모션 배제.
- **인터랙션 전환** — 호버·토글 같은 반응은 140~240ms, ease-out 계열(예 `cubic-bezier(0.22, 1, 0.36, 1)`). `transition: all`·`transition-all` 금지, 속성을 적는다. 제자리에서 둥실거리는 반복 루프 금지. [Gemini frontend-design](https://github.com/google-gemini/demolab/blob/main/skills/gemini-frontend-design/SKILL.md)
- **스크롤 연출은 이야기 페이지에만** — 도구·뉴스·레시피·데이터 화면·사이드 메뉴는 기본 스크롤 그대로.

---

## D. 접근성 (대비 외)

- **색만으로 정보 전달 금지** — 에러=빨강+아이콘+문구, 필수=별표+"필수", 링크=색+밑줄. (WCAG 1.4.1 A) [use-of-color](https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html)
- **Focus visible** — 항상 보이는 인디케이터, ≥2px+대비 3:1, `outline:none` 단독 금지, 스티키 헤더가 포커스 요소 가리지 않기. (2.4.7/2.4.11) [focus-visible](https://www.w3.org/WAI/WCAG22/Understanding/focus-visible.html)
- **키보드** — 모든 인터랙티브 키보드 조작, 포커스 순서=읽기 순서, 양수 `tabindex` 회피, skip link를 DOM 첫 요소. [focus-order](https://www.w3.org/WAI/WCAG22/Understanding/focus-order.html)
- **터치 타깃** — 최소 24×24px(WCAG 2.5.8), 모바일 권장 44(iOS)/48dp(Android), 미달 시 24px 간격. [target-size](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html)
- **ARIA** — 네이티브 HTML 우선("No ARIA > bad ARIA"). icon-only 버튼 `aria-label`, 장식 아이콘 `aria-hidden`, 클릭 div는 `tabindex=0`+`onKeyDown(Enter/Space)`. [using-aria](https://www.w3.org/TR/using-aria/)
- **모달** — focus trap + Esc 닫기 + 초기 포커스 지정 + 닫을 때 트리거로 포커스 복원.

---

## E. 레이아웃

- **Breakpoint 표준 택1** — Tailwind(sm640/md768/lg1024/xl1280/2xl1536) 또는 Material(600/840/1200). [Tailwind responsive](https://tailwindcss.com/docs/responsive-design)
- **반응형 그리드** — 4col(mobile)/8col(tablet)/12col(desktop), gutter 16/24, margin 8 배수.
- **Gestalt 그룹핑** — proximity(그룹 내 간격↓ 간↑) → common region(경계/카드=최강 신호) → similarity. [common region](https://www.nngroup.com/articles/common-region/)
- **Optical alignment** — 재생 삼각형 등 비대칭 요소는 시각 무게 반대로 nudge(AI 최다 누락). [optical alignment](https://railsdesigner.com/mathematical-optical-alignment-design/)
- **동선** — 텍스트 밀집=F패턴, 랜딩=Z패턴. 장식 zigzag 금지.

---

## F. 폼 UX

- **placeholder ≠ 라벨** — 영구 라벨 항상 표시, placeholder는 예시 힌트만, `for`/`id` 연결. [placeholders](https://www.nngroup.com/articles/form-design-placeholders/)
- **라벨 top-aligned + 단일 컬럼** — 필드 바로 위, 한 행 한 필드. [multi-column 회피](https://baymard.com/blog/avoid-multi-column-forms)
- **인라인 에러** — 문제 필드 바로 아래, "무엇/왜/어떻게 고치는지" + 색+아이콘+텍스트, `aria-describedby`/`aria-invalid`/`aria-live` 연결. [errors-forms](https://www.nngroup.com/articles/errors-forms-design-guidelines/)
- **검증 타이밍** — 일반 필드는 blur 후(입력 중 조기검증 금지), 복잡 필드(비번)만 실시간. [inline validation](https://baymard.com/blog/inline-form-validation)
- **키보드/제출** — `type="tel/email"`·`inputmode="numeric/decimal"`, Enter 제출 지원, async 버튼은 로딩·비활성화로 더블 서브밋 차단.
- **파괴적 액션** — 확인 다이얼로그(제목=질문, 본문=결과, 버튼=동작 서술), 비가역 경고.

---

## G. 마이크로카피

- **버튼 = 동사+목적** — "확인/OK" 금지 → "저장"·"PDF 다운로드"(2~4단어). 다이얼로그는 "예/아니오" 대신 "삭제"/"취소". [ui-copy](https://www.nngroup.com/articles/ui-copy/)
- **front-loading** — 핵심 단어를 앞 2단어에. [first-2-words](https://www.nngroup.com/articles/first-2-words-a-signal-for-scanning/)
- **능동태 + 시스템 책임** — "연결이 불안정해요" ✅ ≠ "오류 발생" ❌. 사용자 비난 금지.
- **일관 용어** — 같은 개념 같은 단어(삭제/제거/지우기 혼용 금지).
- **voice 고정 / tone 가변** — 에러는 차분, 성공은 격려. 억지 유머 회피. [Mailchimp voice&tone](https://styleguide.mailchimp.com/voice-and-tone/)

---

## H. 물리 · 성능 (모바일)

- **입력 폰트 ≥16px** — iOS 자동 줌 방지.
- **CLS 방지** — 모든 `<img>`에 width/height, async 영역 `aspect-ratio`로 공간 예약, 미정 이미지는 치수 박힌 플레이스홀더.
- **`h-screen`(100vh) 금지 → `h-dvh`**, fixed 요소엔 `safe-area-inset`(주소창·노치 대응).
- **실측 검증** — 360/768/1280px에서 가로 스크롤·겹침·잘림 0.
- **화면을 직접 본다** — 데스크톱은 첫 화면과 스크롤 아래 섹션까지, 모바일은 390×844로 스크린샷을 찍어 본다. 한 줄 데스크톱 메뉴, 스크롤 뒤 헤더와 내용의 분리, 큰 제목 단어 잘림을 확인한다.

---

## I. 장식 UI · 카피 금지 (AI 생성 버릇)

밀어내기([원칙](./principles.md))의 구현 단계 점검표. AI가 주제와 상관없이 붙이는 장식이다. 프로젝트 디자인 시스템이 따로 정한 규칙이 있으면 그쪽이 우선한다. [Gemini frontend-design](https://github.com/google-gemini/demolab/blob/main/skills/gemini-frontend-design/SKILL.md)

- **제목 위 꼬리표 금지** — 섹션은 `<h1>`·`<h2>`로 바로 시작한다. eyebrow·kicker 라벨, 대문자 꼬리표, 「위치 · 회차 · 상태」식 줄을 제목 위에 얹지 않는다.
- **장식 칩·배지 금지** — 누를 수 없는 캡슐·네모 배지·분류 태그를 제목 위·이미지 위·카드 안에 달지 않는다. 메타 정보는 글자 위계로 전한다. 테두리·캡슐 모양은 누르는 컨트롤과 데이터 표의 실제 상태 칸에만 쓴다.
- **버튼 벽 금지** — 콘텐츠 섹션마다 주 버튼은 1개다. 주 버튼마다 보조 링크·고스트 버튼을 습관처럼 짝짓지 않는다. 모드·크기·필터 고르기는 버튼 묶음 대신 세그먼트 토글·탭·라디오·스위치·`<select>`로 한다.
- **카드 안 카드 금지** — 묶음은 여백·1px 구분선·바탕 틴트로 나눈다.
- **장식 번호·가짜 신호 금지** — 실제 순서가 아니면 `01`·`02`·`[01/04]`·로마 숫자를 제목 앞에 붙이지 않는다. 가짜 「LIVE」 점, 「SCROLL」 안내, 세로로 돌린 가장자리 글자도 쓰지 않는다.
- **본문 글자 크기 3단계** — 히어로 제목과 브랜드 로고 글자를 뺀 본문은 3단계까지다. 밀집 대시보드·표를 요청받았을 때만 4단계다. 하위 제목·버튼·라벨은 크기 대신 굵기·색·서체로 구분한다.
  - 숫자용 고정폭 폰트를 3번째 서체로 넣지 않는다. 본문 폰트에 `font-variant-numeric: tabular-nums` 를 쓴다(코드·문서·터미널 도구는 예외).
  - 첫 화면에 13px 미만 글자를 두지 않는다. 이어지는 문단과 목록은 같은 크기다(큰 첫 문단 `.lead` 금지).
  - 라벨·표 머리는 문장형으로 쓴다. 자간 넓힌 대문자 꼬리표를 쓰지 않는다. 큰 제목 자간은 `-0.02em`~`-0.05em`.
- **카피** — 무엇을 하고 어떻게 돕는지 바로 쓴다. 선언문, 군더더기(「원활한」「한 차원 높은」「새롭게 상상한」), 명사마다 형용사 겹치기를 쓰지 않는다.
  - 제목은 사양 숫자보다 혜택으로 쓴다: 「가벼운 몸체」 ✅ / 「2.6kg 본체」 ❌.
  - 제목을 `<br><em>` 기울임으로 쪼개지 않는다. 생성한 문구에 줄표(—)를 쓰지 않는다. 사용자가 준 문구는 그대로 둔다.

---

## 수치 레퍼런스 (한눈에)

| 항목 | 값 |
|---|---|
| 대비 | 본문 4.5:1 / 큰텍스트·UI 3:1 |
| 터치 타깃 | ≥24px(웹) · 44/48(모바일) |
| 입력 폰트 | ≥16px |
| 모션 duration | 표준 200–300ms · 풀스크린 375–500 · 상한 400(콘텐츠) · 피드백 ≤100 |
| 라인 길이 | 45–75자(66 최적) · `60–75ch` |
| line-height | 본문 1.5–1.75 |
| spacing | 8 그리드(4 보조) |
| breakpoint | 640/768/1024/1280/1536 (Tailwind) |
| 그림자 opacity | ~4% |
| focus ring | ≥2px · 대비 3:1 |
