# 3d-qa — 3D 모델 시각 검수

AI로 3D 모델을 고칠 때 틀어진 비율과 엉뚱하게 바뀐 부위를 숫자와 색으로 보여 주는 스킬이다. Blender·Three.js 등 도구를 가리지 않는다. **렌더한 그림 파일**만 있으면 된다. 3D 파일을 직접 읽거나 고치지는 않는다.

![기준 그림과 3D 렌더 비교. 초록은 일치, 파랑은 기준에만 있음, 빨강은 3D에만 있음](assets/ref-example.png)

위 예시는 기준보다 머리가 작고 몸통이 넓은 모델이다. 겹침률은 65.6%, 높이/폭 비율 오차는 −24.6%로 나온다.

## 하는 일

| 모드 | 넣는 것 | 나오는 것 |
|---|---|---|
| `ref` | 기준 그림 1장 + 3D 렌더 1장 | 실루엣 겹침률(IoU), 높이/폭 비율 오차, 상·중·하단 폭 차이 |
| `sheet` | 기준과 렌더가 이미 붙어 있는 그림 1장 | 각도별로 잘라 `ref`와 같은 계측 |
| `diff` | 수정 전 폴더 + 수정 후 폴더 (또는 그림 한 쌍) | 뷰별 변화 비율, 히트맵, 고치지 않은 뷰가 바뀌면 `REGRESSION` 경고 |

모드마다 진단 그림을 1장 저장한다.

## 필요한 것

- Python 3.10 이상 (3.12와 3.15에서 실행해 확인했다)
- `opencv-python`, `numpy`, `pillow`

```bash
python3 -m pip install opencv-python numpy pillow
```

Homebrew 파이썬처럼 `externally-managed-environment` 오류가 나면 가상환경에 설치한다.

```bash
python3 -m venv ~/.venvs/3d-qa
~/.venvs/3d-qa/bin/python -m pip install opencv-python numpy pillow
export QA3D_PYTHON=~/.venvs/3d-qa/bin/python
```

`QA3D_PYTHON`을 지정해 두면, `python3`에 패키지가 없을 때 그 파이썬으로 바꿔 실행한다.

## 설치

아래 두 방법 중 하나만 쓴다.

### Claude Code 플러그인

```bash
claude plugin marketplace add mochunab/agent-toolkit
claude plugin install 3d-qa@mochunab-tools --scope user
```

이 스킬만 설치된다. 파이썬 패키지는 위 「필요한 것」대로 따로 설치한다.

### 스킬 폴더 복사

```bash
git clone https://github.com/mochunab/agent-toolkit.git
mkdir -p ~/.claude/skills
cp -R agent-toolkit/skills/3d-qa ~/.claude/skills/
```

Codex는 `~/.claude/skills/` 대신 `~/.codex/skills/`에 복사한다. 같은 이름의 스킬이 이미 있으면 먼저 비교하고 백업한다.

설치 뒤 새 대화를 열고 이렇게 요청한다.

```text
이 렌더를 기준 그림이랑 비교해서 어디가 틀렸는지 봐줘. 3d-qa 스킬을 써.
```

## 직접 실행하기

에이전트 없이 명령줄에서도 쓸 수 있다. 받은 저장소 폴더에서 실행한다.

```bash
cd agent-toolkit
QA=skills/3d-qa/scripts/qa3d.py
```

**기준 그림과 비교**

```bash
python3 "$QA" ref ref.png render.png -o qa-ref.png
```

```text
[ref] aligned_IoU=65.6%  shape_IoU=66.9%  H/W=1.73->1.31 (-24.6%)  폭차이(상단 -12.0% · 중단 -1.2% · 하단 +38.1%)
```

- `aligned_IoU`: 위치와 크기까지 그대로 겹쳤을 때의 일치율
- `shape_IoU`: 크기와 중심을 맞춘 뒤의 형태 일치율
- `H/W`: 높이를 폭으로 나눈 값. 음수면 기준보다 납작하거나 넓다

**붙어 있는 비교표 분해**

```bash
# 위=기준, 아래=렌더, 각도 3개
python3 "$QA" sheet compare.png -o qa-sheet.png --layout top-bottom --cols 3

# 좌=기준, 우=렌더
python3 "$QA" sheet compare.png -o qa-sheet.png --layout left-right
```

