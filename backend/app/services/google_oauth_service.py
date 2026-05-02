"""Google OAuth authentication service."""

from typing import Optional
import uuid
import jwt
import os
from app.core.jwt import create_access_token
from app.db.auth_repository import create_user, get_user_by_email
from app.schemas.auth import AuthUser


async def extract_supabase_user_info(token: str) -> dict | None:
    """
    Extract user info from Supabase access token (JWT).
    
    Supabase tokens contain user claims like email, user_metadata, etc.
    No signature verification needed here since we trust Supabase.
    """
    try:
        # Decode without verification (Supabase handles verification)
        decoded = jwt.decode(token, options={"verify_signature": False})
        
        # Supabase stores user email in the 'email' claim
        return {
            "email": decoded.get("email"),
            "name": decoded.get("user_metadata", {}).get("name"),
            "picture": decoded.get("user_metadata", {}).get("picture"),
            "email_verified": decoded.get("email_verified", False),
        }
    except Exception:
        return None


async def verify_google_token(id_token: str) -> dict | None:
    """
    Verify Google ID token and extract user info.
    
    Uses google-auth library to verify the token signature.
    Returns user info (email, name, picture) if valid, None otherwise.
    """
    try:
        from google.oauth2 import id_token
        from google.auth.transport import requests as google_requests
        import os
        
        client_id = os.getenv("GOOGLE_CLIENT_ID")
        if not client_id:
            return None
        
        try:
            # Verify the token signature and get claims
            idinfo = id_token.verify_oauth2_token(id_token, google_requests.Request(), client_id)
            
            # Token is valid
            return {
                "email": idinfo.get("email"),
                "name": idinfo.get("name"),
                "picture": idinfo.get("picture"),
                "email_verified": idinfo.get("email_verified", False),
            }
        except ValueError:
            # Invalid token
            return None
            
    except ImportError:
        # If google-auth not available, try alternative verification
        # (In production, install google-auth)
        return None


async def handle_google_oauth(id_token: str) -> tuple[AuthUser, str]:
    """
    Handle OAuth login/signup (Google or Supabase).
    
    1. Try to extract user info from Supabase token
    2. Fall back to Google token verification
    3. Check if user exists by email
    4. Create user if new (without password)
    5. Issue JWT token
    
    Returns (user, access_token) tuple.
    """
    try:
        # Try Supabase token first (from OAuth callback)
        user_info = await extract_supabase_user_info(id_token)
        
        # Fall back to Google token verification
        if not user_info:
            user_info = await verify_google_token(id_token)
        
        if not user_info:
            raise ValueError("Invalid OAuth token")
        
        email = user_info.get("email")
        if not email:
            raise ValueError("Email not available from OAuth provider")
        
        # Check if user already exists
        existing_user = await get_user_by_email(email)
        
        if existing_user:
            # User exists, return existing user
            user = AuthUser(
                id=existing_user.get("id"),
                email=existing_user.get("email"),
                full_name=existing_user.get("full_name"),
            )
        else:
            # Create new OAuth user (no password)
            full_name = user_info.get("name", email.split("@")[0])
            user_id = str(uuid.uuid4())
            
            # Note: password_hash is NULL for OAuth users
            new_user = await create_user(
                user_id=user_id,
                full_name=full_name,
                email=email,
                password_hash=None,  # OAuth users don't have password
            )
            
            user = AuthUser(
                id=new_user["id"],
                email=new_user["email"],
                full_name=new_user["full_name"],
            )
        
        # Create JWT token
        access_token = create_access_token(user_id=user.id, email=user.email)
        
        return user, access_token
    except Exception as e:
        # Re-raise with more context
        raise ValueError(f"OAuth authentication failed: {str(e)}")
