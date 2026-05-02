from app.core.config import settings
from app.core.jwt import verify_token
from app.db.auth_repository import get_user_by_id
from app.schemas.auth import AuthUser


class AuthService:
    async def get_user_from_token(self, access_token: str) -> AuthUser:
        payload = verify_token(access_token)
        if not payload:
            raise ValueError("Invalid or expired token")

        user_id = payload.get("sub")
        if not user_id:
            raise ValueError("Invalid token payload")

        user = await get_user_by_id(str(user_id))
        if not user:
            raise ValueError("User not found")

        email = user["email"].lower()
        email_domain = email.split("@")[-1]
        if email_domain not in settings.allowed_email_domains_list:
            raise ValueError("Invalid credentials")

        return AuthUser(id=user["id"], email=user["email"], full_name=user.get("full_name"))


auth_service = AuthService()
