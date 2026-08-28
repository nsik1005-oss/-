# 인스타그램 자동 게시 — 설계

기존 파이프라인은 `out/<concept>/<run-id>/`에 영상과 `caption.txt`를 만들어 놓고 멈춥니다.
이 문서는 그 뒤에 **게시 단계**를 붙이는 설계입니다. 생성부는 건드리지 않습니다.

## 정해진 것

| 항목 | 결정 |
|---|---|
| 방식 | Meta 공식 Content Publishing API |
| 인증 | **Instagram Login** (`graph.instagram.com`) — 페이스북 페이지 미연결 |
| 자동화 수준 | 생성 → **사람이 승인** → 게시 |
| 영상 호스팅 | Cloudflare R2 (무료 티어), 게시 후 삭제 |
| 썸네일 | **커버 이미지 직접 생성** (`cover_url`) |
| 해시태그 | **첫 댓글로 분리** |

핵심 제약 하나부터: **공식 API는 로컬 파일을 받지 않습니다.** `video_url`에 공개 HTTPS
주소를 주면 Meta 서버가 그 URL로 직접 영상을 가지러 옵니다. 커버 이미지도 마찬가지라,
**R2에 올릴 객체는 mp4와 jpg 두 개**입니다.

## 전체 흐름

```
npm run make -- --concept perfume-trailer     (기존 — 여기까지는 그대로)
  └─ out/perfume-trailer/<run-id>/
       perfume-trailer.mp4
       cover.jpg          ← 신규
       caption.txt        ← 해시태그 빠진 본문
       hashtags.txt       ← 신규, 첫 댓글에 달릴 태그

npm run publish -- --concept perfume-trailer --run-id <run-id>     (신규)
  │
  ├─ 1. preflight    영상 규격·캡션 길이·토큰 만료·게시 쿼터 확인   (쓰기 호출 없음)
  ├─ 2. 승인 게이트   커버·캡션·해시태그를 출력하고 y 입력 대기
  ├─ 3. upload       R2에 mp4 + jpg 업로드 → 서명 URL 2개 (2시간 만료)
  ├─ 4. container    POST /{ig-user-id}/media  (REELS, video_url, cover_url, caption)
  ├─ 5. poll         GET /{creation-id}?fields=status_code  → FINISHED 까지 대기
  ├─ 6. publish      POST /{ig-user-id}/media_publish  (creation_id)
  ├─ 7. comment      POST /{media-id}/comments  (해시태그)     ← 실패해도 게시는 성공
  └─ 8. cleanup      R2 객체 2개 삭제 + run.json에 media_id/permalink 기록
```

각 단계는 `run.json`에 체크포인트됩니다. 생성부가 이미 그렇게 동작하니 같은 규칙을 씁니다 —
5번에서 실패하면 재업로드 없이 6번부터 이어갑니다.

## 인증 — Instagram Login

페이스북 페이지가 연결돼 있지 않으므로 **Instagram Login** 방식으로 갑니다. 페이지를 만들
필요도, 비즈니스 관리자를 거칠 필요도 없습니다. 대신 만료 없는 페이지 토큰을 쓸 수 없어서
**60일 토큰 갱신이 필수 운영 항목**이 됩니다 (아래 "토큰 수명").

```
호스트   https://graph.instagram.com
권한     instagram_business_basic, instagram_business_content_publish
계정 ID  GET /me?fields=user_id,username
```

두 인증 방식을 모두 감싸는 추상화는 넣지 않습니다. 한쪽만 쓰는 게 확실하니
`graph.instagram.com`을 그대로 씁니다. 나중에 페이지를 연결하게 되면 그때 갈라도 늦지 않습니다.

## 커버 이미지

`cover_url`은 프로필 그리드와 릴스 탭에 뜨는 그림입니다. 스크롤을 멈추게 하는 첫 접점이라
영상의 첫 프레임을 그냥 쓰는 것보다 손을 대는 쪽이 낫습니다.

컨셉 YAML에 선택 블록을 추가합니다.

```yaml
cover:
  at: 2.0                        # 이 지점 프레임을 뽑아 커버로 (기본 0)
  text: "평범한 향수를, 예고편처럼"   # 선택 — 있으면 프레임 위에 얹음
  textPosition: bottom           # top | center | bottom  (기본 bottom)
```

`ffmpeg.ts`에 두 함수를 추가합니다.

- `extractCover(video, atSeconds, out)` — 최종 컷에서 1080x1920 jpg 한 장
- `drawCoverText(image, text, position, out)` — `drawtext` 필터로 문구를 얹고
  가독성을 위해 어두운 그라디언트 띠를 깝니다

