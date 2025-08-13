"""
Rate Limiter for Korea Investment API
Ensures compliance with API rate limits
"""

import asyncio
import time
from typing import Dict, Optional
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import logging

@dataclass
class RateLimitBucket:
    """Rate limit bucket for tracking API calls"""
    capacity: int
    refill_rate: float  # tokens per second
    tokens: float = field(default_factory=lambda: 0)
    last_refill: float = field(default_factory=time.time)
    
    def refill(self):
        """Refill tokens based on elapsed time"""
        now = time.time()
        elapsed = now - self.last_refill
        
        # Add tokens based on refill rate
        tokens_to_add = elapsed * self.refill_rate
        self.tokens = min(self.capacity, self.tokens + tokens_to_add)
        self.last_refill = now
    
    def can_consume(self, tokens: int = 1) -> bool:
        """Check if we can consume tokens"""
        self.refill()
        return self.tokens >= tokens
    
    def consume(self, tokens: int = 1) -> bool:
        """Consume tokens if available"""
        if self.can_consume(tokens):
            self.tokens -= tokens
            return True
        return False
    
    def time_until_available(self, tokens: int = 1) -> float:
        """Calculate time until tokens are available"""
        self.refill()
        if self.tokens >= tokens:
            return 0
        
        tokens_needed = tokens - self.tokens
        return tokens_needed / self.refill_rate

