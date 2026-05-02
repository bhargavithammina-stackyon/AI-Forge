"""Authentication service for signup and login."""

import bcrypt
import re
from app.db.auth_repository import create_user, get_user_by_email, get_password_hash
from app.core.config import settings
from app.core.jwt import create_access_token
from app.schemas.auth_new import UserResponse


def hash_password(password: str) -> str:
    """Hash password using bcrypt."""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode(), salt).decode()


def verify_password(password: str, password_hash: str) -> bool:
    """Verify password against hash."""
    return bcrypt.checkpw(password.encode(), password_hash.encode())


def validate_email(email: str) -> bool:
    """Validate standard email format."""
    email_pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    return re.match(email_pattern, email.lower()) is not None


def validate_allowed_email_domain(email: str) -> bool:
    """Validate that email belongs to allowed organization domains."""
    try:
        domain = email.lower().split("@", 1)[1]
    except IndexError:
        return False
    return domain in settings.allowed_email_domains_list


def validate_password_strength(password: str) -> tuple[bool, str]:
    """
    Validate password strength.
    
    Requirements:
    - Minimum 8 characters
    - At least one uppercase letter
    - At least one lowercase letter
    - At least one digit
    - At least one special character
    """
    if len(password) < 8:
        return False, "Password must be at least 8 characters long"
    
    if not re.search(r"[A-Z]", password):
        return False, "Password must contain at least one uppercase letter"
    
    if not re.search(r"[a-z]", password):
        return False, "Password must contain at least one lowercase letter"
    
    if not re.search(r"[0-9]", password):
        return False, "Password must contain at least one digit"
    
    if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
        return False, "Password must contain at least one special character"
    
    return True, "Password is strong"


async def signup_user(full_name: str, email: str, password: str, confirm_password: str) -> tuple[UserResponse, str]:
    """
    Sign up a new user.
    
    Returns:
        Tuple of (UserResponse, access_token)
    """
    # Validate email format
    if not validate_email(email):
        raise ValueError("Please enter a valid email address")
    if not validate_allowed_email_domain(email):
        allowed = ", ".join(settings.allowed_email_domains_list)
        raise ValueError(f"Use your organization email ({allowed})")
    
    # Check if user already exists
    existing_user = await get_user_by_email(email)
    if existing_user:
        raise ValueError("Email already registered")
    
    # Validate passwords match
    if password != confirm_password:
        raise ValueError("Passwords do not match")
    
    # Validate password strength
    is_strong, message = validate_password_strength(password)
    if not is_strong:
        raise ValueError(message)
    
    # Hash password
    password_hash = hash_password(password)
    
    # Create user
    user_dict = await create_user(full_name, email, password_hash)
    
    # Generate token
    access_token = create_access_token(user_dict["id"], user_dict["email"])
    
    user_response = UserResponse(id=user_dict["id"], full_name=user_dict["full_name"], email=user_dict["email"])
    
    return user_response, access_token


async def login_user(email: str, password: str) -> tuple[UserResponse, str]:
    """
    Log in a user.
    
    Returns:
        Tuple of (UserResponse, access_token)
    """
    # Validate email format
    if not validate_email(email):
        raise ValueError("Please enter a valid email address")
    if not validate_allowed_email_domain(email):
        allowed = ", ".join(settings.allowed_email_domains_list)
        raise ValueError(f"Use your organization email ({allowed})")
    
    # Find user
    user_dict = await get_user_by_email(email)
    if not user_dict:
        raise ValueError("Invalid email or password")
    
    # Verify password
    password_hash = user_dict.get("password_hash")
    if not password_hash or not verify_password(password, password_hash):
        raise ValueError("Invalid email or password")
    
    # Generate token
    access_token = create_access_token(user_dict["id"], user_dict["email"])
    
    user_response = UserResponse(id=user_dict["id"], full_name=user_dict["full_name"], email=user_dict["email"])
    
    return user_response, access_token