**한글 문구를 쓰려면 폰트 파일이 필요합니다.** `assets/fonts/`에 Pretendard나 Noto Sans KR
같은 TTF를 두고 `COVER_FONT` 환경 변수로 가리킵니다. 폰트가 없으면 `text`를 무시하고
프레임만 커버로 씁니다 — 폰트 하나 없다고 게시가 막히면 안 되니까요.

`cover`를 아예 안 쓰면 `thumb_offset`(0초 = 첫 프레임)로 떨어집니다.

## 해시태그 — 첫 댓글

`caption.ts`를 두 함수로 나눕니다.

```ts
buildCaption(concept): string    // hook + body + cta  (해시태그 없음)
buildHashtags(concept): string   // "#a #b #c"  (최대 30개, 중복 제거)
```

게시가 성공한 **뒤에** `POST /{media-id}/comments`로 태그를 답니다. 이 호출은 별개 단계로
두고, 실패해도 run을 실패로 표시하지 않습니다 — 게시물은 이미 살아 있으니까요. 대신 경고와
함께 태그 문자열을 그대로 출력해서 손으로 붙일 수 있게 합니다.

> 참고로 도달 측면에서 첫 댓글 해시태그가 캡션 내 해시태그보다 유리하다는 근거는 약합니다.
> Meta는 위치를 구분하지 않는다고 밝혀 왔습니다. 실익은 **캡션이 깔끔해 보이는 것** 쪽이고,
> 요청하신 대로 그렇게 갑니다.

두 파일(`caption.txt`, `hashtags.txt`)은 계속 씁니다. 자동 게시가 막히는 날에도 손 업로드가
가능해야 하니까요.

## 승인 게이트

`publish` 명령은 쓰기 호출 전에 반드시 멈춥니다.

```
  perfume-trailer  (run 2026-08-28T04-12-33)

  video     perfume-trailer.mp4
            30.0s · 1080x1920 · h264/aac · 18.4 MB      ✓ 릴스 탭 노출 조건 충족
  cover     cover.jpg  (2.0s 프레임 + 문구)
  caption   412자                                        ✓
  tags      첫 댓글로 12개
  account   @your_handle · 오늘 남은 게시 가능 수 97 · 토큰 43일

  ─ 캡션 ─────────────────────────
  (전문 출력)
  ─ 첫 댓글 ──────────────────────
  #AI영상 #higgsfield ...
  ────────────────────────────────

  이대로 게시할까요? [y/N]
```

- TTY가 아니면(스크립트·CI) 프롬프트 대신 **에러**로 멈춥니다. `--yes`를 명시해야만 통과합니다.
- `--dry-run`은 1~3단계까지만 하고 URL 두 개를 출력한 뒤 종료합니다. 브라우저로 열어보면
  Meta가 무엇을 가져갈지 그대로 확인됩니다. 첫 게시 전에 이걸 먼저 돌려보는 걸 권합니다.

## 중복 게시 방지

가장 위험한 실패는 "게시는 됐는데 응답을 못 받아서 다시 게시"입니다. 세 겹으로 막습니다.

1. `run.json`에 `mediaId`가 있으면 `publish`는 즉시 거부합니다 (`--force`로만 해제).
2. `media_publish` 호출은 **절대 자동 재시도하지 않습니다.** 다른 모든 호출은 재시도합니다.
3. 그 호출이 네트워크 오류로 실패하면, 재시도 대신 `GET /me/media?limit=1`로 방금 것이
   실제로 올라갔는지 확인한 뒤 사람에게 판단을 넘깁니다.

## 모듈 구조

새로 만들 파일은 3개, 손볼 파일은 5개입니다.

```
src/
  instagram.ts   신규 — Graph 클라이언트
                        createContainer / waitForContainer / publishContainer
                        addComment / publishingLimit / tokenInfo / accountInfo
  storage.ts     신규 — R2 (S3 호환) 업로드·서명 URL·삭제
  publish.ts     신규 — 흐름 오케스트레이션 + 승인 게이트 + preflight
  ffmpeg.ts      수정 — extractCover / drawCoverText
  caption.ts     수정 — buildCaption / buildHashtags 분리
  concept.ts     수정 — cover 블록 스키마
  config.ts      수정 — instagramConfig() / storageConfig(),
                        configStatus()에 추가해 doctor가 같이 점검
  state.ts       수정 — RunState에 publish 블록
  cli.ts         수정 — publish 명령과 플래그
  pipeline.ts    수정 — 커버 생성 + hashtags.txt 사이드카
```