**수정 전후 비교와 퇴행 경고**

```bash
python3 "$QA" diff old/ new/ -o qa-diff.png --allow front,quarter,side
```

`old/`와 `new/`에 같은 이름의 그림(`front.png`, `back.png` 등)을 둔다. `--allow`에는 바뀌어도 되는 뷰 이름을 적는다.

![수정 전후 비교. 얼굴 화면을 키우는 동안 등의 가방이 사라져 back 뷰에 빨간 테두리 경고가 붙었다](assets/diff-example.png)

위 예시는 얼굴 화면만 키우려던 수정에서 등의 가방이 사라진 경우다. `back`을 허용하지 않았으므로 경고가 나온다.

```text
[back] [REGRESSION] changed(>4)=3.98%  max=110  mean=3.19
WARNING 비대상 부위 변화 감지: back(3.98%)
```

경고가 있으면 종료 코드가 2다. 스크립트나 CI에서 이 값으로 멈출 수 있다.

## 옵션

| 옵션 | 모드 | 기본값 | 뜻 |
|---|---|---|---|
| `--keep-main` | `ref`, `sheet` | 꺼짐 | 가운데 피사체만 남기고 가장자리 조각을 뺀다 |
| `--bg-thresh` | `ref`, `sheet` | 28 | 배경과 얼마나 달라야 피사체로 볼지. 낮추면 민감해진다 |
| `--allow` | `diff` | 없음 | 바뀌어도 되는 뷰 이름. **비우면 퇴행 판정을 하지 않는다** |
| `--warn-pct` | `diff` | 0.3 | 허용하지 않은 뷰가 몇 % 이상 바뀌면 경고할지 |
| `--thresh` | `diff` | 4 | 픽셀 차이를 변화로 볼 기준 (0~255) |
| `--max-views` | `diff` | 6 | 진단 그림에 넣을 뷰 수 |
| `--pairs` | `diff` | 0 | 전후가 옆으로 붙은 그림 1장을 몇 쌍으로 자를지 |

| 환경변수 | 뜻 |
|---|---|
| `QA3D_PYTHON` | 패키지가 설치된 다른 파이썬 경로 |
| `QA3D_FONT` | 진단 그림 라벨에 쓸 한글 글꼴 파일 경로 |

## 오류 해결

| 증상 | 해결 |
|---|---|
| `필요한 패키지가 없습니다` | 「필요한 것」의 설치 명령을 실행하거나 `QA3D_PYTHON`을 지정한다 |
| 겹침 그림에서 몸 일부가 통째로 빠진다 | 그 부위 색이 배경과 비슷해서다. **배경이 투명한 PNG로 렌더한다.** 어려우면 배경색을 바꾼다 |
| 모양은 맞는데 `aligned_IoU`가 낮다 | 두 그림의 카메라나 여백이 다르다. `shape_IoU`를 본다 |
| 모든 뷰에 `REGRESSION`이 뜬다 | 전후 렌더의 카메라·조명·노이즈가 다르다. 같은 설정으로 다시 뽑거나 `--thresh`를 올린다 |
| 라벨이 영어로 나온다 | 한글 글꼴을 못 찾았다. `QA3D_FONT`를 지정한다. 계측에는 영향이 없다 |

## 제한

- 윤곽선과 픽셀 차이만 잰다. 질감, 그림체, 표정은 사람이 봐야 한다.
- `ref`는 두 그림의 각도가 같다고 가정한다. 카메라를 맞춰 주지 않는다.
- macOS(OpenCV 5.1)에서 실행해 확인했다. Windows와 Linux에서는 실행해 보지 않았다.

## 라이선스

직접 제작한 코드와 문서이며 [MIT](https://github.com/mochunab/agent-toolkit/blob/main/LICENSE)로 배포한다. OpenCV, NumPy, Pillow는 포함하지 않으며 각 프로젝트의 라이선스를 따른다. 예시 그림은 이 문서용으로 만든 도형 로봇이다.

에이전트용 지침은 [SKILL.md](SKILL.md)에 있다.
