from fastapi import Header, HTTPException
from enums import Role


def get_current_user(x_user_role: str = Header(...), x_user_id: int = Header(...)):
    try:
        role = Role(x_user_role)
    except Exception:
        raise HTTPException(status_code=403, detail="Invalid role")

    return {"id": x_user_id, "role": role}