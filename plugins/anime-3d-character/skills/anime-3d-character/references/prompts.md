# 그림을 뽑는 지시문

예시 캐릭터에서 쓴 것이다. `[ ]` 안을 새 캐릭터에 맞게 바꾼다. 3D 밑그림을 칠하는 지시문은 `render/paint.py`가 `character.json`의 `paint`로 만든다.

## 등신을 바꿀 때

비율을 말로만 시키면 잘 안 바뀐다. 원화의 몸통과 다리를 세로로 늘린 그림을 먼저 만든다. 그 그림을 첫 장, 원화를 둘째 장으로 넣는다. 시안을 여러 장 뽑아 사용자가 고르게 한다.

```text
The first image is a character model sheet that fixes the exact body proportions, pose, position and scale of three figures. The second image is the original design of the same character, for detail only. Redraw the first image as a clean finished anime model sheet. Trace its silhouettes exactly. Do not shorten the legs or enlarge the head. Repair only what the stretching distorted. Front, side profile facing right, and back view on a plain white background, cel shading, neutral expression, shoes fully visible. No text, no labels. [캐릭터 설명: 나이, 옷, 좌우가 다른 소품]
```

## 얼굴 3장

전신 그림에서 잘라 낸 얼굴을 첫 장, 전신 그림을 둘째 장으로 넣는다. 셋 다 끝에 공통 문장을 붙인다.

```text
공통: Same [나이와 성별] as in the reference images: identical anime face, [눈, 눈썹, 코, 입, 턱], same clean line art and soft cel shading. Plain white background, no text.

front_bare: Head and neck close-up, exact orthographic front view, perfectly level and symmetric, filling the frame. All of the hair is pulled back tightly behind the head under a thin plain headband, so the forehead, both ears, the full face outline and jaw are visible.

side_bare: Head and neck close-up, exact orthographic side profile facing right, level head, filling the frame. All of the hair is pulled back tightly behind the head under a thin plain headband, so the forehead, nose, lips, chin, jaw and ear are fully visible.

front_hair: Head and shoulders close-up, exact orthographic front view, level and symmetric, filling the frame, with the full hairstyle: [머리 모양과 색, 장신구].
```
