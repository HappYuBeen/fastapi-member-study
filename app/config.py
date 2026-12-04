# =====================================================================
#  ① config.py — DB 접속 정보
# =====================================================================
#  비밀번호 같은 설정값은 코드와 분리하는 것이 실무 원칙입니다.
#  os.getenv("이름", "기본값") → 환경변수가 있으면 그 값, 없으면 기본값
#    (PowerShell에서 환경변수 설정 예)  $env:DB_PASSWORD="mypassword"
# =====================================================================
import os

# TODO 1-1: 아래 5개 설정을 os.getenv로 작성하세요.
#   DB_HOST     기본값 "127.0.0.1"
#   DB_PORT     기본값 "3306"   ← 문자열로 들어오므로 int(...)로 감싸기
#   DB_USER     기본값 "root"
#   DB_PASSWORD 기본값 본인 MySQL 비밀번호
#   DB_NAME     기본값 "fastapi_db"
#
#   예) DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "fastapi_db")