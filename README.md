# 회원관리 v2 · 동작원리

FastAPI + PyMySQL로 만든 회원관리 서비스입니다. v1(`main.py` 한 파일)을 **역할별 파일 구조(MVC)** 로 나눈 버전입니다.

> **한 줄 요약**
> Controller(routers)가 요청을 받으면 Model(services·crud)이 규칙과 데이터를 처리하고, View(templates·JSON)가 응답 형태를 만듭니다.
> DB 연결은 `Depends(get_db)`를 통해 **요청마다 1개씩** 주입됩니다.

---

## 1. 폴더 구조

```
v2/
├── main.py                 # app = FastAPI(), lifespan → init_db(), include_router
├── app/
│   ├── __init__.py
│   ├── config.py           # ① DB 접속 정보 (os.getenv("DB_HOST", …))
│   ├── database.py         # ② 연결 관리, get_db, init_db
│   ├── schemas.py          # ③ Pydantic 모델 (입력 검증 · 응답 형식)
│   ├── security.py         # ④ bcrypt hash · verify
│   ├── crud.py             # ⑤ SQL만 담당 (conn을 매개변수로 받음)
│   ├── services.py         # ⑥ 업무 규칙 (409 · 404 · 401 · 400)
│   └── routers/
│       ├── __init__.py
│       ├── api_users.py    # ⑦ JSON API (Postman)
│       └── pages.py        # ⑧ HTML 화면 (브라우저)
└── templates/              # base · index · signup · detail (Jinja2)
```

실행 (v2 폴더에서):

```bash
uvicorn main:app --reload
```

---

## 2. 전체 구조

```mermaid
flowchart TD
    B["브라우저<br/>HTML form · GET/POST"] --> MAIN
    P["Postman<br/>JSON · GET/POST/PUT/DELETE"] --> MAIN
    MAIN["main.py<br/>app = FastAPI()<br/>lifespan → init_db()"]

    MAIN --> PAGES["Controller<br/>routers/pages.py"]
    MAIN --> API["Controller<br/>routers/api_users.py"]

    PAGES -- "services.xxx(conn, …)" --> SVC
    API -- "services.xxx(conn, …)" --> SVC

    subgraph MODEL["Model · app/"]
        SVC["services.py<br/>업무 규칙"] --> SEC["security.py<br/>bcrypt"]
        SVC --> CRUD["crud.py<br/>SQL"]
        CRUD --> DBPY["database.py<br/>get_db · init_db"]
    end

    DBPY -- PyMySQL --> MYSQL[("MySQL<br/>fastapi_db.user")]

    PAGES -- render --> TPL["View<br/>templates/*.html"]
    API -- return --> JSON["View<br/>response_model (JSON)"]
    TPL --> HTML["HTML 응답"]
    JSON --> JRES["JSON 응답"]
```

---

## 3. MVC 매핑

| 구분 | 파일 | 역할 |
|---|---|---|
| **C** Controller | `routers/pages.py`, `routers/api_users.py` | 요청을 받고 Model을 호출한 뒤 View를 고른다 |
| **M** Model | `services`, `crud`, `schemas`, `security`, `database`, `config` | 규칙 판단, 데이터 처리, DB 접근 |
| **V** View | `templates/*.html` (화면), `response_model` (JSON) | 응답을 어떤 모양으로 보여줄지 정한다 |

---

## 4. Controller — `app/routers/`

### pages.py · 화면용

- `APIRouter(include_in_schema=False)`: `/docs`에 표시하지 않음
- `GET /`, `/signup`, `/users/{id}`
- `POST /signup`, `…/password`, `…/delete`
- `Form(...)`으로 값을 받은 뒤 모델을 직접 생성해서 검증
- 성공하면 **303 Redirect (PRG 패턴)**
- 에러가 나면 같은 화면을 error 메시지와 함께 다시 보여줌

### api_users.py · JSON API

- `APIRouter(prefix="/api/users")`
- `POST ""`, `GET ""`, `GET /{id}`, `PUT /{id}/password`, `DELETE /{id}`
- JSON 바디를 자동 검증하고, 실패하면 **422**
- `summary`, `tags`로 `/docs`에 문서화
- 에러는 `HTTPException` 그대로 응답

---

## 5. Model — `app/`

| 파일 | 내용 |
|---|---|
| `services.py` | 업무 규칙: **409** 중복, **404** 없음, **401** 비밀번호 틀림, **400** 같은 비밀번호. `IntegrityError`가 나면 `conn.rollback()` 후 409 |
| `security.py` | bcrypt `hash_password` / `verify_password` |
| `crud.py` | SQL만 담당 (INSERT · SELECT · UPDATE · DELETE, 값은 `%s`). 예: `def get_user(conn, user_id)`. 변경 후 `commit()` |
| `schemas.py` | Pydantic: 입력 검증과 응답 형식 |
| `config.py` | `os.getenv("DB_HOST", …)`로 접속 정보 읽기 |
| `database.py` | `get_connection(with_db=True/False)`, `get_db()`(yield conn 후 finally close), `init_db()`(서버 시작 시 DB·테이블 생성) |

