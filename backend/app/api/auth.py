"""Authentication API endpoints."""

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from app.schemas.auth_new import SignupRequest, LoginRequest, SignupResponse, LoginResponse
from app.services.new_auth_service import signup_user, login_user
from app.services.google_oauth_service import handle_google_oauth

router = APIRouter(prefix="/api/auth", tags=["auth"])


class GoogleOAuthRequest(BaseModel):
    id_token: str


@router.post("/signup", response_model=SignupResponse)
async def signup(request: SignupRequest):
    """Sign up a new user."""
    try:
        user, access_token = await signup_user(
            request.full_name,
            request.email,
            request.password,
            request.confirm_password,
        )
        return SignupResponse(
            access_token=access_token,
            token_type="bearer",
            user=user,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Signup failed",
        )


@router.post("/login", response_model=LoginResponse)
async def login(request: LoginRequest):
    """Log in a user."""
    try:
        user, access_token = await login_user(request.email, request.password)
        return LoginResponse(
            access_token=access_token,
            token_type="bearer",
            user=user,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Login failed",
        )


@router.post("/google", response_model=LoginResponse)
async def google_oauth(request: GoogleOAuthRequest):
    """Google OAuth login/signup endpoint."""
    try:
        user, access_token = await handle_google_oauth(request.id_token)
        return LoginResponse(
            access_token=access_token,
            token_type="bearer",
            user=user,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Google OAuth failed",
        )
