"""
Authentication Manager for Korea Investment API
Handles token management and secure credential storage
"""

import aiohttp
import asyncio
import json
import os
from datetime import datetime, timedelta
from typing import Dict, Optional, Any
import logging
from cryptography.fernet import Fernet

class AuthManager:
    """Manages authentication for Korea Investment API"""
    
    def __init__(self, app_key: str, app_secret: str, base_url: str):
        self.app_key = app_key
        self.app_secret = app_secret
        self.base_url = base_url
        self.logger = logging.getLogger("daytrading.auth")
        
        # Token storage
        self._access_token: Optional[str] = None
        self._token_expires: Optional[datetime] = None
        self._refresh_token: Optional[str] = None
        
        # Session for auth requests
        self._session: Optional[aiohttp.ClientSession] = None
        
        # Token cache file (encrypted)
        self._token_cache_file = os.path.expanduser("~/.ki_daytrading_tokens")
        self._encryption_key = self._get_or_create_encryption_key()
        
        # Load cached tokens if available
        self._load_cached_tokens()
    
    def _get_or_create_encryption_key(self) -> bytes:
        """Get or create encryption key for token storage"""
        key_file = os.path.expanduser("~/.ki_daytrading_key")
        
        if os.path.exists(key_file):
            with open(key_file, 'rb') as f:
                return f.read()
        else:
            key = Fernet.generate_key()
            with open(key_file, 'wb') as f:
                f.write(key)
            os.chmod(key_file, 0o600)  # Restrict access
            return key
    
    def _load_cached_tokens(self):
        """Load cached tokens from encrypted file"""
        if not os.path.exists(self._token_cache_file):
            return
        
        try:
            cipher = Fernet(self._encryption_key)
            with open(self._token_cache_file, 'rb') as f:
                encrypted_data = f.read()
            
            decrypted_data = cipher.decrypt(encrypted_data)
            token_data = json.loads(decrypted_data.decode())
            
            # Check if tokens are still valid
            expires_at = datetime.fromisoformat(token_data.get("expires_at", ""))
            if expires_at > datetime.now():
                self._access_token = token_data.get("access_token")
                self._token_expires = expires_at
                self._refresh_token = token_data.get("refresh_token")
                self.logger.info("Loaded valid cached tokens")
            else:
                self.logger.info("Cached tokens expired")
                os.remove(self._token_cache_file)
                
        except Exception as e:
            self.logger.warning(f"Failed to load cached tokens: {str(e)}")
            if os.path.exists(self._token_cache_file):
                os.remove(self._token_cache_file)
    
    def _save_tokens_to_cache(self):
        """Save tokens to encrypted cache file"""
        try:
            token_data = {
                "access_token": self._access_token,
                "refresh_token": self._refresh_token,
                "expires_at": self._token_expires.isoformat() if self._token_expires else None
            }
            
            cipher = Fernet(self._encryption_key)
            encrypted_data = cipher.encrypt(json.dumps(token_data).encode())
            
            with open(self._token_cache_file, 'wb') as f:
                f.write(encrypted_data)
            
            os.chmod(self._token_cache_file, 0o600)  # Restrict access
            
        except Exception as e:
            self.logger.error(f"Failed to save tokens to cache: {str(e)}")
    
    async def _ensure_session(self):
        """Ensure aiohttp session exists"""
        if not self._session or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=10, connect=2)
            self._session = aiohttp.ClientSession(timeout=timeout)
    
    async def get_access_token(self) -> Dict[str, str]:
        """Get valid access token, refreshing if necessary"""
        # Check if current token is valid
        if self._access_token and self._token_expires and datetime.now() < self._token_expires:
            return {
                "access_token": self._access_token,
                "expires_in": str(int((self._token_expires - datetime.now()).total_seconds()))
            }
        
        # Try to refresh token if we have refresh token
        if self._refresh_token:
            try:
                return await self._refresh_access_token()
            except Exception as e:
                self.logger.warning(f"Token refresh failed: {str(e)}")
        
        # Get new token
        return await self._get_new_token()
    
    async def _get_new_token(self) -> Dict[str, str]:
        """Get new access token from API"""
        await self._ensure_session()
        
        url = f"{self.base_url}/oauth2/tokenP"
        
        data = {
            "grant_type": "client_credentials",
            "appkey": self.app_key,
            "appsecret": self.app_secret
        }
        
        headers = {
            "content-type": "application/json"
        }
        
        self.logger.info("Requesting new access token...")
        
        async with self._session.post(url, json=data, headers=headers) as response:
            if response.status == 200:
                result = await response.json()
                
                # Store tokens
                self._access_token = result["access_token"]
                self._refresh_token = result.get("refresh_token")
                
                # Calculate expiration (24 hours minus 1 hour buffer)
                expires_in = int(result.get("expires_in", 86400)) - 3600
                self._token_expires = datetime.now() + timedelta(seconds=expires_in)
                
                # Save to cache
                self._save_tokens_to_cache()
                
                self.logger.info("Successfully obtained new access token")
                
                return {
                    "access_token": self._access_token,
                    "expires_in": str(expires_in)
                }
            else:
                error_text = await response.text()
                raise Exception(f"Failed to get access token: {response.status} - {error_text}")
    
    async def _refresh_access_token(self) -> Dict[str, str]:
        """Refresh existing access token"""
        await self._ensure_session()
        
        url = f"{self.base_url}/oauth2/tokenP"
        
        data = {
            "grant_type": "refresh_token",
            "appkey": self.app_key,
            "appsecret": self.app_secret,
            "refresh_token": self._refresh_token
        }
        
        headers = {
            "content-type": "application/json"
        }
        
        self.logger.info("Refreshing access token...")
        
        async with self._session.post(url, json=data, headers=headers) as response:
            if response.status == 200:
                result = await response.json()
                
                # Update tokens
                self._access_token = result["access_token"]
                if "refresh_token" in result:
                    self._refresh_token = result["refresh_token"]
                
                # Calculate expiration
                expires_in = int(result.get("expires_in", 86400)) - 3600
                self._token_expires = datetime.now() + timedelta(seconds=expires_in)
                
                # Save to cache
                self._save_tokens_to_cache()
                
                self.logger.info("Successfully refreshed access token")
                
                return {
                    "access_token": self._access_token,
                    "expires_in": str(expires_in)
                }
            else:
                # Refresh failed, get new token
                self.logger.warning("Token refresh failed, getting new token")
                self._refresh_token = None
                return await self._get_new_token()
    
    async def revoke_token(self):
        """Revoke current access token"""
        if not self._access_token:
            return
        
        await self._ensure_session()
        
        url = f"{self.base_url}/oauth2/revokeP"
        
        data = {
            "appkey": self.app_key,
            "appsecret": self.app_secret,
            "token": self._access_token
        }
        
        headers = {
            "content-type": "application/json"
        }
        
        try:
            async with self._session.post(url, json=data, headers=headers) as response:
                if response.status == 200:
                    self.logger.info("Successfully revoked access token")
                else:
                    self.logger.warning(f"Failed to revoke token: {response.status}")
        except Exception as e:
            self.logger.error(f"Error revoking token: {str(e)}")
        
        # Clear tokens
        self._access_token = None
        self._refresh_token = None
        self._token_expires = None
        
        # Remove cache file
        if os.path.exists(self._token_cache_file):
            os.remove(self._token_cache_file)
    
    async def close(self):
        """Close auth manager and cleanup"""
        if self._session and not self._session.closed:
            await self._session.close()
    
    def is_token_valid(self) -> bool:
        """Check if current token is valid"""
        return (
            self._access_token is not None and
            self._token_expires is not None and
            datetime.now() < self._token_expires
        )
    
    def get_token_info(self) -> Dict[str, Any]:
        """Get information about current token"""
        if not self._access_token:
            return {"status": "no_token"}
        
        if not self.is_token_valid():
            return {"status": "expired"}
        
        time_remaining = (self._token_expires - datetime.now()).total_seconds()
        
        return {
            "status": "valid",
            "expires_at": self._token_expires.isoformat(),
            "time_remaining_seconds": int(time_remaining),
            "has_refresh_token": self._refresh_token is not None
        }