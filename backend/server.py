from fastapi import FastAPI, APIRouter
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from contextlib import asynccontextmanager

# Load environment variables
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ.get('DB_NAME', 'xau_trading_bot')]

# Import services
from services.auth import AuthService
from services.trading import TradingEngine
from services.ai_analyzer import AIAnalyzer
from services.news_scraper import NewsScraperService
from services.performance import PerformanceService
from services.websocket_manager import manager

# Initialize services
auth_service = AuthService(db)
trading_engine = TradingEngine(db)
ai_analyzer = AIAnalyzer()
news_scraper = NewsScraperService()
performance_service = PerformanceService(db)

# Import routes
from routes import auth, terminals, trading, admin, subscriptions, websocket, downloads

# Set up route dependencies
auth.set_auth_service(auth_service)
terminals.set_db(db)
trading.set_services(trading_engine, ai_analyzer, news_scraper, performance_service, db)
admin.set_db(db)
subscriptions.set_db(db)
websocket.set_services(manager, db, auth_service)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    logger.info("Starting XAU Trading Bot API...")
    
    # Create admin user if not exists
    await auth_service.create_admin_if_not_exists()
    
    # Create indexes
    await db.users.create_index("email", unique=True)
    await db.users.create_index("id", unique=True)
    await db.terminals.create_index([("user_id", 1), ("account_id", 1)])
    await db.trades.create_index([("user_id", 1), ("created_at", -1)])
    await db.payments.create_index([("user_id", 1), ("status", 1)])
    
    logger.info("XAU Trading Bot API started successfully!")
    
    yield
    
    # Shutdown
    logger.info("Shutting down XAU Trading Bot API...")
    client.close()

# Create the main app
app = FastAPI(
    title="XAU Trading Bot API",
    description="Professional AI-Powered Gold Trading Bot with MT5 Integration",
    version="1.0.0",
    lifespan=lifespan
)

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Health check endpoint
@api_router.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "XAU Trading Bot API",
        "version": "1.0.0"
    }

# Include all route modules
api_router.include_router(auth.router)
api_router.include_router(terminals.router)
api_router.include_router(trading.router)
api_router.include_router(admin.router)
api_router.include_router(subscriptions.router)
api_router.include_router(websocket.router)
api_router.include_router(downloads.router)

# Include the router in the main app
app.include_router(api_router)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
