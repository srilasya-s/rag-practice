from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, status

from app.config import settings
from app.core.security import authenticate_user, create_access_token
from app.dependencies import get_current_user_email
from app.models.schemas import TokenRequest, TokenResponse, UserResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/token", response_model=TokenResponse)
async def login(payload: TokenRequest) -> TokenResponse:
    user = authenticate_user(payload.email, payload.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )
    token = create_access_token(
        subject=user["email"],
        expires_delta=timedelta(minutes=settings.access_token_expire_minutes),
    )
    return TokenResponse(
        access_token=token,
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.get("/me", response_model=UserResponse)
async def me(email: str = Depends(get_current_user_email)) -> UserResponse:
    from app.core.security import DEMO_USERS

    user = DEMO_USERS[email]
    return UserResponse(email=user["email"], full_name=user["full_name"])
