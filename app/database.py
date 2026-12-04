# =====================================================================
#  ② database.py — DB 연결 / get_db 의존성 / 테이블 생성
# =====================================================================
import pymysql

from app import config


def get_connection(with_db: bool = True):
    # TODO 2-1: pymysql.connect(...)를 반환하세요.
    #   host=config.DB_HOST, port=config.DB_PORT, user=config.DB_USER,
    #   password=config.DB_PASSWORD,
    #   database=config.DB_NAME if with_db else None,   ← DB 생성 전에는 None으로 접속
    #   charset="utf8mb4", cursorclass=pymysql.cursors.DictCursor
    return pymysql.connect(
        host=config.DB_HOST,
        port=config.DB_PORT,
        user=config.DB_USER,
        password=config.DB_PASSWORD,
        database=config.DB_NAME if with_db else None,
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
    )


def get_db():
    # TODO 2-2: FastAPI 의존성 함수 (Depends(get_db)로 사용)
    #   ① conn = get_connection()
    #   ② try:     yield conn        ← 라우터 함수에 연결을 넘겨줌 (return 아님!)
    #   ③ finally: conn.close()      ← 응답이 끝나면 반드시 연결 닫기
    conn = get_connection()
    try:
        yield conn
    finally:
        conn.close()


# TODO 2-3: v1의 CREATE_USER_TABLE SQL을 그대로 옮기세요.
CREATE_USER_TABLE = """
CREATE TABLE IF NOT EXISTS user (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    name       VARCHAR(50)  NOT NULL,
    phone      VARCHAR(13)  NOT NULL UNIQUE,
    password   VARCHAR(255) NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
)
"""


def init_db():
    # TODO 2-4: v1의 init_db()를 옮기고 아래처럼 고치세요.
    #   - DB 생성 시   : with get_connection(with_db=False) as conn:
    #   - DB 이름      : config.DB_NAME
    #   - 테이블 생성 시: with get_connection() as conn:
    with get_connection(with_db=False) as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"CREATE DATABASE IF NOT EXISTS {config.DB_NAME} "
                "DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
        conn.commit()

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(CREATE_USER_TABLE)
        conn.commit()