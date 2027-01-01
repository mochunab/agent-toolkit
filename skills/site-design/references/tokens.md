# 토큰 & 생성 규칙

> AI가 "기존 값을 안 어기는" 수준을 넘어 **처음부터 재현 가능한 시스템을 생성**하게 하는 규칙. 색·타입·간격을 임의로 찍지 말고 아래 생성 규칙에서 도출.
> 자매 문서: [원칙](./principles.md) · [체크리스트](./checklist.md)

---

## 1. 토큰 아키텍처 (구조)

### 3-tier 계층
원시 → 의미 → 컴포넌트. **UI에선 의미·컴포넌트 토큰만 참조한다.**

```
primitive   color.blue.500       = #3798FA   ← 팔레트 원시값. 직접 쓰지 마라
semantic    color.text.danger    = {color.red.500}   ← 용도. UI는 여기서부터
component    button.bg.primary    = {color.action.default}   ← 컴포넌트 전용
```
- 출처: [Atlassian Design Tokens](https://atlassian.design/foundations/tokens/design-tokens) · [token tier system](https://designsystemproblems.com/token-management/token-tier-system/)
- 이유: 다크모드·테마 전환을 **의미 토큰 1개 교체**로 처리. AI가 raw 값을 흩뿌리면 테마에서 무너짐.

### DTCG 표준 포맷 (W3C, 2025.10 안정)
```json
{ "color": { "danger": {
  "$value": "{color.red.500}",
  "$type": "color",
  "$description": "에러·경고 표면/텍스트"
}}}
```
- 필수 `$value`·`$type`, 선택 `$description`. 참조는 `{group.token}`. `$` 접두사 예약, 이름에 `{}`·`.` 금지.
- 출처: [designtokens.org/tr/drafts/format](https://www.designtokens.org/tr/drafts/format/)
- 이유: Style Dictionary·Figma Variables 등과 상호운용. 임의 JSON 금지.

### 하드코딩 금지 (AI 최다 위반)
> "색이 맞아 보인다"는 이유로 토큰 고르지 마라. 용도에 맞는 의미 토큰만. raw hex/px 직접 삽입 금지.
- 출처: [Atlassian](https://atlassian.design/foundations/tokens/design-tokens)

---

## 2. 색 (Color)

- **OKLCH로 ramp 생성** — `oklch(L C H)`. hue 간 명도 인지 균일(blue-500·yellow-500이 같은 단계서 같은 밝기). HSL ramp는 hue별 밝기가 튀어 "muddy". [evilmartians OKLCH](https://evilmartians.com/chronicles/exploring-the-oklch-ecosystem-and-its-tools)
- **역할(role) 매핑** — 시드 1색 → tonal palette(tone 0~100) → primary/on-primary/container 역할에 tone 배정 → 라이트·다크 일관 스킴 자동 도출. [Material 3 color roles](https://m3.material.io/styles/color/roles) · [material-color-utilities](https://github.com/material-foundation/material-color-utilities/)
- **강조색 1개 + 의미색 4개**(success/warning/error/info), 의미일 때만.
- **그레이 램프 = 틴트** — 순수 회색 말고 브랜드 색조로 **5–15% 밀기**.
- **가장 어두운 잉크 ≠ `#000`** — `#2A2A2A`류로 살짝 들기(순검정=딱딱, 살짝 든 값=고급).
- **대비 하한**(WCAG 2.2 AA): 본문 4.5:1 / 큰 텍스트·UI 요소 3:1. → [체크리스트 §D 접근성](./checklist.md)

---

## 3. 타이포 (Type)

- **모듈러 스케일** — base(16px) × 고정 비율. Minor Third 1.2 / Major Third 1.25 / Perfect Fourth 1.333. 비율↑ = 계층 대비↑. 임의 폰트 크기 금지, 한 비율에서 도출. [modular scale](https://imperavi.com/books/ui-typography/principles/modular-scale/)
- **폰트 ≤2종, superfamily 우선** — IBM Plex·Source·Noto 등 serif+sans 동일 설계. 다른 패밀리 섞을 땐 x-height·optical size 맞춤. [Adobe font pairing](https://adobe.design/ideas/three-secrets-to-font-pairing)
- **본문 line-height 1.5~1.75**, 줄 길이 45~75자(최적 66, 상한 80) → `max-width: 60~75ch`.
- **숫자:단위 = 2:1** (예: 48px 숫자 : 24px 단위).

---

## 4. 간격 (Spacing)

- **8pt 그리드 기본** — 8·16·24·32·40… margin/padding 전부 snap. line-height 등 세밀 단위는 **4pt 보조**. 짝수가 1.5x 디스플레이 half-pixel 깨짐 방지. [designsystems.com space](https://www.designsystems.com/space-grids-and-layouts/) · [Carbon spacing](https://carbondesignsystem.com/elements/spacing/overview/)
- **간격 계층**(근접성으로 그룹핑):

| 관계 | 간격 |
|---|---|
| 라벨 → 인풋 | 4–8px |
| 인풋 → 인풋 | 12–16px |
| 그룹 → 그룹 | 24–32px |

---

## 5. 모서리 · 그림자 · Elevation

### Radius
```css
:root { --radius-sm:8px; --radius-md:12px; --radius-lg:16px; --radius-full:9999px; }
```
- 성격 하나(각 0–4 / 부드러움 8–12 / 알약 9999) 통일.
- **중첩 라운드 법칙:** `안쪽 radius = 바깥 radius − 패딩` → 동심 코너.

### Shadow (레이어드, 단일 광원·단일 색조)
```css
:root { --shadow-md:
  0 1px 2px hsl(220 40% 20% / 0.08),
  0 2px 4px hsl(220 40% 20% / 0.08),
  0 4px 8px hsl(220 40% 20% / 0.08); }
```
- 광원 1개(좌상단), 한 스케일, 한 색조. 순검정 금지. 카드 그림자 **opacity ~4%**("눈에 보이면 이미 과함").

### Elevation 우선순위
- **톤(surface tint) 우선, 그림자는 보조.** 그림자는 초점 강조·겹침 분리에만.
- **다크모드:** 그림자 거의 안 보임 → 톤 기반 elevation(표면 밝게)으로 깊이. [M3 elevation](https://m3.material.io/styles/elevation)

---

## 6. 모션 토큰
duration를 계열로(`--motion-short/medium/long`), easing을 패밀리로(`--ease-standard/decelerate/accelerate`) 토큰화한다. 컴포넌트는 raw `ms`·`cubic-bezier` 직접 쓰지 말고 이 토큰만 참조.
**구체 수치·방향(진입/이탈)·접근성(reduced-motion)·상한은 → [체크리스트 §C 모션](./checklist.md) 단일 출처.**

---

## 7. 프로젝트 적용 — 값 출처 고정

위 "생성 규칙"은 **방법**을 정한다. 실제 **구체 값**은 프로젝트의 디자인 시스템 하나에서 가져온다(매 산출물 새로 생성 금지):
- 기존 디자인 시스템이 있으면 → 그 토큰을 단일 출처로 참조.
- 없으면 → §2~6 생성 규칙으로 토큰 1벌을 만들어 기준 파일로 고정한 뒤, 이후 전부 그것만 참조.
- 핵심: 브랜드색 1 + gray ramp + 의미색 4 · 타입 스케일 1(폰트≤2) · spacing 그리드 1 — 한 번 정하고 끝까지.
