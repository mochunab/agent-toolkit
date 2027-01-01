# site-design — AI가 만든 티가 나지 않는 사이트

AI에게 그냥 시키면 카페도 헬스장도 똑같은 모양으로 나온다. 이 스킬은 가게마다 어울리는 장면을 먼저 정하고, 사진을 넣고, 다른 에이전트에게 검사를 맡긴다.

![그냥 시킨 사이트 세 곳과 스킬로 만든 사이트 세 곳](assets/before-after.jpg)

같은 AI(Claude Sonnet)에게 같은 가게 정보를 주고 만들었다. 위는 한 줄로 부탁한 것이고 외부 사진은 쓰지 말라고 했다. 아래는 디자인 스킬, 그림 생성 도구, 검사 에이전트를 함께 쓴 것이다. 아래 세 곳은 이 스킬로 정리하기 전의 원본 지침으로 만들었다.

공개본인 이 스킬만 읽고 만든 꽃집은 아래와 같다. 왼쪽이 그냥 시킨 것, 오른쪽이 스킬로 만든 것이다. 이 시험에서 찾은 빠진 설명은 지침에 채워 넣었다.

![그냥 시킨 꽃집 사이트와 이 스킬로 만든 꽃집 사이트](assets/flower.jpg)

## 하는 일

1. **장면 정하기**: 이곳에만 어울리는 순간이나 물건 하나를 고르고, 색을 거기서 뽑는다.
2. **사진 넣기**: 도형과 이모지 대신 사진을 쓴다.
3. **만들기**: 색, 글자 크기, 간격을 한 벌만 정해 끝까지 쓴다.
4. **검사하기**: 만들지 않은 에이전트가 겹친 버튼, 흐린 글자, 흔한 배치를 찾는다.

## 필요한 것

- [Claude Code](https://code.claude.com/docs/en/overview). Codex에서는 확인하지 않았다.
- 사진: 가지고 있는 사진이나 그림 생성 도구. 둘 다 없으면 그림 AI에 붙여 넣을 문장을 써 준다.
- 선택: [impeccable](https://github.com/pbakaus/impeccable). 흐린 글자와 흔한 색을 찾는 무료 도구다. Node.js가 필요하다.

## 설치

아래 두 방법 중 하나만 쓴다.

### Claude Code 플러그인

```bash
claude plugin marketplace add mochunab/agent-toolkit
claude plugin install site-design@mochunab-tools --scope user
```

### 스킬 폴더 복사

```bash
git clone https://github.com/mochunab/agent-toolkit.git
mkdir -p ~/.claude/skills
cp -R agent-toolkit/skills/site-design ~/.claude/skills/
```

같은 이름의 스킬이 이미 있으면 먼저 비교하고 백업한다.

## 사용

새 대화를 열고 이렇게 요청한다.

```text
site-design 스킬로 우리 카페 첫 페이지를 만들어 줘.
이름은 골목온도, 대표 메뉴는 흑임자 크림라떼 6,000원이야. 사진은 photos 폴더에 있어.
```

이미 있는 사이트를 고칠 때:

```text
index.html 이 어디서나 본 것 같아. site-design 스킬로 고쳐 줘. 글 내용과 가격은 그대로 두고 전후를 보여 줘.
```

## 들어 있는 것

| 파일 | 내용 |
|---|---|
| [SKILL.md](SKILL.md) | 네 단계 순서와 쓰지 않는 모양 |
| [references/principles.md](references/principles.md) | 흔한 모양에서 벗어나는 방법 |
| [references/tokens.md](references/tokens.md) | 색, 글자, 간격을 정하는 규칙 |
| [references/checklist.md](references/checklist.md) | 상태, 접근성, 폼, 문구, 폰 화면 점검표 |
| [references/review.md](references/review.md) | 검사하는 에이전트에게 주는 문서 |

## 잘 안될 때

| 증상 | 해결 |
|---|---|
| 그래도 흔한 모양이다 | 「장면을 세 가지 제안하고 내가 고르게 해 줘」라고 부탁한다 |
| 그림 대신 도형이 나온다 | 사진을 폴더에 넣고 경로를 알려 준다 |
| 그림 속 글자가 깨진다 | 글자는 그림에 넣지 말고 HTML로 쓰라고 한다 |
| 스킬을 못 찾는다 | 새 대화를 연다. 폴더 이름이 `~/.claude/skills/site-design`인지 본다 |

## 제한

- 첫 페이지와 소개 페이지용이다. 회사 디자인 시스템이 있는 제품 화면과 대시보드에는 쓰지 않는다.
- AI로 만든 상품 사진은 실제 상품과 다르다. 공개하기 전에 실제 사진으로 바꾼다.
- 글꼴마다 상업 이용 조건이 다르다. 공개하기 전에 확인한다.
- 시험한 곳은 카페, 할 일 앱, 헬스장, 꽃집의 첫 페이지다. 그 밖의 업종은 확인하지 않았다.

## 출처와 라이선스

직접 제작한 지침이며 [MIT](https://github.com/mochunab/agent-toolkit/blob/main/LICENSE)로 배포한다. 원칙과 점검표는 [Anthropic frontend-design](https://github.com/anthropics/skills/tree/main/skills/frontend-design), [Gemini frontend-design](https://github.com/google-gemini/demolab/blob/main/skills/gemini-frontend-design/SKILL.md), W3C, Nielsen Norman Group 등의 공개 자료를 참고해 우리말로 정리했다. 항목마다 링크가 있다. 예시 사이트의 가게는 지어낸 곳이고 사진은 그림 AI로 만들었다.
