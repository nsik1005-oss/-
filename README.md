# hixfield-reels

Higgsfield로 영상을 만들고 → ffmpeg로 편집하고 → 인스타그램 릴스로 발행하는 것까지,
**명령어 한 줄**로 끝내는 파이프라인입니다.

```bash
npm run make -- --concept perfume-trailer
```

이 한 줄이 하는 일:

```
컨셉 YAML 읽기
  → 고정 배우로 샷별 키프레임 생성   (Higgsfield Soul + Soul ID)
  → 키프레임을 영상으로 애니메이팅    (Higgsfield DoP)
  → 9:16 / H.264로 정규화 후 이어붙이기 + 음악 (ffmpeg)
  → 공개 URL로 업로드                (S3 호환 스토리지)
  → 릴스 컨테이너 생성 → 인코딩 대기 → 발행 (Instagram Graph API)
```

---

## 시작하기 전에 — 꼭 알아야 할 3가지

솔직하게 먼저 말씀드립니다. "클릭 한 번"이 되기까지 **처음 한 번은 준비가 필요**합니다.

**1. 인스타그램 자동 발행에는 심사가 필요합니다.**
개인 계정으로는 API 발행이 아예 불가능합니다. 필요한 것:
프로페셔널(비즈니스/크리에이터) 계정 + 페이스북 페이지 연결 + Meta 앱 +
`instagram_business_content_publish` 권한 승인. **이 승인 심사에 보통 2~4주** 걸립니다.
심사 전까지는 `--dry-run`으로 영상 파일까지만 뽑고 수동 업로드하시면 됩니다.

**2. 영상이 공개 URL에 올라가 있어야 합니다.**
인스타그램은 파일을 직접 받지 않고, 자기 서버에서 URL로 가져갑니다.
그래서 R2/S3 같은 공개 스토리지가 중간에 반드시 필요합니다.

**3. 인물 고정은 Soul ID로 합니다.**
사진 1장짜리 레퍼런스로도 돌아가지만, 장면이 크게 달라지면 얼굴이 흔들립니다.
**사진 20장 정도로 Soul ID를 학습**시켜야 진짜로 고정됩니다. (학습 3~5분)

---

## 설치

```bash
npm install
cp .env.example .env      # 그리고 값 채우기
```

`ffmpeg`와 `ffprobe`가 PATH에 있어야 합니다.

```bash
# macOS
brew install ffmpeg
# Ubuntu / Debian
sudo apt install ffmpeg
```

준비가 됐는지 한 번에 확인:

```bash
npm run doctor
```

자격증명 · ffmpeg · 배우 등록 상태 · 컨셉 유효성 · 인스타 발행 쿼터까지 전부 점검합니다.

---

## 1단계 — 배우 고정하기

이 파이프라인의 핵심입니다. 등장인물이 매번 같은 얼굴로 나오게 만드는 부분입니다.

### 권장: Soul ID 학습 (진짜 고정)

`cast/photos/ara/` 에 같은 인물 사진을 **20장 이상** 넣으세요.
각도 다양하게, 표정 다양하게, 전신 사진 최소 1장, 조명은 일관되게.
선글라스나 얼굴이 잘린 사진은 빼세요.

```bash
npm run cast -- add ara \
  --name "Ara" \
  --photos ./cast/photos/ara \
  --appearance "a Korean woman in her late twenties with long dark wavy hair, beige cropped blazer over a white t-shirt, ivory wide-leg trousers, white leather sneakers"
```

`--appearance`는 **모든 키프레임 프롬프트에 자동으로 붙습니다.** 의상과 분위기까지
고정하고 싶은 내용을 여기 적으세요.

### 빠른 시작: 사진 1장

Soul ID 학습 전에 바로 테스트해보고 싶다면:

```bash
npm run cast -- add ara --name "Ara" --photo ./cast/photos/ara/ara-reference-01.png --quick
```

돌아가긴 하지만 장면 간 얼굴 드리프트가 생깁니다. 실행할 때마다 경고가 뜹니다.

### 확인

```bash
npm run cast -- list
```

업로드하신 두 인물 사진은 이미 `cast/photos/ara/`, `cast/photos/jin/`에 넣어뒀습니다.
`cast/cast.example.json`에 두 분의 `appearance` 설명 예시도 적어뒀습니다.

---

## 2단계 — 영상 만들기

```bash
npm run concepts                              # 컨셉 목록
npm run make -- --concept perfume-trailer --plan-only   # 검증만 (생성 X, 비용 X)
npm run make -- --concept perfume-trailer --dry-run     # 영상 파일까지만
npm run make -- --concept perfume-trailer               # 발행까지
```

