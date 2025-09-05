import os
import asyncio
from typing import Optional, AsyncGenerator
from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
import logging

logger = logging.getLogger(__name__)

class DatabaseConfig:
    """Database configuration and connection management"""
    
    def __init__(self):
        self.database_url = os.getenv(
            "DATABASE_URL", 
            "sqlite:///./trip_planner.db"
        )
        # Handle async URL conversion for both PostgreSQL and SQLite
        if self.database_url.startswith("postgresql://"):
            self.async_database_url = self.database_url.replace("postgresql://", "postgresql+asyncpg://")
        elif self.database_url.startswith("sqlite://"):
            self.async_database_url = self.database_url.replace("sqlite://", "sqlite+aiosqlite://")
        else:
            self.async_database_url = self.database_url
        
        # For testing, use SQLite
        self.test_database_url = "sqlite:///./test_trip_planner.db"
        self.async_test_database_url = "sqlite+aiosqlite:///./test_trip_planner.db"
        
        self.is_testing = os.getenv("TESTING", "false").lower() == "true"
        
        # Connection pool settings
        self.pool_size = int(os.getenv("DB_POOL_SIZE", "10"))
        self.max_overflow = int(os.getenv("DB_MAX_OVERFLOW", "20"))
        self.pool_timeout = int(os.getenv("DB_POOL_TIMEOUT", "30"))
        
        self._engine = None
        self._async_engine = None
        self._session_factory = None
        self._async_session_factory = None
    
    @property
    def current_database_url(self) -> str:
        """Get current database URL based on environment"""
        return self.test_database_url if self.is_testing else self.database_url
    
    @property
    def current_async_database_url(self) -> str:
        """Get current async database URL based on environment"""
        return self.async_test_database_url if self.is_testing else self.async_database_url
    
    def get_engine(self):
        """Get synchronous database engine"""
        if self._engine is None:
            if self.is_testing or self.current_database_url.startswith("sqlite://"):
                self._engine = create_engine(
                    self.current_database_url,
                    poolclass=StaticPool,
                    connect_args={"check_same_thread": False},
                    echo=False
                )
            else:
                self._engine = create_engine(
                    self.current_database_url,
                    pool_size=self.pool_size,
                    max_overflow=self.max_overflow,
                    pool_timeout=self.pool_timeout,
                    echo=False
                )
        return self._engine
    
    def get_async_engine(self):
        """Get asynchronous database engine"""
        if self._async_engine is None:
            if self.is_testing or self.current_async_database_url.startswith("sqlite+aiosqlite://"):
                self._async_engine = create_async_engine(
                    self.current_async_database_url,
                    poolclass=StaticPool,
                    connect_args={"check_same_thread": False},
                    echo=False
                )
            else:
                self._async_engine = create_async_engine(
                    self.current_async_database_url,
                    pool_size=self.pool_size,
                    max_overflow=self.max_overflow,
                    pool_timeout=self.pool_timeout,
                    echo=False
                )
        return self._async_engine
    
    def get_session_factory(self):
        """Get synchronous session factory"""
        if self._session_factory is None:
            self._session_factory = sessionmaker(
                bind=self.get_engine(),
                autocommit=False,
                autoflush=False
            )
        return self._session_factory
    
    def get_async_session_factory(self):
        """Get asynchronous session factory"""
        if self._async_session_factory is None:
            self._async_session_factory = async_sessionmaker(
                bind=self.get_async_engine(),
                class_=AsyncSession,
                autocommit=False,
                autoflush=False,
                expire_on_commit=False
            )
        return self._async_session_factory
    
    def get_session(self) -> Session:
        """Get synchronous database session"""
        return self.get_session_factory()()
    
    async def get_async_session(self) -> AsyncSession:
        """Get asynchronous database session"""
        async_session_factory = self.get_async_session_factory()
        return async_session_factory()
    
    async def get_async_session_generator(self) -> AsyncGenerator[AsyncSession, None]:
        """Get async session generator for dependency injection"""
        async with self.get_async_session_factory()() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
            finally:
                await session.close()
    
    async def setup_database(self):
        """Setup database with required extensions"""
        try:
            # Only setup pgvector extension for PostgreSQL
            if not self.is_testing and self.database_url.startswith("postgresql://"):
                engine = self.get_engine()
                with engine.connect() as conn:
                    # Check if pgvector extension exists
                    result = conn.execute(text(
                        "SELECT 1 FROM pg_extension WHERE extname = 'vector'"
                    ))
                    if not result.fetchone():
                        try:
                            conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
                            conn.commit()
                            logger.info("pgvector extension created successfully")
                        except Exception as e:
                            logger.warning(f"Could not create pgvector extension: {e}")
                            logger.info("Continuing without pgvector - vector operations will use fallback")
            elif self.database_url.startswith("sqlite://"):
                logger.info("Using SQLite database - no extensions needed")
            
            logger.info("Database setup completed")
            
        except Exception as e:
            logger.error(f"Database setup failed: {e}")
            raise
    
    async def test_connection(self) -> bool:
        """Test database connection"""
        try:
            async with self.get_async_session_factory()() as session:
                await session.execute(text("SELECT 1"))
                return True
        except Exception as e:
            logger.error(f"Database connection test failed: {e}")
            return False
    
    async def close_connections(self):
        """Close all database connections"""
        if self._async_engine:
            await self._async_engine.dispose()
        if self._engine:
            self._engine.dispose()
        
        # Reset instances
        self._engine = None
        self._async_engine = None
        self._session_factory = None
        self._async_session_factory = None

# Global database configuration instance
db_config = DatabaseConfig()

# Convenience functions
def get_db_session() -> Session:
    """Get synchronous database session"""
    return db_config.get_session()

async def get_async_db_session() -> AsyncSession:
    """Get asynchronous database session"""
    return await db_config.get_async_session()

async def get_async_db_session_dependency() -> AsyncGenerator[AsyncSession, None]:
    """Dependency for FastAPI to get async database session"""
    async for session in db_config.get_async_session_generator():
        yield session

async def setup_database():
    """Setup database with extensions"""
    await db_config.setup_database()

async def test_database_connection() -> bool:
    """Test database connection"""
    return await db_config.test_connection()

async def close_database_connections():
    """Close all database connections"""
    await db_config.close_connections()