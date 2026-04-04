"""
Korea Investment Securities Authentication Manager
Real API implementation
"""

import asyncio
import aiohttp
import json
from datetime import datetime, timedelta
from typing import Dict, Optional, Any

from ...utils.logger import setup_logger


class AuthManager:
    """Korea Investment Securities Authentication Manager"""
    
    def __init__(self, app_key: str, app_secret: str, base_url: str):
        self.app_key = app_key
        self.app_secret = app_secret
        self.base_url = base_url
        self.logger = setup_logger("AuthManager")
        
        # Token cache
        self.access_token: Optional[str] = None
        self.token_expires: Optional[datetime] = None
        self.websocket_approval_key: Optional[str] = None
        self.ws_key_expires: Optional[datetime] = None
        
        # HTTP session
        self.session: Optional[aiohttp.ClientSession] = None
        
        # API endpoints
        self.oauth_endpoint = "/oauth2/tokenP"
        self.ws_approval_endpoint = "/oauth2/Approval"
        
    async def initialize(self):
        """Initialize auth manager"""
        if not self.session:
            timeout = aiohttp.ClientTimeout(total=30)
            self.session = aiohttp.ClientSession(timeout=timeout)
            
    async def close(self):
        """Close auth manager and cleanup resources"""
        try:
            if self.session and not self.session.closed:
                await self.session.close()
                # Wait a bit for underlying connections to close
                await asyncio.sleep(0.1)
        except Exception as e:
            self.logger.warning(f"Error closing auth session: {e}")
        finally:
            self.session = None
            
    async def get_access_token(self) -> Dict[str, Any]:
        """Get OAuth2 access token"""
        # Check cached token (with 5-minute buffer for safety)
        if (self.access_token and self.token_expires and 
            datetime.now() < self.token_expires - timedelta(minutes=5)):
            return {
                "access_token": self.access_token,
                "expires_in": int((self.token_expires - datetime.now()).total_seconds())
            }
            
        # Request new token
        url = f"{self.base_url}{self.oauth_endpoint}"
        headers = {
            "Content-Type": "application/json",
            "Accept": "text/plain",
            "charset": "UTF-8",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
        }
        
        body = {
            "grant_type": "client_credentials",
            "appkey": self.app_key,
            "appsecret": self.app_secret
        }
        
        try:
            # Check if session is still valid
            if not self.session or self.session.closed:
                raise RuntimeError("Auth session is closed or not initialized")
                
            async with self.session.post(url, headers=headers, data=json.dumps(body)) as response:
                if response.status != 200:
                    error_text = await response.text()
                    raise Exception(f"Token request failed: {response.status} - {error_text}")
                
                data = await response.json()
                
                # Check for API error
                if data.get("error"):
                    raise Exception(f"Token error: {data['error']} - {data.get('error_description', '')}")
                
                # Cache token (KIS tokens are valid for 24 hours)
                self.access_token = data["access_token"]
                expires_in = int(data.get("expires_in", 86400))  # Default 24 hours
                self.token_expires = datetime.now() + timedelta(seconds=expires_in)
                
                self.logger.info(f"Access token obtained, expires in {expires_in} seconds")
                
                return {
                    "access_token": self.access_token,
                    "expires_in": expires_in
                }
                
        except Exception as e:
            self.logger.error(f"Failed to get access token: {e}")
            raise
        
    async def get_websocket_approval_key(self) -> str:
        """Get WebSocket approval key"""
        # Check cached key (with 1-hour buffer for safety)
        if (self.websocket_approval_key and self.ws_key_expires and 
            datetime.now() < self.ws_key_expires - timedelta(hours=1)):
            return self.websocket_approval_key
            
        # Request new approval key
        url = f"{self.base_url}{self.ws_approval_endpoint}"
        headers = {
            "Content-Type": "application/json",
            "Accept": "text/plain",
            "charset": "UTF-8"
        }
        
        body = {
            "grant_type": "client_credentials",
            "appkey": self.app_key,
            "secretkey": self.app_secret
        }
        
        try:
            # Check if session is still valid
            if not self.session or self.session.closed:
                raise RuntimeError("Auth session is closed or not initialized")
                
            async with self.session.post(url, headers=headers, data=json.dumps(body)) as response:
                if response.status != 200:
                    error_text = await response.text()
                    raise Exception(f"WebSocket approval request failed: {response.status} - {error_text}")
                
                data = await response.json()
                
                # Check for API error
                if data.get("error"):
                    raise Exception(f"WebSocket approval error: {data['error']}")
                
                # Cache approval key (valid for 24 hours)
                self.websocket_approval_key = data["approval_key"]
                self.ws_key_expires = datetime.now() + timedelta(hours=23)
                
                self.logger.info("WebSocket approval key obtained")
                return self.websocket_approval_key
                
        except Exception as e:
            self.logger.error(f"Failed to get WebSocket approval key: {e}")
            raise
        
    async def revoke_token(self) -> bool:
        """Revoke access token"""
        try:
            # KIS doesn't have explicit token revocation endpoint
            # Simply clear cache to force re-authentication
            self.clear_cache()
            self.logger.info("Token revoked (cache cleared)")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to revoke token: {e}")
            return False
        
    def clear_cache(self):
        """Clear authentication cache"""
        self.access_token = None
        self.token_expires = None
        self.websocket_approval_key = None
        self.ws_key_expires = None
        self.logger.info("Authentication cache cleared")
        
    def get_auth_headers(self, tr_id: str, custtype: str = "P") -> Dict[str, str]:
        """Get headers for authenticated API requests"""
        if not self.access_token:
            raise Exception("No access token available - call get_access_token() first")
            
        return {
            "Content-Type": "application/json",
            "authorization": f"Bearer {self.access_token}",
            "appkey": self.app_key,
            "appsecret": self.app_secret,
            "tr_id": tr_id,
            "custtype": custtype,  # P=Individual, B=Corporate
            "tr_cont": "",  # Will be set by caller for pagination
        }
        
    def is_token_valid(self) -> bool:
        """Check if current token is valid"""
        return (self.access_token is not None and 
                self.token_expires is not None and 
                datetime.now() < self.token_expires - timedelta(minutes=5))
        
    def is_ws_key_valid(self) -> bool:
        """Check if WebSocket key is valid"""
        return (self.websocket_approval_key is not None and 
                self.ws_key_expires is not None and 
                datetime.now() < self.ws_key_expires - timedelta(hours=1))