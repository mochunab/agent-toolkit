# anime-3d-character — 캐릭터 그림으로 애니 3D 캐릭터 만들기

정면·옆·뒤가 있는 캐릭터 그림을 AI 에이전트에게 주면, 원화처럼 색칠되고 움직이는 3D 모델을 코드로 만들게 하는 스킬이다. Blender는 쓰지 않는다.

**[브라우저에서 바로 보기: 캐릭터 1호 데모](https://character-demo.pages.dev/anime01/)** (약 13MB를 받는다)

[![캐릭터 1호. 3D 모델을 앞, 얼굴 가까이, 뒤에서 본 모습](assets/hero.jpg)](https://character-demo.pages.dev/anime01/)

아래는 위 줄이 원화, 아래 줄이 이 스킬로 만든 3D 모델이다.

![원화와 3D 모델을 같은 크기로 비교한 그림. 정면, 옆, 뒤](assets/compare.jpg)

**먼저 알아둘 것**

- 그림을 넣으면 저절로 나오는 도구가 아니다. 머리카락과 옷은 에이전트가 그림을 재서 새로 짠다. 중간 결과를 보고 고쳐 달라고 말해 줄 사람이 필요하다.
- 끝까지 만들어 본 캐릭터는 하나뿐이다. 긴 머리, 재킷, 주름치마 차림이고 약 9시간 걸렸다. 사용자의 답을 기다린 시간도 들어 있다. **다른 캐릭터에서 같은 품질이 나오는지는 확인하지 않았다.**

## 나오는 것

| 파일 | 내용 |
|---|---|
| GLB | 색칠한 3D 모델 파일. Blender 같은 3D 프로그램에서 여는 형식이다. 몸, 손가락, 머리카락, 치마의 뼈와 얼굴 모양 21가지가 들어 있다 |
| 뷰어 HTML | 두 번 누르면 브라우저에서 열린다. 표정, 걷기, 손 흔들기, 바람을 켜고 끈다 |
| 10초 영상 | 동작과 표정. 원할 때만 만든다 |

머리카락과 치마의 흔들림, 걷기, 윤곽선은 뷰어가 계산한다. GLB만 다른 프로그램에서 열면 나오지 않는다.

## 필요한 것

- macOS. 다른 시스템에서는 돌려 보지 않았다. 윈도우에서는 일부 명령이 멈출 것으로 본다.
- [uv](https://docs.astral.sh/uv/), Node.js 20 이상, C 컴파일러(`xcode-select --install`), Python 3.12 이상
- 영상을 찍을 때만: Chrome, `ffmpeg`
- 이미지 모델. 에이전트가 3D를 14방향에서 찍은 밑그림을 만들면, 이미지 모델이 원화처럼 다시 칠한다. 밑그림과 원화 두 장을 한 번에 받을 수 있어야 한다. 명령으로 부르지 못하는 서비스면 **사용자가 웹에 14번 올리고 결과를 내려받는다.** 실패한 그림은 다시 뽑는다. 예시는 나노바나나 3으로 칠했고 **다른 모델은 시험하지 않았다.**
- 캐릭터 그림. 정면, 옆, 뒤 전신이 **한 장에** 같은 크기로 나란히 있고, 팔이 몸에서 조금 떨어진 무표정 그림이 좋다. 예시는 1344×756이었다. 이런 그림이 없으면 에이전트에게 시안부터 뽑아 달라고 한다.
- 그림을 쓸 권리. 칠하는 단계에서 그림이 이미지 모델 회사로 전송된다.
- 비용은 재지 않았다. Claude 사용량이 많이 들고, 이미지 모델 요금은 서비스마다 다르다.

## 설치

아래 두 방법 중 하나만 쓴다.

### Claude Code 플러그인

```bash
claude plugin marketplace add mochunab/agent-toolkit
claude plugin install anime-3d-character@mochunab-tools --scope user
```

### 스킬 폴더 복사

```bash
git clone https://github.com/mochunab/agent-toolkit.git
mkdir -p ~/.claude/skills
cp -R agent-toolkit/plugins/anime-3d-character/skills/anime-3d-character ~/.claude/skills/
```

Codex는 `~/.claude/skills/` 대신 `~/.codex/skills/`에 복사한다. 같은 이름의 스킬이 이미 있으면 먼저 비교하고 백업한다.

## 쓰는 법

새 대화를 열고 그림과 함께 요청한다.

```text
이 캐릭터 그림으로 애니 3D 캐릭터를 만들어줘. anime-3d-character 스킬을 써.
```

에이전트가 키, 면 개수, 이미지 모델 같은 것을 먼저 묻는다. 그다음 상반신을 색칠까지 끝내서 보여 준다. 통과시키면 전신, 뼈, 표정, 동작으로 넘어간다.

## 설치 확인하기

캐릭터 그림 없이도 예시 캐릭터를 만들어 볼 수 있다. 약 3분 걸린다. 플러그인으로 설치했으면 에이전트에게 「anime-3d-character 스킬의 예시 캐릭터를 만들어 줘」라고 한다. 직접 하려면 아래를 실행한다.

```bash
git clone https://github.com/mochunab/agent-toolkit.git
python3 agent-toolkit/plugins/anime-3d-character/skills/anime-3d-character/scripts/new_character.py --check
python3 agent-toolkit/plugins/anime-3d-character/skills/anime-3d-character/scripts/new_character.py ~/my-character --name mychar
cd ~/my-character
uv run --no-project --with pillow --with numpy python body/fit_body.py body/fitted
uv run --no-project --with pillow --with numpy python export.py
open out/mychar_viewer.html
```

이때 나오는 색은 위 그림보다 단순하다. 원화풍 색은 이미지 모델로 칠한 뒤에 나온다. 칠하는 데 쓴 그림 파일은 이 저장소에 없다.

## 오류 해결

| 증상 | 해결 |
|---|---|
| `MISSING`이 나온다 | 그 줄의 프로그램을 설치하고 다시 돌린다 |
| `is not empty` | 비어 있거나 없는 폴더를 적는다. 기존 파일은 덮어쓰지 않는다 |
| `export.py`가 `max() iterable argument is empty`로 멈춘다 | 몸 파일이 미리보기용(`low`)이다. `body/fit_body.py body/fitted`를 다시 돌린다 |
| `render/aligned.py`가 FAIL을 낸다 | 밑그림과 칠한 그림을 겹쳐 본다. 머리나 옷의 윤곽이 옮겨졌으면 다시 뽑는다. 윤곽이 같으면 그대로 쓴다. 색이 고른 뒷머리와 흰 양말이 그런 경우다 |
| `is not square` | 이미지 모델에 1:1 비율로 다시 요청한다 |
| `Chrome not found` | 환경변수 `CHROME`에 실행 파일 경로를 넣는다 |

## 출처와 라이선스

- 이 스킬의 문서와 코드는 [MIT](https://github.com/mochunab/agent-toolkit/blob/main/LICENSE)다.
- 얼굴 맞추기 도구와 기본 몸은 toyxyz의 [Anime-Character-AI-Guide](https://github.com/toyxyz/Anime-Character-AI-Guide)다. 저장소에 넣지 않고 새 캐릭터를 시작할 때 원저장소에서 내려받는다. 코드는 MIT, 몸과 문서는 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)이다. 만든 모델에는 이 몸이 들어 있으므로, **공개하거나 팔 때 toyxyz와 라이선스를 적고 고친 내용을 밝힌다.**
- 데모와 위 그림 속 모델도 toyxyz의 기본 몸을 고쳐 만들었다. 비율, 얼굴, 옷, 머리를 바꿨다.
- 걸음 기록은 [Van Criekinge 외 2023](https://doi.org/10.6084/m9.figshare.24192480.v1)에서 여성 7명의 평균을 낸 것이다. CC0다.

에이전트용 지침은 [SKILL.md](skills/anime-3d-character/SKILL.md)에 있다.
