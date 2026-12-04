# =====================================================================
#  ④ security.py — bcrypt 비밀번호 해시
# =====================================================================
import bcrypt


def hash_password(plain: str) -> str:
    # TODO 4-1: v1 STEP 3의 hash_password를 그대로 옮기세요.
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    # TODO 4-2: v1 STEP 3의 verify_password를 그대로 옮기세요.
    return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))