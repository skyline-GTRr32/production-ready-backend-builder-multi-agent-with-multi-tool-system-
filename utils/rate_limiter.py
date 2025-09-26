"""
Rate limiting utilities for API calls to prevent quota exhaustion.
Handles both Gemini and Groq API rate limits with smart backoff.
"""

import asyncio
import time
import logging
from typing import Dict, Any, Optional, Callable
from dataclasses import dataclass
from functools import wraps


@dataclass
class RateLimitConfig:
    """Rate limiting configuration."""
    requests_per_minute: int = 30
    delay_between_calls: float = 2.0
    retry_attempts: int = 3
    exponential_backoff: bool = True
    free_tier_limits: bool = False


class RateLimiter:
    """
    Rate limiter for API calls with intelligent backoff and retry logic.
    """
    
    def __init__(self, config: RateLimitConfig):
        self.config = config
        self.logger = logging.getLogger(__name__)
        
        # Track API call timing
        self.last_call_time = 0
        self.call_count = 0
        self.minute_start = time.time()
        
        # Track rate limit violations
        self.violations = []
        
        self.logger.info(f"Rate limiter initialized: {config.requests_per_minute} req/min, {config.delay_between_calls}s delay")
    
    async def wait_if_needed(self):
        """Wait if we need to respect rate limits."""
        current_time = time.time()
        
        # Reset counter every minute
        if current_time - self.minute_start >= 60:
            self.call_count = 0
            self.minute_start = current_time
        
        # Check if we've exceeded requests per minute
        if self.call_count >= self.config.requests_per_minute:
            wait_time = 60 - (current_time - self.minute_start)
            if wait_time > 0:
                self.logger.warning(f"Rate limit reached, waiting {wait_time:.1f}s")
                await asyncio.sleep(wait_time)
                self.call_count = 0
                self.minute_start = time.time()
        
        # Ensure minimum delay between calls
        time_since_last = current_time - self.last_call_time
        if time_since_last < self.config.delay_between_calls:
            wait_time = self.config.delay_between_calls - time_since_last
            self.logger.debug(f"Waiting {wait_time:.1f}s between API calls")
            await asyncio.sleep(wait_time)
        
        self.last_call_time = time.time()
        self.call_count += 1
    
    async def execute_with_retry(self, func: Callable, *args, **kwargs):
        """Execute function with retry logic and rate limiting."""
        
        for attempt in range(self.config.retry_attempts):
            try:
                # Wait for rate limiting
                await self.wait_if_needed()
                
                # Execute the function
                result = await func(*args, **kwargs) if asyncio.iscoroutinefunction(func) else func(*args, **kwargs)
                
                self.logger.debug(f"API call successful on attempt {attempt + 1}")
                return result
                
            except Exception as e:
                error_msg = str(e).lower()
                
                # Check if it's a rate limit error
                if any(keyword in error_msg for keyword in ['rate limit', 'quota', '429', 'too many requests']):
                    
                    # Log the violation
                    violation = {
                        "timestamp": time.time(),
                        "attempt": attempt + 1,
                        "error": str(e),
                        "function": func.__name__ if hasattr(func, '__name__') else str(func)
                    }
                    self.violations.append(violation)
                    
                    if attempt < self.config.retry_attempts - 1:
                        # Calculate backoff delay
                        if self.config.exponential_backoff:
                            delay = self.config.delay_between_calls * (2 ** attempt)
                        else:
                            delay = self.config.delay_between_calls * 2
                        
                        # For free tier, use longer delays
                        if self.config.free_tier_limits:
                            delay = max(delay, 10)  # Minimum 10 seconds for free tier
                        
                        self.logger.warning(f"Rate limit hit, retrying in {delay:.1f}s (attempt {attempt + 1}/{self.config.retry_attempts})")
                        await asyncio.sleep(delay)
                        continue
                
                # If it's not a rate limit error, or we've exhausted retries
                if attempt == self.config.retry_attempts - 1:
                    self.logger.error(f"API call failed after {self.config.retry_attempts} attempts: {e}")
                    raise e
                
                # For other errors, shorter retry delay
                await asyncio.sleep(1)
        
        raise Exception(f"Failed after {self.config.retry_attempts} attempts")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get rate limiter statistics."""
        current_time = time.time()
        
        return {
            "requests_this_minute": self.call_count,
            "requests_per_minute_limit": self.config.requests_per_minute,
            "time_until_reset": max(0, 60 - (current_time - self.minute_start)),
            "last_call_ago": current_time - self.last_call_time if self.last_call_time else None,
            "total_violations": len(self.violations),
            "recent_violations": self.violations[-5:] if self.violations else []
        }


def rate_limited(provider: str = "gemini"):
    """
    Decorator to add rate limiting to functions.
    
    Args:
        provider: "gemini" or "groq" to use appropriate rate limits
    """
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Get rate limiter for this provider
            rate_limiter = get_rate_limiter(provider)
            
            # Execute with rate limiting
            return await rate_limiter.execute_with_retry(func, *args, **kwargs)
        
        return wrapper
    return decorator


# Global rate limiters
_rate_limiters: Dict[str, RateLimiter] = {}


def get_rate_limiter(provider: str) -> RateLimiter:
    """Get or create rate limiter for a provider."""
    
    if provider not in _rate_limiters:
        # Load config based on provider
        if provider == "gemini":
            config = RateLimitConfig(
                requests_per_minute=15,
                delay_between_calls=4.5,
                retry_attempts=3,
                exponential_backoff=True,
                free_tier_limits=True
            )
        elif provider == "groq":
            config = RateLimitConfig(
                requests_per_minute=30,
                delay_between_calls=2.5,
                retry_attempts=3,
                exponential_backoff=True,
                free_tier_limits=False
            )
        else:
            # Default conservative config
            config = RateLimitConfig(
                requests_per_minute=10,
                delay_between_calls=6.0,
                retry_attempts=3,
                exponential_backoff=True,
                free_tier_limits=True
            )
        
        _rate_limiters[provider] = RateLimiter(config)
    
    return _rate_limiters[provider]


def get_all_rate_limiter_stats() -> Dict[str, Any]:
    """Get statistics for all rate limiters."""
    return {
        provider: limiter.get_stats() 
        for provider, limiter in _rate_limiters.items()
    }
