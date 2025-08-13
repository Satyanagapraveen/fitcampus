from fastapi import FastAPI, HTTPException, Depends, status, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr, Field
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
import os
import jwt
import bcrypt
import uuid
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
import asyncio
from contextlib import asynccontextmanager

load_dotenv()

# Database connection
MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27017")
DB_NAME = os.getenv("DB_NAME", "fitcampus_db")

# JWT Configuration
JWT_SECRET = "your-secret-key-change-in-production"
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS = 24

# Global database client
db_client = None
db = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    global db_client, db
    db_client = AsyncIOMotorClient(MONGO_URL)
    db = db_client[DB_NAME]
    
    # Create indexes
    await db.users.create_index("email", unique=True)
    await db.challenges.create_index("challenge_id", unique=True)
    await db.progress.create_index([("user_id", 1), ("challenge_id", 1), ("date", 1)], unique=True)
    
    print(f"Connected to MongoDB: {MONGO_URL}")
    yield
    
    # Shutdown
    if db_client:
        db_client.close()

app = FastAPI(title="FitCampus API", lifespan=lifespan)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

security = HTTPBearer()

# Models
class UserCreate(BaseModel):
    email: EmailStr
    password: str
    name: str
    role: str = Field(default="student", pattern="^(student|trainer)$")

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    user_id: str
    email: str
    name: str
    role: str
    created_at: datetime

class ChallengeCreate(BaseModel):
    name: str
    description: str
    challenge_type: str = Field(pattern="^(steps|yoga|workout)$")
    goal_value: int
    goal_unit: str
    start_date: datetime
    end_date: datetime

class ChallengeResponse(BaseModel):
    challenge_id: str
    name: str
    description: str
    challenge_type: str
    goal_value: int
    goal_unit: str
    start_date: datetime
    end_date: datetime
    created_by: str
    created_at: datetime
    participants_count: int = 0

class ProgressCreate(BaseModel):
    challenge_id: str
    value: float
    date: datetime
    notes: Optional[str] = None

class ProgressResponse(BaseModel):
    progress_id: str
    user_id: str
    challenge_id: str
    value: float
    date: datetime
    notes: Optional[str] = None
    created_at: datetime

class LeaderboardEntry(BaseModel):
    user_id: str
    name: str
    total_progress: float
    completion_percentage: float
    rank: int
    badges: List[str] = []

# Utility Functions
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def create_jwt_token(user_id: str, email: str, role: str) -> str:
    payload = {
        "user_id": user_id,
        "email": email,
        "role": role,
        "exp": datetime.utcnow() + timedelta(hours=JWT_EXPIRATION_HOURS)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

def verify_jwt_token(token: str) -> Dict[str, Any]:
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    payload = verify_jwt_token(token)
    user = await db.users.find_one({"user_id": payload["user_id"]})
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user

def calculate_badges(progress_data: List[Dict], challenge: Dict) -> List[str]:
    badges = []
    
    if not progress_data:
        return badges
    
    total_progress = sum(p["value"] for p in progress_data)
    completion_percentage = (total_progress / challenge["goal_value"]) * 100
    
    # Achievement badges
    if completion_percentage >= 100:
        badges.append("Champion")
    elif completion_percentage >= 75:
        badges.append("Almost There")
    elif completion_percentage >= 50:
        badges.append("Halfway Hero")
    elif completion_percentage >= 25:
        badges.append("Getting Started")
    
    # Consistency badges
    if len(progress_data) >= 7:
        badges.append("Week Warrior")
    if len(progress_data) >= 30:
        badges.append("Month Master")
    
    return badges

# API Endpoints

@app.get("/api/health")
async def health_check():
    return {"status": "healthy", "service": "fitcampus-api"}

# Authentication Endpoints
@app.post("/api/auth/register", response_model=UserResponse)
async def register_user(user_data: UserCreate):
    # Check if user exists
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create user
    user_id = str(uuid.uuid4())
    hashed_password = hash_password(user_data.password)
    
    user_doc = {
        "user_id": user_id,
        "email": user_data.email,
        "password": hashed_password,
        "name": user_data.name,
        "role": user_data.role,
        "created_at": datetime.utcnow()
    }
    
    await db.users.insert_one(user_doc)
    
    return UserResponse(
        user_id=user_id,
        email=user_data.email,
        name=user_data.name,
        role=user_data.role,
        created_at=user_doc["created_at"]
    )

@app.post("/api/auth/login")
async def login_user(login_data: UserLogin):
    user = await db.users.find_one({"email": login_data.email})
    if not user or not verify_password(login_data.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    token = create_jwt_token(user["user_id"], user["email"], user["role"])
    
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": UserResponse(
            user_id=user["user_id"],
            email=user["email"],
            name=user["name"],
            role=user["role"],
            created_at=user["created_at"]
        )
    }

