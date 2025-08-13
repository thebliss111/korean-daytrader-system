"""
API Rate Limiter
Simplified version for system integration
"""

import asyncio
import time
from typing import Dict, Optional
from dataclasses import dataclass

from ...utils.logger import setup_logger


@dataclass
class RateLimitConfig:
    """Rate limit configuration for Korea Investment API"""
    calls_per_second: float = 0.8  # Conservative: 0.8 calls per second (1.25s interval)
    calls_per_minute: int = 40     # Conservative: 40 calls per minute 
    burst_size: int = 1            # No burst allowed - KI API is very strict


class TokenBucket:
    """Token bucket for rate limiting"""
    
    def __init__(self, capacity: int, refill_rate: float):
        self.capacity = capacity
        self.tokens = capacity
        self.refill_rate = refill_rate
        self.last_refill = time.time()
        self.lock = asyncio.Lock()
        
    async def acquire(self, tokens: int = 1) -> bool:
        """Acquire tokens"""
        async with self.lock:
            # Refill tokens
            now = time.time()
            elapsed = now - self.last_refill
            self.tokens = min(self.capacity, self.tokens + elapsed * self.refill_rate)
            self.last_refill = now
            
            # Check if we have enough tokens
            if self.tokens >= tokens:
                self.tokens -= tokens
                return True
            return False
            
    async def wait_and_acquire(self, tokens: int = 1) -> float:
        """Wait for tokens and acquire"""
        while True:
            if await self.acquire(tokens):
                return 0
                
            # Calculate wait time
            async with self.lock:
                wait_time = (tokens - self.tokens) / self.refill_rate
                
            await asyncio.sleep(wait_time)
            
    def available_tokens(self) -> float:
        """Get available tokens"""
        now = time.time()
        elapsed = now - self.last_refill
        return min(self.capacity, self.tokens + elapsed * self.refill_rate)


class RateLimiter:
    """API Rate Limiter"""
    
    def __init__(self, config: Optional[RateLimitConfig] = None):
        self.config = config or RateLimitConfig()
        self.logger = setup_logger("RateLimiter")
        
        # Token buckets
        self.second_bucket = TokenBucket(
            capacity=self.config.burst_size,
            refill_rate=self.config.calls_per_second
        )
        self.minute_bucket = TokenBucket(
            capacity=self.config.calls_per_minute,
            refill_rate=self.config.calls_per_minute / 60
        )
        
        # Statistics
        self.stats = {
            "total_calls": 0,
            "total_wait_time": 0,
            "rate_limit_hits": 0
        }
        
    async def acquire(self, endpoint: Optional[str] = None) -> float:
        """Acquire API call permission with conservative KI API limits"""
        start_time = time.time()
        
        # Wait for tokens
        await self.second_bucket.wait_and_acquire()
        await self.minute_bucket.wait_and_acquire()
        
        # Additional conservative delay for KI API stability
        # Always wait at least 1.3 seconds between calls
        await asyncio.sleep(1.3)
        
        # Update statistics
        wait_time = time.time() - start_time
        self.stats["total_calls"] += 1
        self.stats["total_wait_time"] += wait_time
        
        if wait_time > 1.3:
            self.stats["rate_limit_hits"] += 1
            self.logger.debug(f"Rate limit hit, waited {wait_time:.2f}s for {endpoint}")
            
        return wait_time
        
    def get_status(self) -> Dict[str, any]:
        """Get rate limiter status"""
        return {
            "second_tokens": self.second_bucket.available_tokens(),
            "minute_tokens": self.minute_bucket.available_tokens(),
            "stats": dict(self.stats),
            "config": {
                "calls_per_second": self.config.calls_per_second,
                "calls_per_minute": self.config.calls_per_minute,
                "burst_size": self.config.burst_size
            }
        }