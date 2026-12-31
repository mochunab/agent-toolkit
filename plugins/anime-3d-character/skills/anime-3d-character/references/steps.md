# 만드는 순서

아래에 `이름.py`로 적은 명령은 새 캐릭터 폴더에서 `uv run --no-project --with pillow --with numpy python 이름.py`로 돌린다. 「예시」는 복사된 코드에 들어 있는 캐릭터다.

## 준비할 그림

| 파일 | 내용 |
|---|---|
| `refs/sheet.jpg` | 전신 정면, 옆(오른쪽을 봄), 뒤가 한 장에 있다. 세 그림의 크기와 바닥선이 같다. 팔은 몸에서 조금 떨어져 있고 무표정이다 |
| `refs/face/front_hair.jpg` | 머리카락이 있는 정면 얼굴. 1024px 정사각형. 앞머리 모양과 색의 기준이다 |
| `refs/face/front_bare.jpg`, `side_bare.jpg` | 머리를 뒤로 묶은 정면과 옆. 1024px 정사각형. 눈, 턱, 귀의 자리를 잰다 |

얼굴 그림이 없으면 [prompts.md](prompts.md)로 뽑는다.

## 0. 기준값을 재서 `character.json`에 넣기

모든 부위가 이 값으로 그림의 픽셀을 미터로 바꾼다. 틀리면 전부 어긋난다.

| 키 | 뜻 |
|---|---|
| `sheet_px.size` | 전신 그림의 폭과 높이 |
| `chin_y`, `sole_y`, `front_x` | 턱끝 높이, 신발 안 발바닥 높이, 정면 중심선 |
| `side_axis_x`, `side_chin_x`, `back_x` | 옆 그림의 몸 중심, 옆 그림의 턱끝, 뒤 그림의 중심선 |
| `per_metre` | 1미터가 몇 픽셀인지 |
| `body.chin_y`, `body.chin_z` | 3D 몸의 턱 높이와 깊이(미터). 2단계를 끝낸 뒤에 `body/overlay.py`의 `chin_y`로 잰다. 어깨를 내리기 전 몸이 기준이다 |
| `body.fit` | 몸의 비율. 1이 기본이다 |
| `hand_scale` | 손을 키우는 배수. 기본 손은 그림보다 작다. 예시는 1.26이다 |
| `covered` | 옷에 늘 가려지는 피부의 높이. **새 캐릭터는 `{}`로 비우고 시작한다** |
| `paint` | 색칠 지시문에 들어가는 캐릭터 설명. 영어로 적는다 |

머리카락 코드에는 따로 재는 값이 더 있다. [adapting.md](adapting.md)를 본다.

## 1. 얼굴

1. `front_bare`와 `side_bare`에서 눈꺼풀, 눈동자, 코, 입, 턱선, 귀의 좌표를 딴다. 본보기는 `face/make_job.py`다. 좌표를 새 그림의 값으로 바꾸고 돌리면 `face/job.json`이 나온다.
2. `node guide/Face_Lab/Engine/agent.cjs face/job.json <없는 폴더>`를 돌린다.
3. 결과 `Fit.json`을 `face/`에 넣는다. `node face/view.cjs face/Fit.json 그림.png`로 크게 그려 원화와 비교한다. 다르면 `Fit.json`의 값을 고친다.
4. 귀와 속눈썹은 한 번 더 맞춘다. `face/refine_ear_lash.py`의 좌표를 바꿔 돌리고, `face/ear_job.json`을 `agent.cjs`에 다시 넣는다.

이 도구가 맞추는 것은 모양이다. 속눈썹과 색은 그대로 쓰지 않는다. 완성된 얼굴로 보여 주지 않는다.

## 2. 몸

