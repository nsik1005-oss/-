# 인스타그램 자동 게시 — 설계

기존 파이프라인은 `out/<concept>/<run-id>/`에 영상과 `caption.txt`를 만들어 놓고 멈춥니다.
이 문서는 그 뒤에 **게시 단계**를 붙이는 설계입니다. 생성부는 건드리지 않습니다.

## 정해진 것

| 항목 | 결정 |
|---|---|
| 방식 | Meta 공식 Content Publishing API |
| 계정 | 이미 프로페셔널(비즈니스/크리에이터) 계정 |
| 자동화 수준 | 생성 → **사람이 승인** → 게시 |
| 영상 호스팅 | Cloudflare R2 (무료 티어), 게시 후 삭제 |

핵심 제약 하나부터: **공식 API는 로컬 파일을 받지 않습니다.** `video_url`에 공개 HTTPS
주소를 주면 Meta 서버가 그 URL로 직접 영상을 가지러 옵니다. 그래서 "게시"는 실제로는
`업로드 → 컨테이너 생성 → 처리 대기 → 게시 → 정리` 다섯 단계입니다.

## 전체 흐름

```
npm run make -- --concept perfume-trailer     (기존 — 여기까지는 그대로)
  └─ out/perfume-trailer/<run-id>/perfume-trailer.mp4 + caption.txt

npm run publish -- --concept perfume-trailer --run-id <run-id>     (신규)
  │
  ├─ 1. preflight    영상 규격·캡션 길이·토큰 만료·게시 쿼터 확인   (API 쓰기 호출 없음)
  ├─ 2. 승인 게이트   캡션·길이·썸네일 시각을 출력하고 y 입력 대기
  ├─ 3. upload       R2에 업로드 → 서명된 공개 URL 발급 (2시간 만료)
  ├─ 4. container    POST /{ig-user-id}/media  (media_type=REELS, video_url, caption)
  ├─ 5. poll         GET /{creation-id}?fields=status_code  → FINISHED 까지 대기
  ├─ 6. publish      POST /{ig-user-id}/media_publish  (creation_id)
  └─ 7. cleanup      R2 객체 삭제 + run.json에 media_id/permalink 기록
```

각 단계는 `run.json`에 체크포인트됩니다. 생성부가 이미 그렇게 동작하니 같은 규칙을 씁니다 —
5번에서 실패하면 재업로드 없이 6번부터 이어갑니다.

## 승인 게이트

`publish` 명령은 쓰기 호출 전에 반드시 멈춥니다.

```
  perfume-trailer  (run 2026-08-28T04-12-33)

  video     out/perfume-trailer/2026-08-28T04-12-33/perfume-trailer.mp4
            30.0s · 1080x1920 · h264/aac · 18.4 MB          ✓ 릴스 탭 노출 조건 충족
  cover     00:02.0 지점 프레임
  caption   2,180자 · 해시태그 12개                          ✓
  account   @your_handle  ·  오늘 남은 게시 가능 수 97

  ─ 캡션 ─────────────────────────
  (전문 출력)
  ────────────────────────────────

  이대로 게시할까요? [y/N]
```

- TTY가 아니면(스크립트·CI) 프롬프트 대신 **에러**로 멈춥니다. `--yes`를 명시해야만 통과합니다.
- `--dry-run`은 1~3단계까지만 하고 URL을 출력한 뒤 종료합니다. 브라우저로 URL을 열어보면
  Meta가 무엇을 가져갈지 그대로 확인할 수 있습니다. 첫 게시 전에 이걸 먼저 돌려보는 걸 권합니다.

## 중복 게시 방지

가장 위험한 실패는 "게시는 됐는데 응답을 못 받아서 다시 게시"입니다. 세 겹으로 막습니다.

1. `run.json`에 `mediaId`가 있으면 `publish`는 즉시 거부합니다 (`--force`로만 해제).
2. `media_publish` 호출은 **절대 자동 재시도하지 않습니다.** 다른 모든 호출은 재시도합니다.
3. 그 호출이 네트워크 오류로 실패하면, 재시도 대신 `GET /{ig-user-id}/media?limit=1`로
   방금 것이 실제로 올라갔는지 확인한 뒤 사람에게 판단을 넘깁니다.

## 모듈 구조

새로 만들 파일은 3개, 손볼 파일은 4개입니다.

```
src/
  instagram.ts   신규 — Graph API 클라이언트
                        createContainer / waitForContainer / publishContainer
                        publishingLimit / tokenInfo / accountInfo
  storage.ts     신규 — R2 (S3 호환) 업로드·서명 URL·삭제
  publish.ts     신규 — 위 흐름의 오케스트레이션 + 승인 게이트 + preflight
  config.ts      수정 — instagramConfig() / storageConfig() 섹션 추가,
                        configStatus()에 두 섹션 추가해 doctor가 같이 점검
  state.ts       수정 — RunState에 publish 블록 추가
  cli.ts         수정 — publish 명령과 플래그
  concept.ts     수정 — coverAt(초) 선택 필드, firstComment 선택 필드
```

