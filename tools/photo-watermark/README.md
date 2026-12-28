# Photo Watermark Remover (반투명 워터마크 제거 CLI)

같은 반투명 워터마크가 찍힌 사진에서 로고의 투명도($\alpha$)와 색($W$)을 추정한다.
생성형 AI로 다시 그리지 않고 합성식을 역산해 원본 그림을 복원한다.

> **주의**: 저작권·사용 권한이 있거나 적법한 허가를 받은 이미지에만 사용한다.

## 1. 하는 일과 필요한 환경

- **원리**: 반투명 로고는 픽셀마다 $I = (1 - \alpha)J + \alpha W$ 로 합성된다.
  사진 10장 이상에서 $\alpha$와 $\alpha W$를 추정하면 $J = (I - \alpha W)/(1 - \alpha)$ 로 원래 그림을 되돌린다.
- **GPU 불필요**: PyTorch나 생성형 모델 없이 CPU와 Python 패키지 4개만으로 동작한다.
- **포함 파일**:
  - `estimate_template.py` — 로고 위치 자동 탐지 및 워터마크 모델(`wm_model_w<너비>.npz`) 생성
  - `remove_watermark.py` — 워터마크 판별·제거·테두리 정리 및 `판정표.csv` 출력
  - `screen.py` — 후보 폴더에서 같은 워터마크가 있는 사진만 선별(`선별.csv`, `선별_목록.txt`)
  - `requirements.txt` — Python 의존성(`numpy`, `opencv-python`, `pillow`, `scipy`)
- **필요 환경**: Python 3.11 이상 (macOS / Linux / Windows)

## 2. 설치

Claude 플러그인이나 MCP 서버가 아닌 **독립 Python CLI 도구**다.
이 폴더만 받아 가상환경에 패키지를 설치한다.

```bash
# 저장소에서 이 폴더만 내려받기 (sparse-checkout)
git clone --filter=blob:none --sparse https://github.com/mochunab/agent-toolkit.git
cd agent-toolkit
git sparse-checkout set tools/photo-watermark
cd tools/photo-watermark

# 가상환경 생성 및 패키지 설치
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

`uv`를 쓰는 경우:

```bash
uv venv --python 3.11 .venv
source .venv/bin/activate
uv pip install -r requirements.txt
```

## 3. 실행 확인과 사용 예시

### 1단계: 워터마크 모델 만들기

같은 로고가 찍힌 사진 10장 이상을 넣어 모델을 만든다.
배경이 서로 다른 사진이 많을수록 정확도가 높다.

```bash
# 중앙 무채색(흰색·검정) 반투명 로고 (기본값: --preset center)
python estimate_template.py ./models ./sample_photos

# 우측 하단 유채색(컬러) 반투명 로고
python estimate_template.py ./models ./sample_photos --preset bottom-right --color
```

`./models/`에 `wm_model_w<너비>.npz`와 확인용 투명도 이미지(`_alpha.png`)가 생긴다.
`_alpha.png`를 열어 로고 윤곽이 또렷한지 먼저 확인한다.

### 2단계: 사진에서 워터마크 제거하기

```bash
python remove_watermark.py ./target_photos ./output --models ./models
```

- 기본 출력은 PNG다. JPEG(품질 95)로 저장하려면 `--jpeg`를 붙인다.
- 같은 너비 모델이 있으면 바로 쓴다.
  다른 너비 사진은 가까운 모델의 크기·위치·선명도를 자동 맞춤해 적용한다.
- 출력 폴더에 `판정표.csv`가 함께 생긴다.
  - `워터마크 없음`: 로고 일치도가 `0.06` 미만이라 원본 그대로 저장
  - `복원`: 정상 제거 완료
  - `확인 필요`: 잔상 일치도 `0.10` 초과 또는 재합성 원본 오차 `12.0` 초과
  - `건너뜀`: 사진 크기가 탐색 영역보다 작음

### 3단계 (선택): 학습 사진 추가 선별

후보 폴더에 로고 없는 사진이 섞여 있으면 1차 모델로 걸러내 재학습한다.

```bash
python screen.py ./more_photos --models ./models
xargs python estimate_template.py ./models_v2 < ./more_photos/선별_목록.txt
```

## 4. 주요 옵션, 문제 해결, 제한 사항

### `estimate_template.py` 옵션

| 옵션 | 기본값 | 설명 |
|---|---|---|
| `--preset` | `center` | 위치 프리셋 (`center`, `bottom-right`, `bottom-left`, `top-right`, `top-left`) |
| `--anchor X,Y` | 프리셋 값 | 로고 중심 비율(너비·높이 대비 `0~1`, 예: `0.5,0.5`) |
| `--half-box HW,HH` | 프리셋 값 | 탐색 영역 반폭·반높이(너비 대비 비율, 예: `0.15,0.10`) |
| `--mask PATH` | 자동 탐지 | 자동 탐지가 어려울 때 로고 마스크(`.png`/`.npy`) 직접 지정 |
| `--color` | 꺼짐 | 컬러 워터마크일 때 RGB 채널별 추정 |
| `--refine N` | `4` | 잔상 정리 후 재추정 반복 횟수 |
| `--min-photos N` | `10` | 너비별 모델을 만들 최소 사진 수 |

### `remove_watermark.py` 옵션

| 옵션 | 기본값 | 설명 |
|---|---|---|
| `--models DIR` | 스크립트 폴더 | `wm_model_w*.npz`가 있는 폴더 |
| `--jpeg` | 꺼짐 (PNG) | 결과를 JPEG(품질 95)로 저장 |
| `--no-cleanup` | 꺼짐 | 테두리 매끈화를 끄고 순수 역산 결과만 저장 |

### 문제 해결

- **`일관된 워터마크 신호를 찾지 못했습니다`**: 로고가 탐색 영역 밖에 있거나 위치가 들쭉날쭉한 경우다.
  `--preset`이나 `--anchor`·`--half-box`를 조정하고 같은 로고 사진 10장 이상을 넣는다.
- **제거 후 자국이 어둡거나 밝게 남음**: 학습 사진이 적거나(20~50장 권장) 배경 밝기가 한쪽에 치우친 경우다.
  밝은 배경과 어두운 배경 사진을 고르게 추가해 재학습한다.
- **컬러 로고가 `워터마크 없음`으로 나옴**: `--color`를 켜고 모델을 다시 만든다.

### 현재 제한과 미검증 항목

- **불투명 워터마크($\alpha \approx 1$) 불가**: 원래 픽셀이 남은 반투명 로고(권장 $\alpha \le 0.5$) 전용이다.
- **고정 위치·비례 크기 가정**: 사진마다 로고 위치나 각도가 달라지면 적용되지 않는다.
- **검증 범위**: macOS + Python 3.11에서 합성 사진 5종(중앙 무채색, 이종 너비, 우측 하단 컬러, 무로고 판별, `screen.py` 선별)을 검증했다.
  Windows·Linux 환경과 고압축 컬러 실사진 대량 검증은 미수행 상태다.

## 5. 출처와 라이선스

- **참고 원리**: Dekel et al. (CVPR 2017, *On the Effectiveness of Visible Watermarks*)와 Chambolle (2004, 총변동 잡음 제거) 원리를 참고해 직접 구현했다.
- **제작·수정 범위**: 개인 스크립트에서 특정 서비스·샘플 의존성을 제거했다.
  템플릿 없는 자동 영역 탐지, 위치 프리셋, 컬러 워터마크(`--color`) 지원을 추가했다.
- **라이선스**: [MIT](../../LICENSE)
