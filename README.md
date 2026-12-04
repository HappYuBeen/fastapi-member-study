# 📚 FastAPI 회원관리 v2 — 공부 기록

> FastAPI + MySQL(PyMySQL)로 회원가입 · 조회 · 비밀번호 변경 · 탈퇴 기능을 만들었습니다.
> v1에서는 `main.py` 한 파일에 모든 코드가 있었는데, v2에서는 **역할별로 파일을 나누는 실무형 구조(MVC)** 로 바꿨습니다.
> 아래는 그 과정에서 공부한 내용을 정리한 것입니다.

## 목차

1. [만든 기능](#1-만든-기능)
2. [실행 방법](#2-실행-방법)
3. [v1 → v2 무엇이 바뀌었나](#3-v1--v2-무엇이-바뀌었나)
4. [공부한 내용](#4-공부한-내용)
5. [요청이 처리되는 흐름](#5-요청이-처리되는-흐름)
6. [정리 Q&A](#6-정리-qa)
7. [회고](#7-회고)

---

## 1. 만든 기능

| 기능 | JSON API (Postman) | 화면 (브라우저) | 성공 | 실패 |
|---|---|---|---|---|
| 회원가입 | `POST /api/users` | `POST /signup` | 201 | 422 입력 오류, 409 번호 중복 |
| 목록 조회 | `GET /api/users` | `GET /` | 200 | |
| 상세 조회 | `GET /api/users/{id}` | `GET /users/{id}` | 200 | 404 없음 |
| 비밀번호 변경 | `PUT /api/users/{id}/password` | `POST /users/{id}/password` | 200 | 401 틀림, 400 같은 비번 |
| 회원 탈퇴 | `DELETE /api/users/{id}` | `POST /users/{id}/delete` | 200 | 401 틀림, 404 없음 |

같은 기능을 **API(JSON)와 화면(HTML) 두 가지 방식**으로 제공하고, 둘 다 같은 `services` 함수를 사용합니다.

---

## 2. 실행 방법

```bash
pip install -r requirements.txt

# DB 비밀번호는 코드에 쓰지 않고 환경변수로 넣는다 (PowerShell)
$env:DB_PASSWORD="본인 MySQL 비밀번호"

uvicorn main:app --reload
```

- 화면: http://127.0.0.1:8000
- API 문서: http://127.0.0.1:8000/docs
- DB(`fastapi_db`)와 `user` 테이블은 서버가 켜질 때 `init_db()`가 자동으로 만듭니다.

---

## 3. v1 → v2 무엇이 바뀌었나

| | v1 | v2 |
|---|---|---|
| 파일 | `main.py` 한 파일 | `config` · `database` · `schemas` · `security` · `crud` · `services` · `routers` 로 분리 |
| 라우트 등록 | `@app.get(...)` | `router = APIRouter()` → `@router.get(...)` → `app.include_router(router)` |
| DB 연결 | 함수마다 `with get_connection()` | `conn=Depends(get_db)`로 FastAPI가 요청마다 넣어 줌 |
| 연결 횟수 (회원가입 1번) | **2번** (INSERT 1번 + 조회 1번) | **1번** (같은 conn 재사용) |
| DB 설정 | 코드에 직접 작성 | `os.getenv()`로 환경변수에서 읽음 |

```
v2/
├── main.py                 # 앱 생성, lifespan(init_db), 라우터 등록
├── app/
│   ├── config.py           # ① DB 접속 정보 (환경변수)
│   ├── database.py         # ② 연결 생성, get_db, init_db
│   ├── schemas.py          # ③ Pydantic 모델 (입력 검증 · 응답 형식)
│   ├── security.py         # ④ bcrypt 해시
│   ├── crud.py             # ⑤ SQL만
│   ├── services.py         # ⑥ 업무 규칙 (에러 판단)
│   └── routers/
│       ├── api_users.py    # ⑦ JSON API
│       └── pages.py        # ⑧ HTML 화면
└── templates/              # Jinja2 (base · index · signup · detail)
```

---

## 4. 공부한 내용

### 4-1. 계층을 나누는 이유 — routers → services → crud

```
routers  : 요청을 받고, 응답 형태(HTML/JSON)를 정한다      "누가 뭘 요청했지?"
services : 규칙을 판단하고 에러를 낸다 (409·404·401·400)   "해도 되는 요청인가?"
crud     : SQL만 실행한다                                   "DB에서 어떻게 꺼내지?"
```

- `api_users.py`와 `pages.py`는 응답 모양만 다르고 **같은 `services` 함수를 호출**합니다. 규칙을 한 곳에만 쓰면 되니 API와 화면의 동작이 어긋나지 않습니다.
- `crud`는 규칙을 모르고 SQL만 압니다. 덕분에 "중복이면 409" 같은 판단은 `services`에서만 찾으면 됩니다.

### 4-2. 의존성 주입 — `Depends(get_db)`와 `yield`

```python
# database.py
def get_db():
    conn = get_connection()
    try:
        yield conn          # 여기서 멈추고 라우터 함수 실행
    finally:
        conn.close()        # 응답이 끝나면 (에러가 나도) 반드시 닫힘

# api_users.py
@router.get("", response_model=List[UserOut])
def api_get_users(conn=Depends(get_db)):
    return crud.get_users(conn)
```

- 라우터 함수가 연결을 직접 만들지 않고, **FastAPI가 만들어서 넣어 줍니다.** 이것이 의존성 주입입니다.
- `return`이 아니라 `yield`를 쓰는 이유: `return`하면 함수가 끝나서 `close()`할 기회가 없습니다. `yield`는 잠깐 멈췄다가 응답이 끝난 뒤 `finally`로 돌아옵니다.
- 그래서 **요청 1번 = 연결 1개**이고, router → services → crud가 모두 같은 `conn`을 씁니다. `crud` 함수들이 `conn`을 첫 번째 매개변수로 받는 이유도 이것입니다.

### 4-3. APIRouter와 lifespan

```python
# main.py
@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()       # 서버 시작 시 1번: DB·테이블 생성
    yield           # 여기서 서버가 요청을 받기 시작

app = FastAPI(title="회원 관리 v2", lifespan=lifespan)
app.include_router(api_users.router)
app.include_router(pages.router)
```

- `APIRouter(prefix="/api/users", tags=["회원 API"])`: 공통 주소와 `/docs` 그룹을 한 번에 지정합니다.
- `APIRouter(include_in_schema=False)`: 화면용 라우트는 `/docs`에 나오지 않게 합니다.
- `lifespan`도 `get_db`처럼 `yield` 앞은 시작할 때, 뒤는 종료할 때 실행됩니다.

### 4-4. Pydantic — 입력 검증과 응답 형식

```python
class UserCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=50)
    phone: str = Field(..., pattern=r"^010-\d{4}-\d{4}$")
    password: str = Field(..., min_length=8, max_length=20)

class UserOut(BaseModel):        # password 필드가 없다!
    id: int
    name: str
    phone: str
    created_at: datetime
```

- **입력**: API에서 `user: UserCreate`로 받으면 FastAPI가 자동 검증하고, 틀리면 **422**를 돌려줍니다.
- **출력**: `response_model=UserOut`을 지정하면 `UserOut`에 없는 필드는 응답에서 빠집니다. DB에서 password를 꺼내더라도 **응답에 비밀번호가 실수로 나가는 일을 막아 줍니다.**

### 4-5. bcrypt — 비밀번호는 해시로 저장

```python
def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
```

- DB에는 원래 비밀번호가 아니라 **해시값**만 저장합니다. DB가 유출돼도 원래 비밀번호를 알 수 없습니다.
- `gensalt()`가 매번 다른 소금(salt)을 넣기 때문에 **같은 비밀번호라도 해시값이 매번 다릅니다.** 그래서 `해시 == 해시`로 비교하면 안 되고 `checkpw()`로 확인해야 합니다.
- bcrypt는 bytes를 다루므로 `encode()`/`decode()`가 필요합니다.

### 4-6. SQL 파라미터 바인딩 — `%s`

```python
cur.execute("SELECT id, name, phone, created_at FROM user WHERE id = %s", (user_id,))
```

- 값을 f-string으로 SQL에 직접 붙이지 않고 `%s` 자리에 넘깁니다. PyMySQL이 값을 안전하게 처리해서 **SQL Injection을 막습니다.**
- 값이 1개여도 `(user_id,)`처럼 **쉼표를 붙여 튜플**로 넘겨야 합니다.
- INSERT · UPDATE · DELETE 후에는 `conn.commit()`을 해야 DB에 반영됩니다.

### 4-7. 중복 처리 — `IntegrityError → rollback → 409`

```python
def signup(conn, data: UserCreate) -> int:
    try:
        return crud.create_user(conn, data.name, data.phone, hash_password(data.password))
    except pymysql.err.IntegrityError:
        conn.rollback()
        raise HTTPException(status_code=409, detail="이미 가입된 휴대폰 번호입니다.")
```

- `phone` 컬럼이 `UNIQUE`라서 같은 번호로 INSERT하면 DB가 `IntegrityError`를 냅니다.
- "먼저 SELECT로 있는지 확인 → INSERT" 대신 **DB 제약 조건에 맡기고 에러를 잡는** 방식입니다. 두 요청이 동시에 와도 DB가 막아 줍니다.
- 실패한 작업은 `rollback()`으로 되돌린 뒤 409로 바꿔서 응답합니다.

### 4-8. 상태 코드 정리

| 코드 | 의미 | 이 프로젝트에서 |
|---|---|---|
| 200 | 성공 | 조회, 비밀번호 변경, 탈퇴 |
| 201 | 생성됨 | 회원가입 (API) |
| 303 | 다른 주소로 이동 | 화면에서 처리 후 리다이렉트 (PRG) |
| 400 | 잘못된 요청 | 새 비밀번호가 현재와 같음, 화면 입력값 오류 |
| 401 | 인증 실패 | 비밀번호 틀림 |
| 404 | 없음 | 없는 회원 id |
| 409 | 충돌 | 이미 가입된 휴대폰 번호 |
| 422 | 검증 실패 | API 입력 형식 오류 (Pydantic 자동) |

### 4-9. API와 화면은 에러 처리가 다르다

| | JSON API (`api_users.py`) | 화면 (`pages.py`) |
|---|---|---|
| 입력 받기 | JSON 바디 → `UserCreate` 자동 변환 | `Form(...)`으로 하나씩 받기 |
| 검증 | FastAPI가 자동, 실패 시 422 | `UserCreate(...)`를 **직접 생성**해서 `ValidationError`를 잡음 |
| 에러 응답 | `HTTPException` → `{"detail": ...}` 그대로 | 같은 화면을 에러 메시지와 함께 다시 보여줌 (입력값 유지) |
| 성공 응답 | JSON + 201/200 | `RedirectResponse(..., 303)` |

화면은 사람이 보는 것이라 JSON 에러 대신 **같은 페이지에 한글 메시지를 띄워야** 합니다. 그래서 `try/except`로 에러를 직접 잡습니다.

**PRG 패턴 (Post → Redirect → Get)**

```python
return RedirectResponse("/?msg=signup", status_code=303)
```

- POST 처리 후 바로 HTML을 주면, 사용자가 새로고침할 때 **POST가 다시 전송돼 중복 가입**될 수 있습니다.
- 303으로 GET 페이지로 보내면 새로고침해도 GET만 반복됩니다.
- 리다이렉트는 **새 요청이므로 새 conn**이 만들어집니다.

---

## 5. 요청이 처리되는 흐름

```mermaid
flowchart TD
    B["브라우저 (Form)"] --> PAGES["routers/pages.py"]
    P["Postman (JSON)"] --> API["routers/api_users.py"]

    PAGES --> SVC["services.py<br/>규칙 판단"]
    API --> SVC
    SVC --> SEC["security.py<br/>bcrypt"]
    SVC --> CRUD["crud.py<br/>SQL"]
    CRUD --> DB[("MySQL<br/>fastapi_db.user")]

    GETDB["database.get_db()<br/>요청마다 conn 1개"] -. Depends .-> PAGES
    GETDB -. Depends .-> API

    PAGES --> HTML["templates/*.html<br/>또는 303 Redirect"]
    API --> JSON["response_model<br/>JSON"]
```

**회원가입 API (`POST /api/users`) 한 번의 흐름**

1. JSON 바디를 `UserCreate`로 검증 (실패하면 422)
2. `get_db()`가 conn 1개를 만들어 주입
3. `api_signup` → `services.signup(conn, user)`
4. `hash_password()` → `crud.create_user` INSERT → `commit` → `lastrowid` (중복이면 rollback → 409)
5. `crud.get_user(conn, new_id)`로 **같은 conn**에서 다시 조회
6. `response_model=UserOut`이라 password가 빠진 JSON을 201로 응답
7. `get_db`의 `finally`에서 `conn.close()`

---

## 6. 정리 Q&A

**Q. `get_db`에서 왜 `return conn`이 아니라 `yield conn`인가?**
A. `return`하면 함수가 끝나서 연결을 닫을 시점이 없습니다. `yield`는 라우터 실행이 끝날 때까지 기다렸다가 `finally`에서 닫습니다.

**Q. 회원가입 후 왜 `crud.get_user()`로 다시 조회하나?**
A. INSERT는 새 id만 돌려줍니다. `created_at` 같은 DB가 채운 값까지 응답하려면 다시 조회해야 합니다. 이때 같은 conn을 쓰므로 연결이 늘지 않습니다.

**Q. API는 422인데 화면은 왜 400인가?**
A. API는 FastAPI의 자동 검증을 그대로 쓰고, 화면은 직접 검증해서 에러 페이지를 400으로 돌려주기 때문입니다.

**Q. 화면 비밀번호 변경에서 404는 왜 다시 `raise`하나?**
A. 회원이 없으면 상세 페이지를 다시 그릴 수가 없습니다. 그래서 401·400만 화면에 표시하고 404는 그대로 올려 보냅니다.

**Q. DB 비밀번호를 왜 `os.getenv()`로 읽나?**
A. 비밀번호가 코드에 있으면 GitHub에 올릴 때 같이 공개됩니다. 환경변수로 분리하면 코드는 공개해도 비밀번호는 내 컴퓨터에만 있습니다.

---

## 7. 회고

**어려웠던 점**
- 파일이 8개로 나뉘니까 처음에는 어떤 코드가 어디로 가야 하는지 헷갈렸다. `config → database → schemas → security → crud → services → routers → main` 순서대로 아래에서부터 쌓아 올리니 import 관계가 정리됐다.
- `yield`가 들어간 `get_db`가 언제 멈추고 언제 다시 실행되는지 이해하는 데 시간이 걸렸다. "요청이 오면 열고, 응답이 끝나면 닫는다"로 정리하고 나서야 감이 왔다.
- 같은 회원가입인데 API는 422, 화면은 400으로 응답하는 이유가 처음엔 이상했다. 자동 검증과 직접 검증의 차이라는 걸 알고 나니 `pages.py`의 `try/except` 구조가 이해됐다.

**새로 알게 된 점**
- 코드를 역할별로 나누면 API와 화면이 같은 `services` 함수를 공유할 수 있다. 규칙을 바꿀 때 한 곳만 고치면 된다.
- v1은 회원가입 1번에 DB 연결을 2번 열었는데, `Depends(get_db)`로 바꾸니 1번으로 줄었다. 구조만 바꿔도 성능이 달라질 수 있다는 걸 알았다.
- `response_model`이 응답에서 password를 걸러 준다. 보안을 코드 습관이 아니라 구조로 지킬 수 있다.
- 중복 확인을 SELECT로 미리 하지 않고 DB의 `UNIQUE` 제약과 `IntegrityError`에 맡기는 방법이 더 안전하다.
- DB 비밀번호를 `os.getenv()`로 빼 두는 이유를 GitHub에 올리면서 직접 체감했다.

**다음에 해 보고 싶은 것**
- PyMySQL 대신 SQLAlchemy ORM으로 `crud.py`를 바꿔 보기
- 로그인과 JWT 토큰을 붙여서 "내 정보만 수정·탈퇴" 가능하게 만들기
- pytest로 409 · 401 · 404 같은 에러 케이스 테스트 작성하기
- `.env` 파일과 Docker Compose로 MySQL까지 한 번에 실행하기