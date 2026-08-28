# 인스타그램 자동 게시 — 캐러셀

조판까지 끝난 카드 10장을 인스타에 올리는 단계입니다.

## 정해진 것

| 항목 | 결정 |
|---|---|
| 방식 | Meta 공식 Content Publishing API |
| 인증 | **Instagram Login** (`graph.instagram.com`) — 페이스북 페이지 미연결 |
| 미디어 | `CAROUSEL` — 이미지 10장 |
| 자동화 수준 | 조판 → **사람이 승인** → 게시 |
| 호스팅 | Cloudflare R2 (무료 티어), 게시 후 삭제 |
| 해시태그 | 첫 댓글로 분리 |

핵심 제약: **공식 API는 로컬 파일을 받지 않습니다.** `image_url`에 공개 HTTPS 주소를 주면
Meta 서버가 그 URL로 직접 이미지를 가지러 옵니다. 카드가 10장이니 **R2에 올릴 객체도 10개**입니다.

## 전체 흐름

```
npm run publish -- --episode 2026-09-01-quit
  │
  ├─ 1. preflight    이미지 10장 존재·규격, 캡션 길이, 토큰 만료, 게시 쿼터  (쓰기 없음)
  ├─ 2. 승인 게이트   1번 카드 + 캡션 + 해시태그를 출력하고 y 입력 대기
  ├─ 3. upload       R2에 10장 병렬 업로드 → 서명 URL 10개 (2시간 만료)
  ├─ 4. children     POST /{ig-user-id}/media × 10   (is_carousel_item=true, image_url)
  ├─ 5. parent       POST /{ig-user-id}/media        (CAROUSEL, children=[...], caption)
  ├─ 6. publish      POST /{ig-user-id}/media_publish (creation_id)
  ├─ 7. comment      POST /{media-id}/comments        (해시태그)  ← 실패해도 게시는 성공
  └─ 8. cleanup      R2 객체 10개 삭제 + state.json에 media_id/permalink 기록
```

단계마다 `state.json`에 체크포인트합니다. 5번에서 실패하면 재업로드도 child 재생성도 없이
5번부터 이어갑니다.

## 인증 — Instagram Login

페이스북 페이지가 연결돼 있지 않으므로 Instagram Login으로 갑니다. 페이지를 만들 필요도,
비즈니스 관리자를 거칠 필요도 없습니다. 대신 만료 없는 페이지 토큰을 못 써서
**60일 토큰 갱신이 필수 운영 항목**이 됩니다.

```
호스트   https://graph.instagram.com
권한     instagram_business_basic, instagram_business_content_publish
계정 ID  GET /me?fields=user_id,username
```

## API 호출 상세

**자식 컨테이너 — 카드 한 장당 하나, 10번**

```
POST /{ig-user-id}/media
  image_url=<서명된 R2 URL>
  is_carousel_item=true
→ { "id": "<child_id>" }
```

순서가 곧 카드 순서입니다. 병렬로 만들되 **결과 배열의 순서는 반드시 유지**해야 합니다.
여기서 순서가 섞이면 이야기가 뒤죽박죽으로 올라갑니다 — 게시 후에는 수정이 안 되니
치명적입니다.

**부모 컨테이너**

```
POST /{ig-user-id}/media
  media_type=CAROUSEL
  children=<child_id 10개, 순서대로>
  caption=<본문, 해시태그 없음>
→ { "id": "<creation_id>" }
```

**상태 확인** — 이미지는 영상과 달리 트랜스코딩이 없어 보통 즉시 `FINISHED`입니다.
그래도 확인은 합니다. 2초 간격, 최대 60초.

```
GET /{creation_id}?fields=status_code,status
  status_code: IN_PROGRESS | FINISHED | ERROR | EXPIRED | PUBLISHED
```

`ERROR`면 `status`의 사람이 읽을 수 있는 사유를 그대로 띄웁니다 (대부분 "URL을 못 가져감").

**게시와 첫 댓글**

```
POST /{ig-user-id}/media_publish   creation_id=<creation_id>   → { "id": "<media_id>" }
POST /{media-id}/comments          message=<해시태그>
```

**쿼터** — 24시간 이동 구간 기준. Meta 문서상 숫자가 오락가락합니다(25/50/100).
하드코딩하지 않고 매번 조회합니다. 주 3회 발행이라 걸릴 일은 없지만 preflight에 표시는 합니다.

```
GET /{ig-user-id}/content_publishing_limit?fields=config,quota_usage
```

### 규격

- **캐러셀 최대 10장.** 우리 구성이 정확히 10장이라 여유가 없습니다 —
  조판이 11장을 뱉으면 preflight에서 막습니다
- 이미지 JPEG, 1080 × 1350 (4:5)
- 캡션 2,200자 / 해시태그 30개 / 댓글 2,200자

## 승인 게이트

`publish`는 쓰기 호출 전에 반드시 멈춥니다.

```
  퇴사 통보하고 나온 날   (2026-09-01-quit)

  cards     10장 · 1080x1350 · 총 4.2 MB          ✓
  caption   180자                                  ✓
  tags      첫 댓글로 8개
  account   @your_handle · 오늘 남은 게시 가능 수 97 · 토큰 43일

  ─ 1번 카드 ─────────────────────
  "퇴사한다고 말한 날, 이상하게 아무렇지 않았다"
  ─ 캡션 ─────────────────────────
  (전문)
  ─ 첫 댓글 ──────────────────────
  #퇴사 #직장인 #공감툰 ...
  ────────────────────────────────

  이대로 게시할까요? [y/N]
```

- TTY가 아니면 프롬프트 대신 **에러**로 멈춥니다. `--yes`를 명시해야 통과합니다.
- `--dry-run`은 1~3단계까지만 하고 URL 10개를 출력합니다. Meta 호출 없음.
  첫 게시 전에 이걸 먼저 돌려보세요.

