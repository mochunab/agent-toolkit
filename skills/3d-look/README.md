# 3d-look — 3D 장면을 그럴듯하게

AI로 만든 3D가 납작하고 장난감처럼 보일 때, 모양은 그대로 두고 빛, 공기, 칠을 고치는 스킬이다. 시험한 값과 Blender 도구 3개가 들어 있다.

![같은 로봇에 배경, 빛, 흠집을 차례로 넣은 화면](assets/steps.jpg)

네 장 모두 로봇 모양과 카메라가 같다. 배경, 빛, 흠집만 차례로 넣었다. 빛을 켤 때 가장 크게 달라진다.

## 들어 있는 것

| 도구 | 하는 일 |
|---|---|
| `scripts/blender_night.py` | 고르게 밝은 장면을 노란 전등 하나와 파란 뒷빛으로 바꾼다 |
| `scripts/blender_wear.py` | 새것 같은 칠에 벗겨진 자국, 때, 얼룩을 입힌다 |
| `scripts/blender_haze.py` | 먼 곳을 하늘색으로 흐려 깊이를 만든다. 세기별로 한 장씩 찍는다 |
| `scripts/hair_mix.py` | 헬멧 같은 3D 머리카락에서 위는 원래 머리를 남기고 지정한 높이 아래만 가닥으로 바꾼다 |
| `scripts/walk_check.py` | 3D 걷기 동작(`.fbx`·`.glb`·`.blend`)을 실제 여성 7명 범위(10항목)로 재고 `--fix`로 과장된 흔들림·발 폭을 줄인다 |
| `scripts/sheet.py` | 그림 여러 장에 이름을 붙여 한 장으로 모은다 |
| `assets/walk_women.npz` | 보통 여성 7명(52회 양발 걸음)의 평균 걸음 데이터 ([Van Criekinge 외 2023](https://doi.org/10.6084/m9.figshare.24192480.v1), CC0) |
| `references/blender.md` | 역광, 손떨림, 모션 블러, 필름 톤, 후처리 순서와 시작값. 해 보고 버린 것도 적었다 |
| `references/photo.md` | 플라스틱 같은 사람 캐릭터의 겉을 사진처럼 바꾸는 순서와 주문글. 바로 돌리는 코드는 없고, 에이전트가 읽고 그 모델에 맞게 짠다. 그림 AI가 따로 필요하다 |
| `references/hair.md` | 헬멧 같은 3D 머리를 가닥으로 고치는 순서, 값, 함정. 무료 도구 [AnyHair](https://github.com/baitouwuya/any-hair)(Apache-2.0)가 따로 필요하다 |
| `references/walk.md` | 거들먹거리는 3D 걸음을 보통 사람 10항목 범위로 검사·보정하는 순서와 함정 |
| `references/threejs.md` | three.js 연필·수채 그림책 화면에서 쓰는 거리 안개와 저녁빛 |

![도구 두 개를 차례로 돌린 화면](assets/tools-example.jpg)

위 그림은 밋밋한 장면에 `blender_night.py`와 `blender_wear.py`를 기본값으로 돌린 결과다.

## 필요한 것

- [Blender](https://www.blender.org/download/) 5 이상. macOS의 Blender 5에서 EEVEE로 확인했다 (`hair_mix.py`는 Blender 5.3 Cycles, `walk_check.py`는 Blender 5.3 Workbench, 모두 macOS Apple 칩에서 확인)
- `hair_mix.py`만 [AnyHair](https://github.com/baitouwuya/any-hair/releases) `.whl` 파일을 받아 폴더에 풀어 쓴다 (`references/hair.md` 참고)
- `sheet.py`만 Python 3.10 이상과 Pillow가 필요하다: `python3 -m pip install pillow`

## 설치

아래 두 방법 중 하나만 쓴다.

### Claude Code 플러그인

```bash
claude plugin marketplace add mochunab/agent-toolkit
claude plugin install 3d-look@mochunab-tools --scope user
```

### 스킬 폴더 복사

```bash
git clone https://github.com/mochunab/agent-toolkit.git
mkdir -p ~/.claude/skills
cp -R agent-toolkit/skills/3d-look ~/.claude/skills/
```

Codex는 `~/.claude/skills/` 대신 `~/.codex/skills/`에 복사한다. 같은 이름의 스킬이 이미 있으면 먼저 비교하고 백업한다.

설치 뒤 새 대화를 열고 이렇게 요청한다.

```text
이 Blender 장면이 장난감처럼 보여. 모양은 그대로 두고 3d-look 스킬로 빛부터 고쳐 줘. 전후를 나란히 보여 줘.
```

## 직접 실행하기

에이전트 없이도 쓸 수 있다. 받은 저장소 폴더에서 실행한다. **원래 `.blend`는 바뀌지 않는다.**

```bash
cd agent-toolkit
S=skills/3d-look/scripts
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender     # macOS 기본 위치

# 1. 빛: before.png 와 after.png 가 나온다. Robot 은 모델의 물체 이름
"$BLENDER" -b scene.blend -P $S/blender_night.py -- --target Robot --out look

# 마음에 들면 새 파일로 저장한다
"$BLENDER" -b scene.blend -P $S/blender_night.py -- --target Robot --save scene_night.blend

# 2. 칠: 칠한 재질 이름만 적는다. 눈, 화면, 유리는 뺀다
"$BLENDER" -b scene_night.blend -P $S/blender_wear.py -- --mats Cream,Orange --out look_wear
```

자주 쓰는 옵션

| 옵션 | 도구 | 뜻 |
|---|---|---|
| `--side left` | night | 전등을 왼쪽에 둔다. 파란 빛은 반대쪽으로 간다 |
| `--lamp` `--blue` `--fill` | night | 빛마다 세기 배수. 기본 1 |
| `--wear` | wear | 낡은 정도. 0.5는 잘 관리한 물건, 1은 폰 화면에서 보이는 정도, 1.6은 폐품 |
| `--size` | wear | 물체 높이. 비우면 스스로 잰다. 무늬가 너무 크거나 작을 때 적는다 |
| `--pct 40` | 모두 | 작게 찍어 빨리 본다 |

안개 도구의 사용법은 [references/blender.md](references/blender.md)의 「거리 안개」에 있다.

## 오류 해결

| 증상 | 해결 |
|---|---|
| `no object named …` | 뒤에 나오는 물체 이름 중에서 골라 `--target`에 적는다 |
| `the scene has no active camera` | 장면에 카메라를 넣고 활성 카메라로 정한다 |
| 파란 테두리가 안 보인다 | 모델 바로 뒤에 벽이 있으면 파란 빛이 벽 속에 들어간다. `--save`로 저장한 뒤 `Back blue`를 앞으로 옮긴다 |
| 여전히 고르게 밝다 | 스스로 빛나는(Emission) 큰 물체가 있는지 본다. 이 도구는 전등과 배경빛만 끈다 |
| 물체가 분홍색이다 | `.blend`를 다른 폴더로 옮겨 재질 그림을 못 찾는 것이다. 제자리에서 연다 |

## 제한

- 모양과 비율은 고치지 않는다. 그 검사는 [3d-qa](../3d-qa/README.md)가 한다.
- 실사에 가까운 3D용이다. 그림책이나 셀 애니 화면에 쓰면 그림체가 깨진다.
- 사람 피부에는 `blender_wear.py`를 쓰지 않는다. 살은 `references/photo.md`의 방법으로 고친다.
- 빛·칠·안개 도구는 EEVEE(macOS)에서만, `hair_mix.py`는 Cycles(macOS Apple 칩)에서만 확인했다. Windows, Linux에서는 실행해 보지 않았다.

## 라이선스

직접 제작한 코드와 문서이며 [MIT](https://github.com/mochunab/agent-toolkit/blob/main/LICENSE)로 배포한다. Blender, Pillow, AnyHair는 포함하지 않으며 각 프로젝트의 라이선스(AnyHair는 Apache-2.0)를 따른다. `assets/walk_women.npz`는 [Van Criekinge 외 2023](https://doi.org/10.6084/m9.figshare.24192480.v1)의 CC0 보행 데이터 중 21~25세 여성 7명 평균을 가공한 CC0 자료다. 예시 화면의 나무, 벽 재질과 소품은 [Poly Haven](https://polyhaven.com)의 CC0 자료다.

에이전트용 지침은 [SKILL.md](SKILL.md)에 있다.
