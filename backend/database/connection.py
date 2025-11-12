"""
Database connection pool management
"""
import logging
from typing import Optional
from backend.core.config import config

logger = logging.getLogger(__name__)

# PostgreSQL & pgvector
try:
    import psycopg2
    from psycopg2.pool import ThreadedConnectionPool
    PSYCOPG2_AVAILABLE = True
except ImportError:
    PSYCOPG2_AVAILABLE = False
    psycopg2 = None
    ThreadedConnectionPool = None

# Global connection pool
connection_pool = None


def get_connection_pool():
    """Get or create database connection pool"""
    global connection_pool
    
    if connection_pool:
        return connection_pool
    
    if not PSYCOPG2_AVAILABLE:
        logger.warning("psycopg2-binary not installed")
        return None
    
    if not config.DATABASE_URL:
        logger.warning("DATABASE_URL not configured")
        return None
    
    try:
        connection_pool = ThreadedConnectionPool(1, 10, config.DATABASE_URL)
        logger.info("✅ Database connection pool created")
        return connection_pool
    except Exception as e:
        logger.error(f"Failed to create connection pool: {e}")
        return None


def close_connection_pool():
    """Close database connection pool"""
    global connection_pool
    if connection_pool:
        connection_pool.closeall()
        connection_pool = None
        logger.info("Database connection pool closed")