처음에는 **반드시 `--plan-only` → `--dry-run` 순서로** 확인하세요.
`--plan-only`는 컨셉 문법, 배우 등록 여부, 총 길이, 캡션을 전부 검사하는데
API를 한 번도 호출하지 않습니다. 오타로 6개 샷을 날리는 일을 막아줍니다.

### 이어서 하기 (재시도할 때 다시 생성하지 않음)

생성된 샷은 전부 `out/<concept>/<run-id>/run.json`에 체크포인트됩니다.
음악 경로가 틀렸거나 토큰이 만료돼서 실패했다면, 고친 다음 같은 run을 이어받으세요:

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

---

## 새 컨셉 만들기

`concepts/`에 YAML 하나 추가하면 끝입니다.

```yaml
id: my-concept
title: "한 줄 설명"

# 모든 키프레임 프롬프트 뒤에 붙습니다. 6개 샷이 한 편처럼 보이게 만드는 부분.
lookbook: >-
  shot on 35mm anamorphic, teal and amber grade, film grain, photorealistic

caption:
  hook: "첫 줄. 여기서 스크롤이 멈춥니다."
  body: "설명."
  cta: "댓글 유도."
hashtags: [AI영상, higgsfield]

music: assets/music/track.mp3
musicVolume: 0.8

shots:
  - id: s1
    cast: [ara]          # cast.json의 key. 빈 배열이면 제품만 나오는 샷
    keyframe: "정지 이미지 프롬프트 — 인물, 의상, 조명, 렌즈"
    motion: "움직임 프롬프트 — 카메라 무브, 동작"
    motionPreset: Slow Zoom In    # `npm run dev -- motions` 로 목록 확인
    duration: 5          # 초
    model: dop-standard  # dop-lite | dop-turbo | dop-standard
    seed: 101            # 고정하면 재현 가능
```

**`keyframe`과 `motion`을 나누는 게 핵심입니다.** 인물·의상·조명은 `keyframe`(정지
이미지)에서 결정하고, 카메라 무브와 동작만 `motion`에 씁니다. 얼굴 고정은 이미지
단계에서 걸어야 안정적이기 때문입니다 — 영상 단계는 이미지의 얼굴을 그대로 물려받습니다.

**길이 제한:** 샷 길이 합계가 5~90초를 벗어나면 로드 단계에서 거부됩니다.
인스타그램이 그 범위 밖의 영상은 릴스 탭에 노출시키지 않기 때문입니다.

---

## 알려진 제약

- **한 샷에 배우 2명**: Soul은 생성 1건당 정체성 레퍼런스 1개만 받습니다.
  2명이 나오는 샷은 첫 번째 배우만 Soul ID로 고정되고 나머지는 프롬프트로만
  유도됩니다. 실행 시 경고가 뜹니다. 두 사람 다 확실히 고정하려면 따로 찍어서
  교차 편집하는 편이 안정적입니다.
- **클립 길이**: DoP 모델이 만드는 길이는 모델이 정합니다. `duration`은 ffmpeg에서
  **자르는 목표값**입니다. 생성된 클립보다 길게 잡으면 그만큼 짧게 나옵니다.
- **발행 쿼터**: 인스타그램은 24시간 롤링 기준 100건까지만 API 발행을 허용합니다.
  생성 시작 전에 미리 확인하고, 초과 시 바로 중단합니다.
- **음악 저작권**: `assets/music/`은 gitignore 처리돼 있습니다. 상업적으로 쓰실 거면
  라이선스 확인하세요. 인스타그램 자동 감지에 걸리면 음소거될 수 있습니다.

---

## 명령어 전체

```bash
npm run make -- --concept <id>     # 생성 → 편집 → 발행
    --dry-run           발행 직전까지만 (로컬 파일 생성)
    --plan-only         검증만, 생성 안 함
    --fresh             체크포인트 무시하고 전부 재생성
    --run-id <id>       이전 run 이어받기
    --no-share-to-feed  릴스에만 올리고 프로필 그리드에는 안 올림

npm run cast -- add <key> --name "<이름>" --photos <디렉토리>
npm run cast -- add <key> --name "<이름>" --photo <파일> --quick
npm run cast -- list

npm run concepts       # 컨셉 목록
npm run doctor         # 환경 점검
npm run dev -- motions # Higgsfield 모션 프리셋 목록
```

---

## 매일 자동으로 올리기

발행까지 확인되고 나면 cron에 걸면 됩니다.

```cron
0 19 * * 1 cd /path/to/hixfield-reels && npm run make -- --concept perfume-trailer
0 19 * * 4 cd /path/to/hixfield-reels && npm run make -- --concept busan-cafe-global
```

다만 **자동 발행 전에 최소 몇 번은 `--dry-run`으로 결과물을 눈으로 확인**하시길
권합니다. 생성형 영상은 가끔 이상하게 나오고, 발행은 되돌리기 어렵습니다.
