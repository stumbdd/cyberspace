from pwdlib import PasswordHash
from hashlib import sha256

pwd = PasswordHash.recommended()

def hash_password(password: str):
    return pwd.hash(password)

def check_password(password: str, saved_hash: str) -> bool:
    return pwd.verify(password, saved_hash)

def hash_token(token: str) -> str:
    return sha256(token.encode()).hexdigest()