`instagram.ts`는 `higgsfield.ts`와 같은 모양 — 얇은 함수 묶음, 상태 없음.
`publish.ts`가 `pipeline.ts`처럼 로깅과 체크포인트를 담당합니다.

### state.ts 확장

```ts
export interface PublishState {
  status: 'uploaded' | 'container' | 'published' | 'failed';
  videoKey?: string;      // R2 객체 키 — 정리할 때 필요
  coverKey?: string;
  videoUrl?: string;      // Meta에 넘긴 URL
  coverUrl?: string;
  creationId?: string;
  mediaId?: string;       // 있으면 재게시 금지
  permalink?: string;
  commentId?: string;     // 첫 댓글 — 없으면 태그를 손으로 달아야 함
  publishedAt?: string;
  error?: string;
}
```

## API 호출 상세

**컨테이너 생성**

```
POST /{ig-user-id}/media
  media_type=REELS
  video_url=<서명된 R2 URL>
  cover_url=<서명된 R2 URL>        # 없으면 thumb_offset=0
  caption=<본문, 해시태그 없음>
  share_to_feed=true               # 릴스를 프로필 피드에도 노출
→ { "id": "<creation_id>" }
```

**처리 대기** — Meta가 URL로 영상을 받아가 트랜스코딩하는 구간입니다.

```
GET /{creation_id}?fields=status_code,status
  status_code: IN_PROGRESS | FINISHED | ERROR | EXPIRED | PUBLISHED
```

30초 클립이면 보통 30초~2분입니다. **10초 간격 + 지수 백오프, 최대 5분**으로 폴링하고,
`ERROR`면 `status`의 사람이 읽을 수 있는 사유를 그대로 띄웁니다 (대부분 "URL을 못 가져감").

**게시와 첫 댓글**

```
POST /{ig-user-id}/media_publish   creation_id=<creation_id>   → { "id": "<media_id>" }
POST /{media-id}/comments          message=<해시태그>
```

**쿼터** — 24시간 이동 구간 기준이고 Meta 문서상 숫자가 오락가락합니다(25/50/100).
하드코딩하지 않고 매번 조회해서 preflight에 씁니다.

```
GET /{ig-user-id}/content_publishing_limit?fields=config,quota_usage
```

### 규격

우리 출력(1080x1920 / 30fps / H.264 / AAC)은 이미 요구사항을 만족합니다. preflight에서
`probeDuration`으로 한 번 더 확인만 합니다.

- 컨테이너 MP4/MOV, 비디오 H.264, 오디오 AAC
- **5~90초 + 9:16이어야 릴스 탭에 노출**됩니다. 벗어나면 게시는 되지만 일반 영상이 됩니다.
  `concept.ts`의 `REEL_MIN_SECONDS`/`REEL_MAX_SECONDS`가 이미 이 값입니다.
- 커버 권장 1080x1920. 9:16이 아니면 인스타가 가운데를 잘라냅니다 — 우리는 이미 9:16.
- 캡션 2,200자 / 해시태그 30개 / 댓글 2,200자

## R2 설계

Cloudflare R2를 쓰는 이유는 무료 티어(10GB)에 **송신 요금이 0원**이기 때문입니다.
Meta가 영상을 통째로 받아가는 구조라 S3에서는 이 부분이 과금됩니다.

- **버킷은 비공개, 서명 URL(2시간) 발급.** 공개 버킷보다 안전합니다. 혹시 Meta 페처가
  쿼리스트링 URL을 거부하면 그때 공개 버킷으로 내려가고, 그 경우에도 게시 직후 삭제는 유지합니다.
- S3 호환이라 `@aws-sdk/client-s3` + `@aws-sdk/s3-request-presigner`를 그대로 씁니다.
  엔드포인트는 `https://<account-id>.r2.cloudflarestorage.com`.
- 키는 `reels/<concept>/<run-id>.mp4`, `reels/<concept>/<run-id>.jpg`.
- 게시 성공 후 둘 다 삭제. 삭제 실패해도 게시는 성공이므로 경고만 남기고, 버킷에
  **1일 수명 규칙**을 걸어 새는 파일이 없게 합니다.

## 환경 변수

