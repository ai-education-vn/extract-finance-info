from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from .presentation.api.v1 import documents
from .presentation.api.v1 import websocket
from .core.config import settings
from .infrastructure.database.connection import async_engine
from .infrastructure.database.models import Base

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    print("🚀 Starting Finance Document Extraction API...")
    
    # Create database tables if using database
    if hasattr(settings, 'DATABASE_URL') and settings.DATABASE_URL:
        try:
            async with async_engine.begin() as conn:
                # Create all tables
                await conn.run_sync(Base.metadata.create_all)
            print("✅ Database tables created/verified")
        except Exception as e:
            print(f"⚠️ Database connection failed, falling back to file storage: {e}")
    
    yield
    
    # Shutdown
    print("🛑 Shutting down...")
    if hasattr(settings, 'DATABASE_URL') and settings.DATABASE_URL:
        await async_engine.dispose()

app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://10.176.175.156:3000"],  # Frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(
    documents.router,
    prefix=f"{settings.API_V1_STR}/documents",
    tags=["documents"]
)
app.include_router(websocket.router, prefix="")

@app.get("/health")
async def health_check():
    return {"status": "healthy", "using_database": bool(hasattr(settings, 'DATABASE_URL') and settings.DATABASE_URL)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)