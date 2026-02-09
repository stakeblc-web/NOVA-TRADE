from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from motor.motor_asyncio import AsyncIOMotorDatabase
import os
from models.user import User, UserCreate, UserRole, SubscriptionTierEnum
import logging

logger = logging.getLogger(__name__)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class AuthService:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.secret_key = os.environ.get("JWT_SECRET", "xau_bot_secret")
        self.algorithm = os.environ.get("JWT_ALGORITHM", "HS256")
        self.access_token_expire = int(os.environ.get("ACCESS_TOKEN_EXPIRE_MINUTES", 1440))

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        return pwd_context.verify(plain_password, hashed_password)

    def get_password_hash(self, password: str) -> str:
        return pwd_context.hash(password)

    def create_access_token(self, data: dict, expires_delta: Optional[timedelta] = None) -> str:
        to_encode = data.copy()
        expire = datetime.utcnow() + (expires_delta or timedelta(minutes=self.access_token_expire))
        to_encode.update({"exp": expire})
        return jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)

    def decode_token(self, token: str) -> Optional[dict]:
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            return payload
        except JWTError as e:
            logger.error(f"JWT decode error: {e}")
            return None

    async def create_user(self, user_data: UserCreate) -> Optional[User]:
        # Check if user exists
        existing = await self.db.users.find_one({"email": user_data.email})
        if existing:
            return None
        
        # Create user with 2-day free trial
        now = datetime.utcnow()
        user = User(
            email=user_data.email,
            name=user_data.name,
            password_hash=self.get_password_hash(user_data.password),
            subscription_tier=SubscriptionTierEnum.FREE,
            trial_started_at=now,
            trial_ends_at=now + timedelta(days=2),
            created_at=now,
            updated_at=now
        )
        
        await self.db.users.insert_one(user.dict())
        logger.info(f"Created new user: {user.email}")
        return user

    async def authenticate_user(self, email: str, password: str) -> Optional[User]:
        user_dict = await self.db.users.find_one({"email": email})
        if not user_dict:
            return None
        
        user = User(**user_dict)
        if not self.verify_password(password, user.password_hash):
            return None
        
        # Update last login
        await self.db.users.update_one(
            {"id": user.id},
            {"$set": {"last_login": datetime.utcnow()}}
        )
        
        return user

    async def get_user_by_id(self, user_id: str) -> Optional[User]:
        user_dict = await self.db.users.find_one({"id": user_id})
        if user_dict:
            return User(**user_dict)
        return None

    async def get_user_by_email(self, email: str) -> Optional[User]:
        user_dict = await self.db.users.find_one({"email": email})
        if user_dict:
            return User(**user_dict)
        return None

    async def update_user(self, user_id: str, updates: dict) -> Optional[User]:
        updates["updated_at"] = datetime.utcnow()
        await self.db.users.update_one({"id": user_id}, {"$set": updates})
        return await self.get_user_by_id(user_id)

    async def get_all_users(self, skip: int = 0, limit: int = 100) -> list:
        cursor = self.db.users.find().skip(skip).limit(limit)
        users = await cursor.to_list(length=limit)
        return [User(**u) for u in users]

    async def create_admin_if_not_exists(self):
        """Create default admin account"""
        admin = await self.db.users.find_one({"email": "admin@xaubot.com"})
        if not admin:
            admin_user = User(
                email="admin@xaubot.com",
                name="Admin",
                password_hash=self.get_password_hash("admin123"),
                role=UserRole.ADMIN,
                subscription_tier=SubscriptionTierEnum.PROFESSIONAL,
                is_active=True,
                is_verified=True
            )
            await self.db.users.insert_one(admin_user.dict())
            logger.info("Created default admin account")
