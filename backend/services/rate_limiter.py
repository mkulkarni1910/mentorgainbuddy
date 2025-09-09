"""
Rate limiting service for controlling API usage

Implements sliding window rate limiting to prevent abuse and ensure
fair usage of the AI buddy service across all users.
"""

import asyncio
from typing import Dict, Optional
import time
import redis
from datetime import datetime, timedelta
import logging

from core.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)

class RateLimiter:
    """Rate limiting service using Redis for distributed rate limiting"""
    
    def __init__(self):
        self.settings = settings
        self.redis_client = None
        self._initialize_redis()
    
    def _initialize_redis(self):
        """Initialize Redis connection for rate limiting"""
        try:
            self.redis_client = redis.from_url(
                settings.REDIS_URL,
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5
            )
            # Test connection
            self.redis_client.ping()
            logger.info("Redis connection established for rate limiting")
        except Exception as e:
            logger.warning(f"Redis connection failed, using in-memory rate limiting: {e}")
            self.redis_client = None
            # Fallback to in-memory storage
            self._memory_store = {}
    
    async def check_rate_limit(
        self,
        identifier: str,
        action: str = "message",
        limit: Optional[int] = None,
        window_seconds: int = 60
    ) -> bool:
        """
        Check if the request is within rate limits
        
        Args:
            identifier: User ID or IP address
            action: Type of action (message, upload, etc.)
            limit: Custom limit (defaults to config values)
            window_seconds: Time window for rate limiting
        
        Returns:
            True if request is allowed, False if rate limited
        """
        
        if limit is None:
            limit = self._get_default_limit(action)
        
        key = f"rate_limit:{action}:{identifier}"
        
        if self.redis_client:
            return await self._check_redis_rate_limit(key, limit, window_seconds)
        else:
            return await self._check_memory_rate_limit(key, limit, window_seconds)
    
    def _get_default_limit(self, action: str) -> int:
        """Get default rate limit for action type"""
        limits = {
            "message": settings.RATE_LIMIT_PER_MINUTE,
            "upload": 5,  # 5 uploads per minute
            "search": 30,  # 30 searches per minute
            "feedback": 10  # 10 feedback submissions per minute
        }
        return limits.get(action, settings.RATE_LIMIT_PER_MINUTE)
    
    async def _check_redis_rate_limit(
        self,
        key: str,
        limit: int,
        window_seconds: int
    ) -> bool:
        """Check rate limit using Redis sliding window"""
        
        try:
            current_time = int(time.time())
            window_start = current_time - window_seconds
            
            # Use Redis pipeline for atomic operations
            pipe = self.redis_client.pipeline()
            
            # Remove expired entries
            pipe.zremrangebyscore(key, 0, window_start)
            
            # Count current requests in window
            pipe.zcard(key)
            
            # Add current request
            pipe.zadd(key, {str(current_time): current_time})
            
            # Set expiry for cleanup
            pipe.expire(key, window_seconds + 1)
            
            results = pipe.execute()
            
            current_count = results[1]  # Count after cleanup
            
            # Check if within limit (subtract 1 because we already added current request)
            return current_count <= limit
            
        except Exception as e:
            logger.error(f"Redis rate limit check failed: {e}")
            # Allow request on Redis failure
            return True
    
    async def _check_memory_rate_limit(
        self,
        key: str,
        limit: int,
        window_seconds: int
    ) -> bool:
        """Check rate limit using in-memory storage (fallback)"""
        
        try:
            current_time = time.time()
            window_start = current_time - window_seconds
            
            # Initialize if not exists
            if key not in self._memory_store:
                self._memory_store[key] = []
            
            # Clean old entries
            self._memory_store[key] = [
                timestamp for timestamp in self._memory_store[key]
                if timestamp > window_start
            ]
            
            # Check limit
            if len(self._memory_store[key]) >= limit:
                return False
            
            # Add current request
            self._memory_store[key].append(current_time)
            return True
            
        except Exception as e:
            logger.error(f"Memory rate limit check failed: {e}")
            # Allow request on error
            return True
    
    async def get_rate_limit_status(
        self,
        identifier: str,
        action: str = "message"
    ) -> Dict[str, any]:
        """Get current rate limit status for user"""
        
        limit = self._get_default_limit(action)
        key = f"rate_limit:{action}:{identifier}"
        
        if self.redis_client:
            try:
                current_time = int(time.time())
                window_start = current_time - 60  # 1 minute window
                
                # Count current requests
                current_count = self.redis_client.zcount(key, window_start, current_time)
                
                return {
                    "action": action,
                    "limit": limit,
                    "current_count": current_count,
                    "remaining": max(0, limit - current_count),
                    "window_seconds": 60,
                    "reset_time": current_time + 60
                }
                
            except Exception as e:
                logger.error(f"Error getting rate limit status: {e}")
        
        # Fallback response
        return {
            "action": action,
            "limit": limit,
            "current_count": 0,
            "remaining": limit,
            "window_seconds": 60,
            "reset_time": int(time.time()) + 60
        }
    
    async def reset_rate_limit(self, identifier: str, action: str = "message") -> bool:
        """Reset rate limit for a user (admin function)"""
        
        key = f"rate_limit:{action}:{identifier}"
        
        try:
            if self.redis_client:
                self.redis_client.delete(key)
            else:
                if key in self._memory_store:
                    del self._memory_store[key]
            
            logger.info(f"Reset rate limit for {identifier}:{action}")
            return True
            
        except Exception as e:
            logger.error(f"Error resetting rate limit: {e}")
            return False
    
    async def get_global_rate_limit_stats(self) -> Dict[str, any]:
        """Get global rate limiting statistics (admin function)"""
        
        stats = {
            "total_rate_limited_users": 0,
            "active_rate_limits": 0,
            "redis_connected": bool(self.redis_client),
            "default_limits": {
                "message": settings.RATE_LIMIT_PER_MINUTE,
                "upload": 5,
                "search": 30,
                "feedback": 10
            }
        }
        
        try:
            if self.redis_client:
                # Get all rate limit keys
                rate_limit_keys = self.redis_client.keys("rate_limit:*")
                stats["active_rate_limits"] = len(rate_limit_keys)
                
                # Count unique users
                users = set()
                for key in rate_limit_keys:
                    parts = key.split(":")
                    if len(parts) >= 3:
                        users.add(parts[2])  # user_id
                
                stats["total_rate_limited_users"] = len(users)
            
        except Exception as e:
            logger.error(f"Error getting global rate limit stats: {e}")
        
        return stats
    
    async def cleanup_expired_limits(self):
        """Clean up expired rate limit entries (maintenance task)"""
        
        try:
            if self.redis_client:
                # Get all rate limit keys
                rate_limit_keys = self.redis_client.keys("rate_limit:*")
                
                current_time = int(time.time())
                cleaned_count = 0
                
                for key in rate_limit_keys:
                    # Remove entries older than 1 hour
                    window_start = current_time - 3600
                    removed = self.redis_client.zremrangebyscore(key, 0, window_start)
                    cleaned_count += removed
                    
                    # Remove empty keys
                    if self.redis_client.zcard(key) == 0:
                        self.redis_client.delete(key)
                
                logger.info(f"Cleaned up {cleaned_count} expired rate limit entries")
                return cleaned_count
            
            else:
                # Memory cleanup
                current_time = time.time()
                cleaned_count = 0
                
                for key in list(self._memory_store.keys()):
                    # Remove entries older than 1 hour
                    window_start = current_time - 3600
                    original_count = len(self._memory_store[key])
                    
                    self._memory_store[key] = [
                        timestamp for timestamp in self._memory_store[key]
                        if timestamp > window_start
                    ]
                    
                    cleaned_count += original_count - len(self._memory_store[key])
                    
                    # Remove empty entries
                    if not self._memory_store[key]:
                        del self._memory_store[key]
                
                logger.info(f"Cleaned up {cleaned_count} expired rate limit entries from memory")
                return cleaned_count
                
        except Exception as e:
            logger.error(f"Error during rate limit cleanup: {e}")
            return 0
    
    def get_connection_status(self) -> Dict[str, any]:
        """Get rate limiter connection status"""
        
        status = {
            "redis_connected": False,
            "redis_url": settings.REDIS_URL,
            "fallback_mode": False
        }
        
        if self.redis_client:
            try:
                self.redis_client.ping()
                status["redis_connected"] = True
            except:
                status["redis_connected"] = False
                status["fallback_mode"] = True
        else:
            status["fallback_mode"] = True
        
        return status
