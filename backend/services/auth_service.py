from schemas.auth_schema import UserSignupReq, UserLoginReq 
from models.user_model import get_user_by_email, RoleEnum, create_user, get_user_by_employee_id, get_user_by_reset_token, update_user
from fastapi import HTTPException
from security.security import hash_password, verify_password, create_token, generate_reset_token
from schemas.user_schema import GetUserResp
from datetime import datetime, timezone, timedelta
from utils.sns_utility import publish_reset_email


def employee_signup(employee: UserSignupReq):
    if get_user_by_email(employee.email):
        raise HTTPException(status_code=400, detail="User Already Exists.")
    if get_user_by_employee_id(employee.employee_id):
        raise HTTPException(status_code=400, detail="User Already Exists.")

    user = create_user(
        employee_id=employee.employee_id,
        name=employee.name,
        email=employee.email,
        hashed_password=hash_password(employee.password),
        role=RoleEnum.EMPLOYEE,
    )
    return user


def hr_signup(hr: UserSignupReq):
    if get_user_by_email(hr.email):
        raise HTTPException(status_code=400, detail="HR Already Exists.")

    user = create_user(
        employee_id=hr.employee_id,
        name=hr.name,
        email=hr.email,
        hashed_password=hash_password(hr.password),
        role=RoleEnum.HR,
    )
    return user


def login(user: UserLoginReq):
    db_user = get_user_by_email(user.email)

    if not db_user:
        raise HTTPException(status_code=401, detail="User Doesn't Exist. Create an Account First.")

    if not verify_password(user.password, db_user["hashed_password"]):
        raise HTTPException(status_code=401, detail="Invalid Credentials.")

    payload = {
        "sub": db_user["id"],
        "role": db_user["role"],
    }

    token = create_token(payload)

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": GetUserResp.model_validate(db_user),
    }


RESET_TOKEN_EXPIRY_MINUTES = 15


def forgot_password(req):
    user = get_user_by_email(req.email)
    if not user:
        # Don't reveal whether email exists
        return {"message": "If that email exists, a reset link has been sent."}

    token = generate_reset_token()
    expires = (datetime.now(timezone.utc) + timedelta(minutes=RESET_TOKEN_EXPIRY_MINUTES)).isoformat()

    update_user(user["id"], {"reset_token": token, "reset_token_expires": expires})
    publish_reset_email(user["email"], token)

    return {"message": "If that email exists, a reset link has been sent."}


def reset_password(req):
    user = get_user_by_reset_token(req.token)
    if not user:
        raise HTTPException(status_code=400, detail="Invalid or expired reset token.")

    expires = datetime.fromisoformat(user["reset_token_expires"])
    if datetime.now(timezone.utc) > expires:
        raise HTTPException(status_code=400, detail="Reset token has expired.")

    update_user(user["id"], {
        "hashed_password": hash_password(req.new_password),
        "reset_token": None,
        "reset_token_expires": None,
    })

    return {"message": "Password reset successful."}