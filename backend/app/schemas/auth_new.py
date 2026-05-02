"""Authentication request and response schemas."""

from pydantic import BaseModel, EmailStr


class SignupRequest(BaseModel):
    """User signup request."""

    full_name: str
    email: EmailStr
    password: str
    confirm_password: str


class LoginRequest(BaseModel):
    """User login request."""

    email: EmailStr
    password: str


class UserResponse(BaseModel):
    """User response model."""

    id: str
    full_name: str
    email: str

    class Config:
        from_attributes = True


class LoginResponse(BaseModel):
    """Login response with token."""

    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class SignupResponse(BaseModel):
    """Signup response with token."""

    access_token: str
    token_type: str = "bearer"
    user: UserResponse
