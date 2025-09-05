import os
from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import NullPool
from contextlib import asynccontextmanager
from loguru import logger
from typing import AsyncGenerator

from .models import Base

# Database configuration
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./trip_planner.db")

# Handle different database types
if DATABASE_URL.startswith("postgresql://"):
    ASYNC_DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://")
    # Create engines for PostgreSQL
    engine = create_engine(
        DATABASE_URL,
        pool_pre_ping=True,
        pool_recycle=300,
        echo=os.getenv("DEBUG", "false").lower() == "true"
    )
    
    async_engine = create_async_engine(
        ASYNC_DATABASE_URL,
        pool_pre_ping=True,
        pool_recycle=300,
        poolclass=NullPool,
        echo=os.getenv("DEBUG", "false").lower() == "true"
    )
else:
    # SQLite configuration
    ASYNC_DATABASE_URL = DATABASE_URL.replace("sqlite:///", "sqlite+aiosqlite:///")
    
    # Create engines for SQLite
    engine = create_engine(
        DATABASE_URL,
        echo=os.getenv("DEBUG", "false").lower() == "true"
    )
    
    async_engine = create_async_engine(
        ASYNC_DATABASE_URL,
        echo=os.getenv("DEBUG", "false").lower() == "true"
    )

# Create session makers
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
AsyncSessionLocal = sessionmaker(
    async_engine, class_=AsyncSession, expire_on_commit=False
)

async def init_db():
    """Initialize the database with tables and extensions"""
    try:
        async with async_engine.begin() as conn:
            if DATABASE_URL.startswith("postgresql://"):
                # PostgreSQL-specific initialization
                # Check if pgvector extension exists
                result = await conn.execute(
                    text("SELECT 1 FROM pg_extension WHERE extname = 'vector'")
                )
                if not result.fetchone():
                    logger.info("Creating pgvector extension...")
                    await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
                    logger.info("pgvector extension created successfully")
                else:
                    logger.info("pgvector extension already exists")
            else:
                # SQLite initialization
                logger.info("Initializing SQLite database...")
            
            # Create all tables
            logger.info("Creating database tables...")
            await conn.run_sync(Base.metadata.create_all)
            logger.info("Database tables created successfully")
            
    except Exception as e:
        logger.error(f"Failed to initialize database: {str(e)}")
        raise

async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    """Get async database session"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception as e:
            await session.rollback()
            logger.error(f"Database session error: {str(e)}")
            raise
        finally:
            await session.close()

def get_sync_session() -> Session:
    """Get synchronous database session"""
    return SessionLocal()

@asynccontextmanager
async def get_db_session():
    """Context manager for database sessions"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception as e:
            await session.rollback()
            logger.error(f"Database transaction failed: {str(e)}")
            raise
        finally:
            await session.close()

async def check_db_connection():
    """Check database connection health"""
    try:
        async with async_engine.begin() as conn:
            await conn.execute(text("SELECT 1"))
        return True
    except Exception as e:
        logger.error(f"Database connection check failed: {str(e)}")
        return False

async def create_vector_index():
    """Create vector indexes for similarity search"""
    try:
        async with async_engine.begin() as conn:
            # Create HNSW index for user preferences
            await conn.execute(text("""
                CREATE INDEX CONCURRENTLY IF NOT EXISTS user_preferences_embedding_hnsw_idx 
                ON user_preferences 
                USING hnsw (preference_embedding vector_cosine_ops)
            """))
            logger.info("Vector indexes created successfully")
    except Exception as e:
        logger.error(f"Failed to create vector indexes: {str(e)}")
        raise

class DatabaseManager:
    """Database manager for handling connections and operations"""
    
    def __init__(self):
        self.engine = async_engine
        self.session_factory = AsyncSessionLocal
    
    async def initialize(self):
        """Initialize database and create necessary extensions"""
        await init_db()
        await create_vector_index()
    
    async def health_check(self) -> bool:
        """Check database health"""
        return await check_db_connection()
    
    async def get_session(self) -> AsyncSession:
        """Get a new database session"""
        return self.session_factory()
    
    @asynccontextmanager
    async def session_scope(self):
        """Provide a transactional scope around a series of operations"""
        session = self.session_factory()
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
    
    async def execute_raw_sql(self, query: str, params: dict = None):
        """Execute raw SQL query"""
        async with self.engine.begin() as conn:
            if params:
                result = await conn.execute(text(query), params)
            else:
                result = await conn.execute(text(query))
            return result.fetchall()
    
    async def close(self):
        """Close database connections"""
        await self.engine.dispose()

# Global database manager instance
db_manager = DatabaseManager()

# Dependency for FastAPI
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency for database sessions"""
    async with db_manager.session_scope() as session:
        yield session