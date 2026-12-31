# 캐릭터 프로젝트

`anime-3d-character` 스킬이 만든 폴더다. 처음에는 예시 캐릭터의 코드가 들어 있다. 새 캐릭터에 맞게 고친다. 만드는 순서와 고칠 곳은 스킬의 `references/`에 있다.

| 폴더 | 내용 |
|---|---|
| `character.json` | 캐릭터마다 다른 값 |
| `refs/` | 원화, 얼굴 그림, 표면에 입히는 그림 `paint/` |
| `face/`, `body/`, `hair/`, `outfit/` | 부위별 모양 |
| `render/` | 그림 그리기, 색 입히기, 뷰어 |
| `rig/` | 뼈, 물리, 표정, 동작, 영상 |
| `guide/` | toyxyz의 Anime-Character-AI-Guide |
| `out/` | GLB와 뷰어 |

## 출처

- 기본 몸과 얼굴 도구: [Anime-Character-AI-Guide](https://github.com/toyxyz/Anime-Character-AI-Guide), toyxyz. 코드는 MIT, 몸과 문서는 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). 만든 모델을 공개하면 toyxyz와 라이선스를 적고 고친 내용을 밝힌다.
- 걸음 기록 `rig/walk_women.npz`: [Van Criekinge 외 2023](https://doi.org/10.6084/m9.figshare.24192480.v1), CC0. 여성 7명의 평균을 냈다.