class RateLimiter:
    """
    Rate limiter for Korea Investment API
    
    Limits:
    - 20 requests per second (general)
    - 10 orders per second
    - 5 WebSocket subscriptions per second
    """
    
    def __init__(self):
        self.logger = logging.getLogger("daytrading.rate_limiter")
        
        # Different buckets for different API types
        self.buckets = {
            "general": RateLimitBucket(capacity=20, refill_rate=20),  # 20/sec
            "order": RateLimitBucket(capacity=10, refill_rate=10),     # 10/sec
            "websocket": RateLimitBucket(capacity=5, refill_rate=5),   # 5/sec
            "auth": RateLimitBucket(capacity=2, refill_rate=0.033)     # 2/min
        }
        
        # Per-endpoint rate limits (more restrictive)
        self.endpoint_limits = {
            "/quotations/inquire-price": RateLimitBucket(capacity=10, refill_rate=10),
            "/quotations/inquire-asking-price": RateLimitBucket(capacity=5, refill_rate=5),
            "/trading/order-cash": RateLimitBucket(capacity=5, refill_rate=5),
            "/trading/inquire-balance": RateLimitBucket(capacity=2, refill_rate=2)
        }
        
        # Track request history for monitoring
        self.request_history: Dict[str, list] = {
            "timestamps": [],
            "endpoints": []
        }
        
        # Burst protection
        self.burst_window = timedelta(seconds=1)
        self.max_burst = 15
        
        # Lock for thread safety
        self._lock = asyncio.Lock()
    
    async def acquire(self, endpoint: str = "general", priority: int = 1) -> bool:
        """
        Acquire rate limit token for API request
        
        Args:
            endpoint: API endpoint or category
            priority: Request priority (1-3, higher = more important)
            
        Returns:
            True if request can proceed
        """
        async with self._lock:
            # Determine which bucket to use
            bucket_name = self._get_bucket_name(endpoint)
            bucket = self.buckets.get(bucket_name, self.buckets["general"])
            
            # Check endpoint-specific limit
            if endpoint in self.endpoint_limits:
                endpoint_bucket = self.endpoint_limits[endpoint]
                if not endpoint_bucket.can_consume():
                    wait_time = endpoint_bucket.time_until_available()
                    self.logger.debug(f"Endpoint rate limit hit for {endpoint}, waiting {wait_time:.2f}s")
                    await asyncio.sleep(wait_time)
                    endpoint_bucket.consume()
            
            # Check general bucket
            if not bucket.can_consume():
                wait_time = bucket.time_until_available()
                
                # High priority requests get shorter wait
                if priority > 1:
                    wait_time = wait_time * (1 / priority)
                
                self.logger.debug(f"Rate limit hit for {bucket_name}, waiting {wait_time:.2f}s")
                await asyncio.sleep(wait_time)
            
            # Consume token
            bucket.consume()
            
            # Record request
            self._record_request(endpoint)
            
            # Check burst protection
            if self._check_burst_limit():
                self.logger.warning("Burst limit reached, adding delay")
                await asyncio.sleep(0.5)
            
            return True
    
    def _get_bucket_name(self, endpoint: str) -> str:
        """Determine which rate limit bucket to use"""
        if "order" in endpoint.lower():
            return "order"
        elif "websocket" in endpoint.lower() or "ws" in endpoint.lower():
            return "websocket"
        elif "oauth" in endpoint.lower() or "token" in endpoint.lower():
            return "auth"
        else:
            return "general"
    
    def _record_request(self, endpoint: str):
        """Record request for monitoring"""
        now = datetime.now()
        
        # Add to history
        self.request_history["timestamps"].append(now)
        self.request_history["endpoints"].append(endpoint)
        
        # Clean old entries (keep last minute)
        cutoff = now - timedelta(minutes=1)
        while (self.request_history["timestamps"] and 
               self.request_history["timestamps"][0] < cutoff):
            self.request_history["timestamps"].pop(0)
            self.request_history["endpoints"].pop(0)
    
    def _check_burst_limit(self) -> bool:
        """Check if we're exceeding burst limits"""
        now = datetime.now()
        cutoff = now - self.burst_window
        
        # Count recent requests
        recent_count = sum(1 for ts in self.request_history["timestamps"] if ts > cutoff)
        
        return recent_count >= self.max_burst
    
    def get_current_limits(self) -> Dict[str, Dict[str, float]]:
        """Get current rate limit status"""
        status = {}
        
        for name, bucket in self.buckets.items():
            bucket.refill()
            status[name] = {
                "available": bucket.tokens,
                "capacity": bucket.capacity,
                "usage_pct": (bucket.capacity - bucket.tokens) / bucket.capacity * 100
            }
        
        # Add request history stats
        now = datetime.now()
        last_minute = sum(1 for ts in self.request_history["timestamps"] 
                         if ts > now - timedelta(minutes=1))
        last_second = sum(1 for ts in self.request_history["timestamps"] 
                         if ts > now - timedelta(seconds=1))
        
        status["stats"] = {
            "requests_last_minute": last_minute,
            "requests_last_second": last_second,
            "burst_warning": last_second >= self.max_burst * 0.8
        }
        
        return status
    
    async def wait_if_needed(self, endpoint: str = "general") -> float:
        """
        Wait if rate limit would be exceeded
        
        Returns:
            Time waited in seconds
        """
        start_time = time.time()
        
        bucket_name = self._get_bucket_name(endpoint)
        bucket = self.buckets.get(bucket_name, self.buckets["general"])
        
        wait_time = bucket.time_until_available()
        if wait_time > 0:
            self.logger.info(f"Rate limit pre-wait: {wait_time:.2f}s for {bucket_name}")
            await asyncio.sleep(wait_time)
        
        return time.time() - start_time
    
    def reset_bucket(self, bucket_name: str):
        """Reset a specific rate limit bucket"""
        if bucket_name in self.buckets:
            bucket = self.buckets[bucket_name]
            bucket.tokens = bucket.capacity
            bucket.last_refill = time.time()
            self.logger.info(f"Reset rate limit bucket: {bucket_name}")
    
    def emergency_slowdown(self):
        """Emergency slowdown - reduce all limits by 50%"""
        self.logger.warning("Emergency slowdown activated")
        
        for bucket in self.buckets.values():
            bucket.tokens = min(bucket.tokens, bucket.capacity * 0.5)
            bucket.refill_rate *= 0.5
        
        # Add delay
        time.sleep(1)
    
    def get_endpoint_stats(self) -> Dict[str, int]:
        """Get statistics by endpoint"""
        endpoint_counts = {}
        
        for endpoint in self.request_history["endpoints"]:
            endpoint_counts[endpoint] = endpoint_counts.get(endpoint, 0) + 1
        
        return endpoint_counts