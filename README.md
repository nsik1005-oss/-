# hixfield-reels

Higgsfield로 여러 샷을 생성해서 → 하나의 세로 영상으로 편집하는 것까지,
**명령어 한 줄**로 끝내는 파이프라인입니다.

```bash
npm run make -- --concept perfume-trailer
```

이 한 줄이 하는 일:

```
컨셉 YAML 읽기
  → 샷별 키프레임 이미지 생성        (Higgsfield Soul)
  → 키프레임을 영상으로 애니메이팅    (Higgsfield DoP)
  → 9:16 / H.264로 정규화 후 이어붙이기 + 음악 (ffmpeg)
  → out/<컨셉>/<run-id>/ 에 mp4 + 캡션 텍스트 저장
```

**업로드는 하지 않습니다.** 파일만 만들어 놓으면, 확인하고 직접 올리시면 됩니다.
캡션도 `caption.txt`로 같이 저장되니 복사해서 붙여넣기만 하면 됩니다.

---

## 설치

```bash
npm install
cp .env.example .env      # HF_CREDENTIALS 채우기
```

`ffmpeg`와 `ffprobe`가 PATH에 있어야 합니다.

```bash
# macOS
brew install ffmpeg
# Ubuntu / Debian
sudo apt install ffmpeg
```

준비 상태 확인:

```bash
npm run doctor
```

---

## 쓰는 법

```bash
npm run concepts                                        # 컨셉 목록
npm run make -- --concept perfume-trailer --plan-only   # 검증만 (API 호출 X, 비용 X)
npm run make -- --concept perfume-trailer               # 실제 생성
```

처음에는 **`--plan-only`로 먼저 확인**하세요. 컨셉 문법, 총 길이, 캡션을 전부 검사하는데
API를 한 번도 호출하지 않습니다. 오타로 6개 샷을 날리는 일을 막아줍니다.

결과물:

```
out/perfume-trailer/2026-08-06T04-12-33/
  perfume-trailer.mp4    ← 완성본 (1080x1920, H.264)
  caption.txt            ← 업로드할 때 붙여넣을 캡션
  raw/                   ← 생성된 원본 클립
  normalized/            ← 규격 맞춘 클립
  run.json               ← 체크포인트
```

### 이어서 하기 (재시도할 때 다시 생성하지 않음)

생성된 샷은 전부 `run.json`에 체크포인트됩니다. 중간에 실패했다면 고친 다음 같은 run을 이어받으세요:

```bash
npm run make -- --concept perfume-trailer --run-id 2026-08-06T04-12-33
```

이미 만든 샷은 재사용하고 실패한 지점부터 이어갑니다. 처음부터 다시 만들려면 `--fresh`.

---

## 들어있는 컨셉 5개

| id | 내용 | 길이 |
|---|---|---|
| `perfume-trailer` | 평범한 향수를 영화 예고편처럼 | 30초 |
| `chair-future-ad` | 의자를 미공개 미래 기술 제품처럼 | 30초 |
| `busan-cafe-global` | 부산 작은 카페를 글로벌 브랜드 캠페인처럼 | 30초 |
| `shoe-factory-surreal` | 신발이 "자라나는" 초현실 공장 | 30초 |
| `cosmetic-becomes-space` | 화장품이 걸어 들어갈 수 있는 공간이 되는 | 30초 |

음악은 저작권 때문에 저장소에 넣지 않았습니다. `assets/music/`에 각 컨셉이 참조하는
파일명으로 넣으시거나, 컨셉의 `music:` 줄을 지우면 무음으로 나옵니다.

---

## 새 컨셉 만들기

`concepts/`에 YAML 하나 추가하면 끝입니다.

```yaml
id: my-concept
title: "한 줄 설명"

# 모든 키프레임 프롬프트 뒤에 붙습니다. 6개 샷이 한 편처럼 보이게 만드는 부분.
lookbook: >-
  shot on 35mm anamorphic, teal and amber grade, film grain, photorealistic

# 업로드할 때 쓸 캡션. caption.txt로 저장만 되고 아무 데도 안 올라갑니다.
caption:
  hook: "첫 줄. 여기서 스크롤이 멈춥니다."
  body: "설명."
  cta: "댓글 유도."
hashtags: [AI영상, higgsfield]

music: assets/music/track.mp3
musicVolume: 0.8

shots:
  - id: s1
    keyframe: "정지 이미지 프롬프트 — 피사체, 의상, 조명, 렌즈"
    motion: "움직임 프롬프트 — 카메라 무브, 동작"
    motionPreset: Slow Zoom In    # `npm run motions` 로 목록 확인
    duration: 5          # 초
    model: dop-standard  # dop-lite | dop-turbo | dop-standard
    seed: 101            # 고정하면 재현 가능
```

**`keyframe`과 `motion`을 나누는 게 핵심입니다.** 피사체·의상·조명은 `keyframe`(정지
이미지)에서 결정하고, 카메라 무브와 동작만 `motion`에 씁니다. 영상 생성은 키프레임
이미지를 그대로 물려받아서 움직임만 더하기 때문입니다.

---

## 알아두실 점

- **인물은 고정되지 않습니다.** 얼굴을 특정 인물로 고정하는 기능은 넣지 않았습니다.
  샷마다 다른 사람이 나올 수 있습니다. 어느 정도 비슷하게 맞추고 싶으시면 프롬프트에
  외모 묘사를 같게 쓰고 `seed`를 고정해보세요 — 완전히 같아지지는 않습니다.
  (나중에 필요해지면 Higgsfield의 Soul ID로 진짜 고정이 가능합니다.)
- **클립 길이**: DoP 모델이 만드는 길이는 모델이 정합니다. `duration`은 ffmpeg에서
  **자르는 목표값**입니다. 생성된 클립보다 길게 잡으면 그만큼 짧게 나옵니다.
- **길이 안내**: 총 길이가 5~90초를 벗어나면 경고가 뜹니다. 인스타그램이 그 범위 밖의
  영상은 릴스 탭에 노출시키지 않기 때문입니다. 막지는 않고 알려만 줍니다.
- **출력 규격**: 1080x1920 / 30fps / H.264 / AAC로 나옵니다. 릴스·틱톡·쇼츠에 그대로
  올릴 수 있는 규격입니다.

---

## 명령어 전체

```bash
npm run make -- --concept <id>   # 생성 → 편집
    --plan-only      검증만, 생성 안 함
    --fresh          체크포인트 무시하고 전부 재생성
    --run-id <id>    이전 run 이어받기

npm run concepts   # 컨셉 목록
npm run motions    # Higgsfield 모션 프리셋 목록
npm run doctor     # 환경 점검
```