@app.get("/api/auth/me", response_model=UserResponse)
async def get_current_user_info(current_user: dict = Depends(get_current_user)):
    return UserResponse(
        user_id=current_user["user_id"],
        email=current_user["email"],
        name=current_user["name"],
        role=current_user["role"],
        created_at=current_user["created_at"]
    )

# Challenge Endpoints
@app.post("/api/challenges", response_model=ChallengeResponse)
async def create_challenge(challenge_data: ChallengeCreate, current_user: dict = Depends(get_current_user)):
    challenge_id = str(uuid.uuid4())
    
    challenge_doc = {
        "challenge_id": challenge_id,
        "name": challenge_data.name,
        "description": challenge_data.description,
        "challenge_type": challenge_data.challenge_type,
        "goal_value": challenge_data.goal_value,
        "goal_unit": challenge_data.goal_unit,
        "start_date": challenge_data.start_date,
        "end_date": challenge_data.end_date,
        "created_by": current_user["user_id"],
        "created_at": datetime.utcnow()
    }
    
    await db.challenges.insert_one(challenge_doc)
    
    return ChallengeResponse(**challenge_doc, participants_count=0)

@app.get("/api/challenges", response_model=List[ChallengeResponse])
async def get_challenges(current_user: dict = Depends(get_current_user)):
    challenges = []
    
    async for challenge in db.challenges.find():
        # Count participants
        participants_count = await db.progress.count_documents({"challenge_id": challenge["challenge_id"]})
        
        challenges.append(ChallengeResponse(
            **challenge,
            participants_count=participants_count
        ))
    
    return challenges

@app.get("/api/challenges/{challenge_id}", response_model=ChallengeResponse)
async def get_challenge(challenge_id: str, current_user: dict = Depends(get_current_user)):
    challenge = await db.challenges.find_one({"challenge_id": challenge_id})
    if not challenge:
        raise HTTPException(status_code=404, detail="Challenge not found")
    
    participants_count = await db.progress.count_documents({"challenge_id": challenge_id})
    
    return ChallengeResponse(**challenge, participants_count=participants_count)

# Progress Endpoints
@app.post("/api/progress", response_model=ProgressResponse)
async def log_progress(progress_data: ProgressCreate, current_user: dict = Depends(get_current_user)):
    # Check if challenge exists
    challenge = await db.challenges.find_one({"challenge_id": progress_data.challenge_id})
    if not challenge:
        raise HTTPException(status_code=404, detail="Challenge not found")
    
    progress_id = str(uuid.uuid4())
    
    # Use upsert to handle duplicate entries for same day
    progress_doc = {
        "progress_id": progress_id,
        "user_id": current_user["user_id"],
        "challenge_id": progress_data.challenge_id,
        "value": progress_data.value,
        "date": progress_data.date.replace(hour=0, minute=0, second=0, microsecond=0),
        "notes": progress_data.notes,
        "created_at": datetime.utcnow()
    }
    
    await db.progress.replace_one(
        {
            "user_id": current_user["user_id"],
            "challenge_id": progress_data.challenge_id,
            "date": progress_data.date.replace(hour=0, minute=0, second=0, microsecond=0)
        },
        progress_doc,
        upsert=True
    )
    
    return ProgressResponse(**progress_doc)