```bash
# --- Instagram (Instagram Login) ---
IG_USER_ID=17841400000000000
IG_ACCESS_TOKEN=               # 장기 토큰(60일)
IG_API_VERSION=v23.0           # Meta 변경 로그 보고 올리기

# --- Cloudflare R2 ---
R2_ACCOUNT_ID=
R2_ACCESS_KEY_ID=
R2_SECRET_ACCESS_KEY=
R2_BUCKET=hixfield-reels

# --- 선택 ---
COVER_FONT=assets/fonts/Pretendard-Bold.ttf
```

`config.ts`의 기존 방식(변수 이름을 그대로 말해주는 에러 메시지)을 따르고,
`configStatus()`에 두 섹션을 추가해 `npm run doctor`가 이렇게 나오게 합니다.

```
Credentials
  ✓ higgsfield configured
  ✓ instagram configured — @your_handle, 토큰 만료까지 43일
  ✓ r2 configured — bucket hixfield-reels 접근 가능
```

## 토큰 수명

Instagram Login 방식에는 만료 없는 토큰이 없습니다. 60일마다 갱신해야 하고, 만료되면
게시가 `OAuthException`으로 죽습니다. 운영 항목으로 설계에 넣습니다.

- `npm run auth:refresh` — `GET /refresh_access_token?grant_type=ig_refresh_token`
  (24시간 이상 지났고 아직 살아있는 토큰만 교환 가능)
- doctor의 잔여일 표시, **14일 미만이면 경고**
- 갱신을 잊는 게 이 시스템의 가장 현실적인 고장 원인입니다. 나중에 스케줄 게시로 갈 때
  월 1회 갱신을 같이 걸어두는 걸 권합니다.

## 실패 모드

| 상황 | 감지 | 대응 |
|---|---|---|
| 토큰 만료 | preflight `debug_token` | 업로드 전 중단 + 갱신 명령 안내 |
| 쿼터 소진 | preflight `content_publishing_limit` | 업로드 전 중단 (헛된 업로드 방지) |
| 컨테이너 ERROR | 폴링의 `status` | 사유 출력, R2 객체 유지하고 종료 |
| 컨테이너 EXPIRED (24h) | 폴링 | 같은 에셋으로 컨테이너만 재생성 |
| 서명 URL 만료 | 컨테이너 ERROR로 관측 | 만료 2시간으로 넉넉히, 재실행 시 재업로드 |
| publish 응답 유실 | 예외 | **재시도 금지** — 최근 미디어 조회 후 사람에게 |
| 첫 댓글 실패 | 예외 | 게시는 성공 처리, 태그 출력하고 경고 |
| 커버 폰트 없음 | 파일 확인 | 문구 없이 프레임만 커버로 |
| R2 삭제 실패 | 예외 | 경고만, 수명 규칙이 처리 |

## 구현 순서

각 단계가 끝날 때마다 실제로 돌려볼 수 있게 잘랐습니다.

1. **Meta 앱 + 토큰 준비** (코드 아님, 사람이 30분) — 아래 "사전 준비"
2. **커버 + 해시태그 분리** — `make`만으로 `cover.jpg`, `hashtags.txt`가 나오게.
   외부 의존 없이 지금 당장 확인 가능한 부분
3. **storage.ts + `publish --dry-run`** — R2 업로드하고 URL 2개 출력. Meta 호출 없음.
   이 URL이 브라우저에서 열리면 절반은 끝난 겁니다
4. **instagram.ts + preflight/doctor** — 계정·쿼터·토큰 조회. 읽기 호출만
5. **컨테이너 → 폴링 → 게시 → 첫 댓글 + 승인 게이트** — 여기서 첫 게시
6. **cleanup, 체크포인트 재개, `--force`**

## 사전 준비 (사람이 해야 할 일)

1. developers.facebook.com에서 앱 생성 → **Instagram** 제품 추가 →
   "Instagram business login" 설정 (페이스북 페이지 연결 불필요)
2. `instagram_business_basic`, `instagram_business_content_publish` 권한.
   **본인 계정에만 올리는 용도면 앱 심사 불필요** — 개발 모드에서 본인 계정을
   Instagram 테스터로 추가하면 됩니다
3. 장기 액세스 토큰 발급 → `IG_ACCESS_TOKEN`
4. `GET /me?fields=user_id`로 `IG_USER_ID` 확인
5. Cloudflare 가입 → R2 버킷 생성 → API 토큰 발급 (Object Read & Write)
6. (선택) 한글 커버 문구용 TTF를 `assets/fonts/`에

명령어 위주의 절차는 `docs/instagram-setup.md`에 따로 적습니다.

---

**콘텐츠 전략은 별도 문서로 갑니다** → `docs/content-strategy.md`
