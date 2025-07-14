import requests
import json
import base64
import time
from urllib.parse import urlencode

class ZoomAPI:
    def __init__(self, client_id, client_secret, redirect_uri):
        self.client_id = client_id
        self.client_secret = client_secret
        self.redirect_uri = redirect_uri
        self.access_token = None
        self.refresh_token = None
        self.base_url = "https://api.zoom.us/v2"
    
    def get_authorization_url(self):
        """Generate OAuth authorization URL"""
        params = {
            'response_type': 'code',
            'client_id': self.client_id,
            'redirect_uri': self.redirect_uri
        }
        return f"https://zoom.us/oauth/authorize?{urlencode(params)}"
    
    def exchange_code_for_token(self, authorization_code):
        """Exchange authorization code for access token"""
        url = "https://zoom.us/oauth/token"
        credentials = base64.b64encode(f"{self.client_id}:{self.client_secret}".encode()).decode()
        
        headers = {
            'Authorization': f'Basic {credentials}',
            'Content-Type': 'application/x-www-form-urlencoded'
        }
        
        data = {
            'grant_type': 'authorization_code',
            'code': authorization_code,
            'redirect_uri': self.redirect_uri
        }
        
        response = requests.post(url, headers=headers, data=data)
        if response.status_code == 200:
            token_data = response.json()
            self.access_token = token_data['access_token']
            self.refresh_token = token_data['refresh_token']
            return True
        return False
    
    def refresh_access_token(self):
        """Refresh the access token using refresh token"""
        url = "https://zoom.us/oauth/token"
        credentials = base64.b64encode(f"{self.client_id}:{self.client_secret}".encode()).decode()
        
        headers = {
            'Authorization': f'Basic {credentials}',
            'Content-Type': 'application/x-www-form-urlencoded'
        }
        
        data = {
            'grant_type': 'refresh_token',
            'refresh_token': self.refresh_token
        }
        
        response = requests.post(url, headers=headers, data=data)
        if response.status_code == 200:
            token_data = response.json()
            self.access_token = token_data['access_token']
            self.refresh_token = token_data.get('refresh_token', self.refresh_token)
            return True
        return False
    
    def get_meeting_info(self, meeting_id):
        """Get meeting information"""
        if not self.access_token:
            return None
            
        url = f"{self.base_url}/meetings/{meeting_id}"
        headers = {'Authorization': f'Bearer {self.access_token}'}
        
        response = requests.get(url, headers=headers)
        if response.status_code == 200:
            return response.json()
        return None
    
    def join_meeting_url(self, meeting_id, password=None):
        """Generate join meeting URL"""
        meeting_info = self.get_meeting_info(meeting_id)
        if meeting_info:
            join_url = meeting_info.get('join_url', f"https://zoom.us/j/{meeting_id}")
            if password:
                join_url += f"?pwd={password}"
            return join_url
        return f"https://zoom.us/j/{meeting_id}" 