@app.get("/api/progress/{challenge_id}", response_model=List[ProgressResponse])
async def get_user_progress(challenge_id: str, current_user: dict = Depends(get_current_user)):
    progress_list = []
    
    async for progress in db.progress.find({
        "user_id": current_user["user_id"],
        "challenge_id": challenge_id
    }).sort("date", 1):
        progress_list.append(ProgressResponse(**progress))
    
    return progress_list

# Leaderboard Endpoints
@app.get("/api/leaderboard/{challenge_id}", response_model=List[LeaderboardEntry])
async def get_leaderboard(challenge_id: str, current_user: dict = Depends(get_current_user)):
    # Check if challenge exists
    challenge = await db.challenges.find_one({"challenge_id": challenge_id})
    if not challenge:
        raise HTTPException(status_code=404, detail="Challenge not found")
    
    # Aggregate progress by user
    pipeline = [
        {"$match": {"challenge_id": challenge_id}},
        {"$group": {
            "_id": "$user_id",
            "total_progress": {"$sum": "$value"}
        }},
        {"$sort": {"total_progress": -1}}
    ]
    
    leaderboard = []
    rank = 1
    
    async for entry in db.progress.aggregate(pipeline):
        user = await db.users.find_one({"user_id": entry["_id"]})
        if user:
            # Get user's progress data for badge calculation
            user_progress = []
            async for progress in db.progress.find({
                "user_id": entry["_id"],
                "challenge_id": challenge_id
            }):
                user_progress.append(progress)
            
            completion_percentage = (entry["total_progress"] / challenge["goal_value"]) * 100
            badges = calculate_badges(user_progress, challenge)
            
            leaderboard.append(LeaderboardEntry(
                user_id=entry["_id"],
                name=user["name"],
                total_progress=entry["total_progress"],
                completion_percentage=min(completion_percentage, 100),
                rank=rank,
                badges=badges
            ))
            rank += 1
    
    return leaderboard

# Dashboard Endpoints
@app.get("/api/dashboard/stats")
async def get_dashboard_stats(current_user: dict = Depends(get_current_user)):
    # User's active challenges
    user_challenges = []
    now = datetime.utcnow()
    
    async for challenge in db.challenges.find({
        "start_date": {"$lte": now},
        "end_date": {"$gte": now}
    }):
        # Check if user has progress in this challenge
        user_progress = await db.progress.find_one({
            "user_id": current_user["user_id"],
            "challenge_id": challenge["challenge_id"]
        })
        
        if user_progress:
            # Calculate total progress
            total_progress = 0
            async for progress in db.progress.find({
                "user_id": current_user["user_id"],
                "challenge_id": challenge["challenge_id"]
            }):
                total_progress += progress["value"]
            
            completion_percentage = (total_progress / challenge["goal_value"]) * 100
            
            user_challenges.append({
                "challenge_id": challenge["challenge_id"],
                "name": challenge["name"],
                "challenge_type": challenge["challenge_type"],
                "total_progress": total_progress,
                "goal_value": challenge["goal_value"],
                "completion_percentage": min(completion_percentage, 100),
                "end_date": challenge["end_date"]
            })
    
    # Overall stats
    total_challenges_joined = await db.progress.count_documents({"user_id": current_user["user_id"]})
    total_progress_entries = await db.progress.count_documents({"user_id": current_user["user_id"]})
    
    return {
        "active_challenges": user_challenges,
        "total_challenges_joined": len(user_challenges),
        "total_progress_entries": total_progress_entries,
        "user_role": current_user["role"]
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)