## 중복 게시 방지

가장 위험한 실패는 "게시는 됐는데 응답을 못 받아서 다시 게시"입니다. 세 겹으로 막습니다.

1. `state.json`에 `mediaId`가 있으면 `publish`는 즉시 거부합니다 (`--force`로만 해제)
2. `media_publish` 호출은 **절대 자동 재시도하지 않습니다.** 다른 호출은 재시도합니다
3. 그 호출이 네트워크 오류로 실패하면, 재시도 대신 `GET /me/media?limit=1`로 방금 것이
   올라갔는지 확인한 뒤 사람에게 판단을 넘깁니다

## R2 설계

- **버킷 비공개 + 서명 URL(2시간).** 공개 버킷보다 안전합니다. Meta 페처가 쿼리스트링 URL을
  거부하면 그때 공개 버킷으로 내려가고, 그 경우에도 게시 직후 삭제는 유지합니다
- S3 호환이라 `@aws-sdk/client-s3` + `@aws-sdk/s3-request-presigner` 사용.
  엔드포인트는 `https://<account-id>.r2.cloudflarestorage.com`
- 키는 `cards/<episode-id>/01.jpg` … `10.jpg`
- 게시 성공 후 일괄 삭제. 실패해도 게시는 성공이므로 경고만 남기고, 버킷에
  **1일 수명 규칙**을 걸어 새는 파일이 없게 합니다
- 카드 10장이면 편당 5MB 남짓, 무료 티어 10GB로 몇 년 씁니다

## state.json

```ts
interface PublishState {
  status: 'uploaded' | 'children' | 'container' | 'published' | 'failed';
  assetKeys?: string[];    // R2 키 10개 — 정리할 때 필요
  assetUrls?: string[];    // Meta에 넘긴 URL, 카드 순서
  childIds?: string[];     // 자식 컨테이너, 카드 순서
  creationId?: string;
  mediaId?: string;        // 있으면 재게시 금지
  permalink?: string;
  commentId?: string;      // 없으면 해시태그를 손으로 달아야 함
  publishedAt?: string;
  error?: string;
}
```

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
R2_BUCKET=
```

`npm run doctor`가 이렇게 나오게 합니다.

```
  ✓ openai configured
  ✓ instagram configured — @your_handle, 토큰 만료까지 43일
  ✓ r2 configured — bucket 접근 가능
  ✓ font  assets/fonts/Pretendard-Bold.ttf
```

## 토큰 수명

Instagram Login에는 만료 없는 토큰이 없습니다. 60일마다 갱신해야 하고 만료되면 게시가
`OAuthException`으로 죽습니다.

- `npm run auth:refresh` — `GET /refresh_access_token?grant_type=ig_refresh_token`
  (24시간 이상 지났고 아직 살아있는 토큰만 교환 가능)
- doctor에 잔여일 표시, **14일 미만이면 경고**
- **갱신을 잊는 게 이 시스템의 가장 현실적인 고장 원인입니다.** 주 3회 연재 중에
  토큰이 죽으면 연재가 끊깁니다

## 실패 모드

| 상황 | 감지 | 대응 |
|---|---|---|
| 토큰 만료 | preflight `debug_token` | 업로드 전 중단 + 갱신 안내 |
| 쿼터 소진 | preflight `content_publishing_limit` | 업로드 전 중단 |
| 카드가 10장 초과 | preflight | 중단 — 캐러셀 상한 |
| child 일부 실패 | 응답 | 성공분은 유지하고 실패분만 재생성 |
| **카드 순서 뒤바뀜** | child 배열 순서 검증 | 게시 후 수정 불가라 preflight에서 강하게 확인 |
| 컨테이너 ERROR | 폴링의 `status` | 사유 출력, R2 객체 유지하고 종료 |
| 컨테이너 EXPIRED (24h) | 폴링 | 같은 에셋으로 컨테이너만 재생성 |
| publish 응답 유실 | 예외 | **재시도 금지** — 최근 미디어 조회 후 사람에게 |
| 첫 댓글 실패 | 예외 | 게시는 성공 처리, 태그 출력하고 경고 |
| R2 삭제 실패 | 예외 | 경고만, 수명 규칙이 처리 |

## 구현 순서

1. **Meta 앱 + 토큰 준비** (코드 아님, 사람이 30분) — 아래 "사전 준비"
2. **storage.ts + `publish --dry-run`** — R2에 10장 올리고 URL 출력. Meta 호출 없음.
   URL이 브라우저에서 열리면 절반은 끝난 겁니다
3. **instagram.ts + preflight/doctor** — 계정·쿼터·토큰 조회. 읽기 호출만
4. **children → parent → publish → 첫 댓글 + 승인 게이트** — 여기서 첫 게시
5. **cleanup, 체크포인트 재개, `--force`**

## 사전 준비 (사람이 해야 할 일)

1. developers.facebook.com에서 앱 생성 → **Instagram** 제품 추가 →
   "Instagram business login" 설정 (페이스북 페이지 연결 불필요)
2. `instagram_business_basic`, `instagram_business_content_publish` 권한.
   **본인 계정에만 올리는 용도면 앱 심사 불필요** — 개발 모드에서 본인 계정을
   Instagram 테스터로 추가하면 됩니다
3. 장기 액세스 토큰 발급 → `IG_ACCESS_TOKEN`
4. `GET /me?fields=user_id`로 `IG_USER_ID` 확인
5. Cloudflare 가입 → R2 버킷 생성 → API 토큰 발급 (Object Read & Write)
6. 한글 폰트 TTF를 `assets/fonts/`에
