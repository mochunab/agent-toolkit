# Agent Toolkit

mochunab이 공유하는 에이전트 스킬·플러그인·MCP 서버·가이드 모음. 각 항목의 폴더에서 설치와 사용 안내를 확인한다.

## 도구별 안내

| 항목 | 하는 일 | 설치·사용 문서 |
|---|---|---|
| Aside Browser | 로그인된 브라우저 조작, MCP 연결 확인, exec/repl 선택 | [Aside README](skills/aside-browser/README.md) |
| Semble MCP | BM25·의미 검색 기반 코드 검색과 의존 관계 분석 | [Semble README](mcp/semble/README.md) |
| Mac 앱 테스트 자동화 | Android ADB·iPhone 미러링·Computer Use 설치와 테스트 절차 | [Mac 앱 테스트 README](guides/mac-app-test-automation/README.md) |
| HWP (.hwpx) | 한컴 오피스 없이 hwpx 읽기·마크다운 변환·관공서 양식 채우기 | [HWP README](plugins/hwp/README.md) |
| Security Gate | 증거 기반 보안 점검, 검사 실패·미검증 시 배포 중단, 보안 규칙 자동 적용, 시크릿 노출·공개 저장소·보호 파일 차단 훅 | [Security Gate README](plugins/security-gate/README.md) |
| Plain Writer (쉬운 글쓰기) | 메시지·이메일·공지·문의·보고서 같은 한국어 글을 결론 먼저, 짧고 구체적으로 쓰거나 고침 | [Plain Writer README](plugins/plain-writer/README.md) |
| 상세페이지 | 판매 방식·채널(스마트스토어·쿠팡·자사몰 등)에 상관없이 상품 상세페이지 초안 → 11개 섹션 HTML → 섹션별 PNG(기본 860px, 폭 변경 가능) + 문구·숫자 검사 | [상세페이지 README](plugins/detail-page/README.md) |
| 위탁판매 콘텐츠 | 상세페이지를 30초 세로 홍보영상(HTML→mp4)으로 만드는 스킬 + 가이드·레슨런·템플릿. 상세페이지 플러그인과 함께 설치 | [위탁판매 콘텐츠 README](plugins/consignment-content/README.md) |
| QA Flow (AT·FV·RT 테스트 흐름) | 인수·기능 전체·회귀 테스트를 고르는 대로 진행. PRD 없이도 코드·이슈로 영향 범위를 찾아 TC 작성, 대본 우선 실행, 판정 등급 기록, 결과지 | [QA Flow README](plugins/qa-flow/README.md) |
| Photo Watermark Remover | 같은 반투명 로고가 찍힌 사진 여러 장에서 투명도·색 모델을 추정해 생성형 AI 없이 원본을 복원하는 Python CLI 도구 | [Photo Watermark README](tools/photo-watermark/README.md) |
| 3D QA (3D 모델 시각 검수) | 기준 그림과 3D 렌더의 실루엣 겹침률·비율 오차를 재고, 수정 전후 히트맵으로 고치지 않은 부위가 바뀌면 경고 (OpenCV) | [3D QA README](skills/3d-qa/README.md) |
| 3D Look (3D 빛·칠·깊이) | 납작하고 장난감 같은 3D 장면을 모양은 그대로 두고 노란 전등 하나와 파란 뒷빛, 낡은 칠, 거리 안개로 고침. 사람 캐릭터 사진 입히기·헬멧 머리 고치기·과장된 걸음 검사·보정 도구(CC0 보행 데이터 포함)도 있음 (Blender, three.js 일부) | [3D Look README](skills/3d-look/README.md) |
| Site Design (AI 티 안 나는 사이트) | 가게에만 어울리는 장면을 정하고, 도형 대신 사진을 넣고, 다른 에이전트가 검사해 첫 페이지를 만들거나 고침 | [Site Design README](skills/site-design/README.md) |
| 애니 3D 캐릭터 (anime-3d-character) | 정면·옆·뒤 캐릭터 그림으로 색칠되고 움직이는 3D 모델(GLB·브라우저 뷰어)을 에이전트가 코드로 만드는 순서와 예시 코드. Blender 불필요, macOS에서만 확인. [데모 보기](https://character-demo.pages.dev/anime01/) | [애니 3D 캐릭터 README](plugins/anime-3d-character/README.md) |

공유할 때는 필요한 항목의 폴더 주소만 전달하면 된다. 도구는 각각 설치한다. Mac 앱 테스트 자동화는 실행 코드가 없는 문서 묶음이며, 필요한 외부 도구는 해당 가이드를 따라 설치한다. `agent-toolkit@mochunab-tools` 플러그인이 제공하는 것은 **Aside 스킬**이며, MCP 서버를 한꺼번에 설치하지 않는다. 보안 스킬·에이전트·훅·규칙은 별도 플러그인 `security-gate@mochunab-tools`로 설치한다. HWP 스킬도 독립 플러그인 `hwp@mochunab-tools`로 설치한다. 상세페이지 스킬은 독립 플러그인 `detail-page@mochunab-tools`로 설치한다. 홍보영상 스킬은 `consignment-content@mochunab-tools`이며 `detail-page`와 함께 설치한다. 쉬운 글쓰기 스킬은 독립 플러그인 `plain-writer@mochunab-tools`로 설치한다. QA 흐름 스킬은 독립 플러그인 `qa-flow@mochunab-tools`로 설치한다. 3D 검수 스킬은 독립 플러그인 `3d-qa@mochunab-tools`로, 3D 빛·칠 스킬은 `3d-look@mochunab-tools`로 설치한다. 사이트 디자인 스킬은 `site-design@mochunab-tools`로 설치한다. 애니 3D 캐릭터 스킬은 독립 플러그인 `anime-3d-character@mochunab-tools`로 설치한다. Photo Watermark Remover는 플러그인이 아닌 독립 Python CLI 도구이며 해당 폴더만 받아 실행한다.

## 공유 주소

- [Aside Browser 안내](https://github.com/mochunab/agent-toolkit/tree/main/skills/aside-browser)
- [Semble MCP 안내](https://github.com/mochunab/agent-toolkit/tree/main/mcp/semble)
- [Mac 앱 테스트 자동화 안내](https://github.com/mochunab/agent-toolkit/tree/main/guides/mac-app-test-automation)
- [HWP 안내](https://github.com/mochunab/agent-toolkit/tree/main/plugins/hwp)
- [Security Gate 안내](https://github.com/mochunab/agent-toolkit/tree/main/plugins/security-gate)
- [Plain Writer 안내](https://github.com/mochunab/agent-toolkit/tree/main/plugins/plain-writer)
- [상세페이지 안내](https://github.com/mochunab/agent-toolkit/tree/main/plugins/detail-page)
- [위탁판매 콘텐츠 안내](https://github.com/mochunab/agent-toolkit/tree/main/plugins/consignment-content)
- [QA Flow 안내](https://github.com/mochunab/agent-toolkit/tree/main/plugins/qa-flow)
- [Photo Watermark Remover 안내](https://github.com/mochunab/agent-toolkit/tree/main/tools/photo-watermark)
- [3D QA 안내](https://github.com/mochunab/agent-toolkit/tree/main/skills/3d-qa)
- [3D Look 안내](https://github.com/mochunab/agent-toolkit/tree/main/skills/3d-look)
- [Site Design 안내](https://github.com/mochunab/agent-toolkit/tree/main/skills/site-design)
- [애니 3D 캐릭터 안내](https://github.com/mochunab/agent-toolkit/tree/main/plugins/anime-3d-character)

## 라이선스

이 저장소의 직접 제작 지침·가이드·템플릿·Semble MCP 래퍼·패키징은 [MIT](LICENSE)로 배포한다. 외부 도구는 각 프로젝트에서 설치하며, 출처와 이용 조건은 해당 자산의 README를 따른다. Security Gate의 일부 체크리스트는 MIT 라이선스의 ECC에서 가져왔으며 고지는 [THIRD_PARTY_NOTICES](plugins/security-gate/THIRD_PARTY_NOTICES.md)에 있다.

개인 인증 파일, 브라우저 데이터와 사용자별 MCP 설정은 포함하지 않는다.