1. `body/fit_body.py body/fitted`로 얼굴과 기본 몸을 붙인다. 비율만 빨리 볼 때는 뒤에 `low`를 붙이고 다른 폴더에 쓴다. **`body/fitted`에는 `low`를 넣지 않는다.** 면이 4분의 1이라 `export.py`가 멈춘다.
2. `body/overlay.py 그림.png 이름=body/fitted/Body_Fitted.obj`로 정면과 옆을 원화에 겹친다. 어깨, 허리, 무릎, 발목 높이를 맞춘다. 고칠 값은 `body.fit`이고 뜻은 `guide/Face_Lab/Wrap/README.md`에 있다.
3. 손은 따로 재서 `hand_scale`에 넣는다.

## 3. 머리카락

예시에서 가장 많이 지적받은 부분이다.

1. 앞머리와 얼굴 옆 머리는 `front_hair`를 1600px로 키운다. 가닥마다 **왼쪽 윤곽선과 오른쪽 윤곽선을 따라** 좌표를 읽어 적는다. 찍는 도구는 없다. 그림을 확대하고 눈금을 겹쳐 읽는다. 본보기는 `hair/front.py`다.
2. 정수리, 옆, 뒤는 원화에서 잰 바깥 모양 위에 가닥을 얹는다. 본보기는 `hair/hair.py`다.
3. 끝은 가늘게 모으고 길이를 다르게 한다. 옆머리를 물결치게 하지 않는다. 원화가 곱슬이면 예외다.
4. `hair/check.py 1/2`와 `2/2`를 동시에 돌려 두피와 귀 뒤가 드러나는 방향을 센다.

## 4. 상반신 색칠과 첫 확인

가슴까지 보이는 옷깃과 상의는 여기서 먼저 만든다. 방법은 5단계와 같다.

1. `render/plate.py plates front left right back q_left q_right`로 단순한 색의 밑그림을 뽑는다.
2. 밑그림을 이미지 모델로 다시 칠한다. 방법은 둘이다.

   **손으로:** 명령으로 부를 수 없는 서비스(ChatGPT, Gemini 웹)일 때 쓴다.
   ```bash
   uv run --no-project --with pillow --with numpy python render/paint.py plates jobs
   # jobs/<이름>/ 의 1_plate 를 첫 장, 2_style 을 둘째 장으로 올리고 prompt.txt 를 붙여 넣는다
   # 받은 그림을 같은 폴더에 result.png 로 저장한다
   uv run --no-project --with pillow --with numpy python render/paint.py --collect jobs painted
   ```
   **자동으로:** 그림 두 장과 지시문을 받아 파일로 쓰는 명령이 있을 때 쓴다. `{plate}`, `{style}`, `{prompt_file}`, `{out}`이 실제 경로로 바뀐다.
   ```bash
   uv run --no-project --with pillow --with numpy python render/paint.py --command '내명령 {plate} {style} {prompt_file} {out}' plates painted
   ```
3. `render/aligned.py plates painted`로 윤곽이 맞는지 잰다. FAIL이면 그림을 눈으로 본다. 원화를 베낀 그림이면 다시 뽑는다. 흰 양말이나 색이 고른 뒷머리는 맞아도 FAIL이 나온다.
4. 맞는 그림을 `refs/paint/`에 넣는다. 얼굴은 정면 그림 하나로만 칠해진다.
5. `render/present.py face 그림.png`로 원화와 3D를 나란히 놓고 사용자에게 보여 준다.

밑그림은 캐릭터 하나에 14장이다. 실패한 그림은 다시 뽑는다. 무료 사용량이 이만큼 되는지 먼저 확인한다. 예시는 나노바나나 3으로만 칠했다. **다른 모델은 시험하지 않았다.** 처음 쓰는 모델이면 `front` 한 장부터 시험한다.

## 5. 옷, 신발, 소품

