# 새 캐릭터에서 고칠 곳

예시의 모양이 코드에 숫자로 들어 있다. `character.json`만 바꾸면 **옷과 머리는 예시 그대로 나온다.**

| 파일 | 지금 들어 있는 것 | 할 일 |
|---|---|---|
| `character.json` | 이름, 그림에서 잰 값, 몸 비율, 색칠 설명 | 새 값으로 바꾼다. [steps.md](steps.md)의 0단계 |
| `face/make_job.py`, `face/refine_ear_lash.py` | 예시 얼굴의 좌표 | 새 얼굴 그림에서 다시 딴다 |
| `hair/hair.py` | 머리 바깥 모양(`HW`, `ZB`, `ZF`), 눈 높이 `EYE`, 옆 그림의 중심 `ZC`, 크기 `SHEET`·`CLOSE`, 가닥 | 다시 재고 가닥을 새로 짠다. `Envelope`, `at`은 그대로 쓴다 |
| `hair/front.py` | 앞머리, 얼굴 옆 머리, 머리핀의 좌표. `sheet_xy`의 중심선 808과 눈 높이 489 | 다시 딴다. `curve`, `place`, `sheet`는 그대로 쓴다 |
| `outfit/clothes.py`, `gear.py` | 상의, 재킷, 주름치마, 벨트, 양말, 신발, 시계 | 새 옷으로 새로 짠다. `outfit/base.py`의 `grid`, `tube`, `slab`, `Body`는 그대로 쓴다. 가장 큰 일이다 |
| `outfit/base.py` | 어깨 자리 `JOINT`, 팔 각도 `DROP`·`REST` | 새 그림의 팔 각도에 맞춘다 |
| `outfit/dress.py` | 옷 목록과 손목 높이 | 새 옷의 함수를 부르게 한다 |
| `outfit/covered.py` | 긴 양말 한쪽, 짧은 양말 한쪽 기준 | 옷이 다르면 `points`를 고친다. `{}`면 아무것도 지우지 않는다 |
| `render/materials.py`, `cloth.py`, `body/toon.py` | 재질마다의 색과 무늬, 눈 색 | 색을 바꾸고 새 재질을 더한다 |
| `render/repaint.py`, `build.py`, `export.py` | 턱, 목, 눈꺼풀, 귀, 자세의 숫자. `export.py`의 `TILE`은 재질별 칸 크기 | 새 재질은 `TILE`에 넣는다. 그림이 어긋난 부위의 숫자를 고친다 |
| `render/check.py`, `hair/check.py`, `render/shots.py`, `present.py` | 부위 목록과 구도 | 새 옷과 키에 맞춘다 |
| `rig/bones.py`, `limbs.py`, `face.py` | 관절 자리, 눈 높이, 가닥 번호별 바람, 입 모양 | 새 몸에서 다시 잰다. 치마가 없으면 치마 뼈도 뺀다 |
| `rig/hair.js`, `act.js`, `pose.js`, `face.js` | 물리, 동작, 표정 섞기 | 거의 그대로 쓸 수 있을 것으로 본다. 치마 없는 옷에서는 돌려 보지 않았다 |

## 고치는 순서

1. 한 부위를 고칠 때마다 `render/shots.py 그림.png head small`처럼 작은 그림으로 본다. 묶음은 `head`, `bust`, `torso`, `skirt`, `shoes`, `full`이다.
2. 새 부위의 재질 이름은 `outfit`, `render/materials.py`, `export.py`의 `TILE`에서 같게 쓴다.
3. 예시의 숫자가 남아 있는지 마지막에 훑는다. 높이가 미터로 적힌 곳은 키 170cm 기준이다.

처음 받은 상태를 git에 커밋해 두면 되돌리기 쉽다. `refs/`, `guide/`, `out/`은 커밋하지 않는다.