`instagram.ts`는 `higgsfield.ts`와 같은 모양으로 씁니다 — 얇은 함수 묶음, 상태 없음.
`publish.ts`가 `pipeline.ts`처럼 로깅과 체크포인트를 담당합니다.

### state.ts 확장

```ts
export interface PublishState {
  status: 'uploaded' | 'container' | 'published' | 'failed';
  assetKey?: string;      // R2 객체 키 — 정리할 때 필요
  assetUrl?: string;      // Meta에 넘긴 URL
  creationId?: string;    // 컨테이너 id
  mediaId?: string;       // 게시된 미디어 id — 있으면 재게시 금지
  permalink?: string;
  publishedAt?: string;
  error?: string;
}

export interface RunState {
  // ...기존 그대로
  publish?: PublishState;
}
```

## API 호출 상세

두 가지 인증 방식이 있고 엔드포인트 호스트만 다릅니다. 어느 쪽이든 코드는
`{baseUrl, igUserId, accessToken}` 세 개만 알면 되도록 감쌉니다.

| | Instagram Login | Facebook Login |
|---|---|---|
| 호스트 | `graph.instagram.com` | `graph.facebook.com` |
| 권한 | `instagram_business_basic`, `instagram_business_content_publish` | `instagram_basic`, `instagram_content_publish`, `pages_show_list` |
| 페이스북 페이지 | 불필요 | 연결 필요 |

**컨테이너 생성**

```
POST /{ig-user-id}/media
  media_type=REELS
  video_url=<서명된 R2 URL>
  caption=<caption.txt 내용>
  thumb_offset=<coverAt * 1000>     # 선택, 기본 0 = 첫 프레임
  share_to_feed=true                # 릴스를 프로필 피드에도 노출
→ { "id": "<creation_id>" }
```

**처리 대기** — Meta가 URL로 영상을 받아가 트랜스코딩하는 구간입니다.

```
GET /{creation_id}?fields=status_code,status
  status_code: IN_PROGRESS | FINISHED | ERROR | EXPIRED | PUBLISHED
```

30초 클립이면 보통 30초~2분입니다. **10초 간격 + 지수 백오프, 최대 5분**으로 폴링하고,
`ERROR`면 `status` 필드의 사람이 읽을 수 있는 사유를 그대로 띄웁니다 (대부분 "URL을 못 가져감").

**게시**

```
POST /{ig-user-id}/media_publish
  creation_id=<creation_id>
→ { "id": "<media_id>" }
```

**쿼터** — 24시간 이동 구간 기준이고 Meta 문서상 숫자가 오락가락합니다(25/50/100).
하드코딩하지 않고 매번 조회해서 preflight에 씁니다.

```
GET /{ig-user-id}/content_publishing_limit?fields=config,quota_usage
```

### 영상 규격

우리 출력(1080x1920 / 30fps / H.264 / AAC)은 이미 요구사항을 만족합니다. preflight에서
`probeDuration`으로 한 번 더 확인만 합니다.

- 컨테이너 MP4/MOV, 비디오 H.264, 오디오 AAC
- **5~90초 + 9:16이어야 릴스 탭에 노출**됩니다. 벗어나면 게시는 되지만 일반 영상으로 취급됩니다.
  `concept.ts`의 `REEL_MIN_SECONDS`/`REEL_MAX_SECONDS`가 이미 이 값이라, 생성 때 뜨던
  경고가 게시 때는 확인 질문으로 한 번 더 나옵니다.
- 캡션 2,200자 / 해시태그 30개 — `caption.ts`가 이미 지킵니다.

## R2 설계

Cloudflare R2를 쓰는 이유는 무료 티어(10GB 저장)에 **송신 요금이 0원**이기 때문입니다.
Meta가 영상을 통째로 받아가는 구조라 S3에서는 이 부분이 과금됩니다.

- **버킷은 비공개로 두고 서명 URL(2시간)을 발급합니다.** 공개 버킷 + 추측 불가능한 키
  방식보다 안전합니다. 혹시 Meta 페처가 쿼리스트링 URL을 거부하면 그때 공개 버킷으로
  내려가면 되고, 그 경우에도 게시 직후 삭제는 그대로 갑니다.
- S3 호환 API라 `@aws-sdk/client-s3` + `@aws-sdk/s3-request-presigner`를 그대로 씁니다.
  엔드포인트는 `https://<account-id>.r2.cloudflarestorage.com`.
- 키는 `reels/<concept>/<run-id>.mp4`.
- 게시 성공 후 삭제합니다. 삭제가 실패해도 게시는 성공이므로 경고만 남기고, 버킷에
  **1일 수명 규칙**을 걸어 두면 새는 파일이 없습니다.

## 환경 변수

```bash
# --- Instagram ---
IG_LOGIN_MODE=instagram        # instagram | facebook
IG_USER_ID=17841400000000000
IG_ACCESS_TOKEN=               # 장기 토큰(60일)
IG_API_VERSION=v23.0           # Meta 변경 로그 보고 올리기

# --- Cloudflare R2 ---
R2_ACCOUNT_ID=
R2_ACCESS_KEY_ID=
R2_SECRET_ACCESS_KEY=
R2_BUCKET=hixfield-reels
```