1. 원화에서 잰 높이와 폭으로 만든다. 본보기는 `outfit/`이다.
2. `render/plate.py plates`에 `body_*`와 `leg_*` 8장의 이름을 적어 뽑고, 4단계처럼 칠한다.
3. 가려지는 피부는 서기, 걷기, 손 흔들기를 여러 방향에서 찍어 한 번도 안 보인 것만 뺀다. 세는 코드는 없다. 높이를 정하면 `covered`에 넣는다. 사용자가 지우지 말라고 했으면 `{}`로 둔다.

## 6. 관절과 물리

`export.py`가 `rig/rig.py`를 함께 돌려 몸, 손가락, 발가락, 머리카락 가닥, 치마에 뼈를 넣는다. 관절 자리와 가닥 번호는 예시의 숫자이므로 새 몸과 머리에 맞춘다. 바람도 움직임도 없으면 만든 모양 그대로 있어야 한다.

## 7. 표정과 동작

1. 얼굴 모양은 `rig/face.py`에서 만들고 `rig/face.js`의 `MOODS`에서 섞는다. 눈 뒤를 막는 벽, 입안, 이, 혀는 코드에 들어 있다.
2. 걷기는 사람을 잰 기록 `rig/walk_women.npz`(CC0)를 쓴다. 몸이나 팔 자세가 바뀌면 `rig/moves.py`를 돌린다.
3. 시작과 멈춤은 `rig/act.js`, 자세는 `rig/pose.js`가 정한다.

## 8. 내보내기

1. `export.py`: 색을 한 장으로 굽고 GLB와 뷰어를 만든다. 약 2분 걸린다. 색칠만 바꿨으면 `export.py skin jacket`처럼 재질 이름을 적는다.
2. `render/reopen.py 그림.png`: GLB를 다시 열어 색이 같은지 본다.
3. `rig/film.py 영상.mp4`: 동작 10초. 앞에 `CHARACTER_SHOT=face`를 붙이면 표정 10초다. 몇 장면만 볼 때는 `rig/film.py 그림.png 32 47`처럼 쓴다.

## 보여 주기 전 점검

**크게 확대해서 눈으로** 본다. 예시를 만들 때 사용자가 먼저 찾은 흠이 대부분이다.

- [ ] 원화 옆에 같은 크기로 놓았을 때 허접해 보이지 않는다
- [ ] 앞머리에 눈썹 선이 비치지 않는다. 비치게 그린 원화라면 사용자에게 묻는다
- [ ] 눈 사이, 눈 위, 눈 옆에 떠도는 선이 없다
- [ ] 뒷머리가 원화보다 퍼지지 않는다. 귀 뒤로 목이 드러나지 않는다
- [ ] 손 크기가 원화와 같다
- [ ] 다리, 무릎, 목, 신발의 명암이 얼룩처럼 보이지 않는다
- [ ] 배경을 바꿔도 손과 피부가 잘 보인다
- [ ] 웃을 때와 눈을 감을 때 눈 가운데가 허옇게 뜨지 않는다
- [ ] 손을 들 때 어깨 솔기가 등으로 넘어가지 않는다
- [ ] 걷기와 손 흔들기를 켜고, 끄고, 도중에 다시 눌러도 떨리지 않는다
- [ ] 뷰어에서 「전신」을 누르면 신발 바닥까지 보인다. 좁은 창에서도 그렇다

숫자로 재는 검사도 돌린다. 통과와 실패를 알려 주지 않으므로 숫자를 직접 읽는다.

| 검사 | 기준 |
|---|---|
| `node rig/check.js` | `still` 값이 전부 0. 모든 묶음의 `folded_deg`가 60 이하 |
| `render/check.py 1/2`, `2/2` | 옷 아래 피부가 드러나는 점. 예시는 소매 4점, 두피 331점이 남았다 |
| `hair/check.py 1/2`, `2/2` | 두피와 귀 뒤가 드러나는 점. 예시는 48방향 가운데 4방향에서 1,102점이 남았다 |

`render/check.py`의 부위와 `hair/check.py`의 두피 높이는 예시의 값이다. 새 캐릭터에 맞춘 뒤에 숫자를 믿는다.
