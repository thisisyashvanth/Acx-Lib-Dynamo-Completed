from fastapi import APIRouter
from schemas.auth_schema import UserSignupResp, UserSignupReq, UserLoginResp, UserLoginReq, ForgotPasswordReq, ResetPasswordReq, MessageResp
from services import auth_service


router = APIRouter(prefix="/auth", tags=["Auth Routes"])


@router.post("/signup", response_model=UserSignupResp)
def employee_signup(employee: UserSignupReq):
    return auth_service.employee_signup(employee)


@router.post("/hr-signup", response_model=UserSignupResp)
def hr_signup(hr: UserSignupReq):
    return auth_service.hr_signup(hr)


@router.post("/login", response_model=UserLoginResp)
def login(user: UserLoginReq):
    return auth_service.login(user)


@router.post("/forgot-password", response_model=MessageResp)
def forgot_password(req: ForgotPasswordReq):
    return auth_service.forgot_password(req)


@router.post("/reset-password", response_model=MessageResp)
def reset_password(req: ResetPasswordReq):
    return auth_service.reset_password(req)