`config.ts`의 기존 방식(변수 이름을 그대로 말해주는 에러 메시지)을 따르고,
`configStatus()`에 두 섹션을 추가해 `npm run doctor`가 이렇게 나오게 합니다.

```
Credentials
  ✓ higgsfield configured
  ✓ instagram configured — @your_handle, 토큰 만료까지 43일
  ✓ r2 configured — bucket hixfield-reels 접근 가능
```

토큰 잔여일은 `GET /debug_token`으로 읽습니다. **14일 미만이면 경고**를 띄웁니다.

## 토큰 수명

장기 토큰은 60일짜리이고 자동 갱신되지 않습니다. 만료되면 게시가 조용히 실패하는 게 아니라
`OAuthException`으로 죽으니, 이걸 운영 문제로 보고 설계에 넣습니다.

- `npm run auth:refresh` — 24시간 이상 지났고 아직 살아있는 토큰을 새 60일 토큰으로 교환.
  - Instagram Login: `GET /refresh_access_token?grant_type=ig_refresh_token`
  - Facebook Login: `GET /oauth/access_token?grant_type=fb_exchange_token`
- Facebook Login 방식에서 장기 사용자 토큰으로 뽑은 **페이지 토큰은 만료되지 않습니다.**
  운영을 오래 갈 거면 이쪽이 편합니다. 그래서 아래 질문 1번이 중요합니다.
- doctor의 잔여일 경고가 1차 방어선입니다.

## 실패 모드

| 상황 | 감지 | 대응 |
|---|---|---|
| 토큰 만료 | preflight `debug_token` | 업로드 전에 중단 + 갱신 명령 안내 |
| 쿼터 소진 | preflight `content_publishing_limit` | 업로드 전에 중단 (헛된 업로드 방지) |
| 컨테이너 ERROR | 폴링의 `status` | 사유 그대로 출력, R2 객체 유지하고 종료 |
| 컨테이너 EXPIRED (24h) | 폴링 | 같은 에셋으로 컨테이너만 다시 생성 |
| 서명 URL 만료 | 컨테이너 ERROR로 관측 | 만료를 2시간으로 넉넉히, 재실행 시 재업로드 |
| publish 응답 유실 | 예외 | **재시도 금지** — 최근 미디어 조회로 확인 후 사람에게 |
| R2 삭제 실패 | 예외 | 경고만, 수명 규칙이 처리 |

## 구현 순서

각 단계가 끝날 때마다 실제로 돌려볼 수 있게 잘랐습니다.

1. **Meta 앱 + 토큰 준비** (코드 아님, 사람이 30분) — 아래 "사전 준비" 참고
2. **storage.ts + `publish --dry-run`** — R2 업로드하고 URL 출력까지. 이 URL이 브라우저에서
   재생되면 절반은 끝난 겁니다. Meta 호출은 아직 없음
3. **instagram.ts + preflight/doctor** — 계정 정보·쿼터·토큰 잔여일 조회. 읽기 호출만
4. **컨테이너 생성 → 폴링 → 게시 + 승인 게이트** — 여기서 첫 게시
5. **cleanup, 체크포인트 재개, `--force`, 첫 댓글(선택)**

## 사전 준비 (사람이 해야 할 일)

코드를 쓰기 전에 이게 되어 있어야 합니다.

1. developers.facebook.com에서 앱 생성 → Instagram 제품 추가
2. 위 표의 권한 요청. **본인 계정에 올리는 용도면 앱 심사 불필요**합니다 —
   개발 모드에서 본인 계정을 테스터로 넣으면 됩니다
3. 장기 액세스 토큰 발급 후 `IG_ACCESS_TOKEN`에
4. `IG_USER_ID` 확인 (Instagram Login이면 `GET /me?fields=user_id`)
5. Cloudflare 가입 → R2 버킷 생성 → API 토큰 발급 (Object Read & Write)

이 절차는 별도 `docs/instagram-setup.md`에 스크린샷 없이 명령어 위주로 따로 적겠습니다.

## 아직 못 정한 것

1. **페이스북 페이지 연결 여부** — 계정 설정에 페이지가 연결돼 있는지에 따라 Instagram Login /
   Facebook Login이 갈립니다. 페이지가 없으면 Instagram Login이 훨씬 간단하고, 있으면
   Facebook Login 쪽이 토큰 만료가 없어 운영이 편합니다.
2. **썸네일** — `thumb_offset`(영상의 n초 프레임)으로 갈지, 별도 커버 이미지를 만들어
   `cover_url`로 올릴지. 전자가 훨씬 단순해서 기본값으로 잡아 뒀습니다.
3. **해시태그를 첫 댓글로 뺄지** — 캡션을 깔끔하게 두고 싶으면 게시 직후
   `POST /{media-id}/comments`로 해시태그만 따로 답니다. 한 줄이면 되는데, 지금은
   캡션에 같이 넣는 현재 방식을 유지해 뒀습니다.