**DB 테이블** `fastapi_db.user`

| 컬럼 | 비고 |
|---|---|
| id | PK |
| name | |
| phone | UNIQUE |
| password | bcrypt 해시 |
| created_at / updated_at | |

---

## 6. View

### templates/ (Jinja2)

| 파일 | 전달 값 |
|---|---|
| `base.html` | 레이아웃, msg/error 표시 |
| `index.html` | users, msg |
| `signup.html` | error, form |
| `detail.html` | user, msg, error |

모든 페이지는 `{% extends "base.html" %}`로 시작합니다.

### JSON (response_model)

| 모델 | 설명 |
|---|---|
| `UserOut` | password 자동 제거 |
| `List[UserOut]` | 목록 |
| `MessageOut` | `{"message": …}` |
| `HTTPException` | `{"detail": …}` |

201, 200, 4xx 같은 상태 코드와 함께 응답합니다.

---

## 7. get_db 생명주기 — 요청 1번에 연결 1개

```python
def get_db():
    conn = get_connection()
    try:
        yield conn
    finally:
        conn.close()
```

| 단계 | 일어나는 일 |
|---|---|
| 1 | 요청이 도착하면 FastAPI가 `get_db()`를 실행 |
| 2 | `conn = get_connection()`으로 DB 연결 1개 생성 |
| 3 | `yield conn`에서 멈추고 라우터 실행. router, services, crud가 **모두 같은 conn**을 사용 |
| 4 | 응답 완료 (성공, 404, 409, 401 등) |
| 5 | `finally: conn.close()`. **에러가 나도 반드시 닫힘** |

**v1과 비교**

- v1: 함수마다 `with get_connection()`을 열어서 가입 API 1번에 연결이 **2번** 생김
- v2: `Depends(get_db)`를 쓰므로 연결이 **1번**만 생김

---

## 8. 회원가입 요청 흐름 — API vs 화면

### POST /api/users (Postman, JSON)

| 단계 | 구분 | 동작 |
|---|---|---|
| 1 | M | JSON 바디를 `UserCreate`로 자동 검증. 실패하면 **422** |
| 2 | M | `get_db()`가 conn 1개를 만들어 주입 |
| 3 | C | `api_signup(user, conn)`에서 `services.signup(conn, user)` 호출 |
| 4 | M | `hash_password()` → `crud.create_user` INSERT → commit → `lastrowid`. 중복이면 `IntegrityError` → rollback → **409** |
| 5 | M | `crud.get_user(conn, new_id)`로 **같은 conn**에서 조회 |
| 6 | V | `response_model=UserOut`이라 password가 빠진 JSON을 **201**로 응답 |
| 7 | DB | `get_db`의 finally에서 `conn.close()` |

### POST /signup (브라우저, Form)

| 단계 | 구분 | 동작 |
|---|---|---|
| 1 | C | `page_signup`이 `Form(...)`으로 name, phone, password를 받고 conn을 주입받음 |
| 2 | M | `UserCreate(...)`를 직접 생성. `ValidationError`가 나면 signup.html을 **400**으로 응답 |
| 3 | M | `services.signup(conn, …)` → crud INSERT. 409면 signup.html에 에러를 띄우고 **입력값은 유지** |
| 4 | C | `RedirectResponse("/?msg=signup", 303)` (PRG) |
| 5 | → | 브라우저가 `GET /?msg=signup`을 다시 요청 (**새 요청이므로 새 conn**) |
| 6 | C | `page_index`에서 `crud.get_users(conn)` 호출 |
| 7 | V | index.html 렌더링: "회원가입이 완료되었습니다." |

---

## 9. 배운 점 정리

- **파일 분리**: 다른 파일의 함수는 import해서 쓴다 (예: `from app.security import hash_password`)
- **의존성 주입**: DB 연결을 함수 안에서 만들지 않고 FastAPI가 요청마다 넣어 준다 (`conn=Depends(get_db)`)
- **APIRouter**: `@app.get` 대신 `@router.get`을 쓰고 `main.py`에서 `app.include_router()`로 합친다
- **API와 화면의 차이**: API는 자동 검증(422)과 HTTPException을 쓰고, 화면은 직접 검증한 뒤 같은 페이지에 에러를 보여주거나 PRG로 리다이렉트한다
