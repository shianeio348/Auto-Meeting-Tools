import requests
import json
import base64
import time
from urllib.parse import urlencode

class TeamsAPI:
    def __init__(self, client_id, client_secret, redirect_uri, tenant_id=None):
        self.client_id = client_id
        self.client_secret = client_secret
        self.redirect_uri = redirect_uri
        self.tenant_id = tenant_id or "common"
        self.access_token = None
        self.refresh_token = None
        self.base_url = "https://graph.microsoft.com/v1.0"
    
    def get_authorization_url(self, scopes=None):
        """Generate OAuth authorization URL"""
        if scopes is None:
            scopes = ["https://graph.microsoft.com/User.Read", 
                     "https://graph.microsoft.com/OnlineMeetings.ReadWrite"]
        
        params = {
            'client_id': self.client_id,
            'response_type': 'code',
            'redirect_uri': self.redirect_uri,
            'scope': ' '.join(scopes),
            'response_mode': 'query'
        }
        return f"https://login.microsoftonline.com/{self.tenant_id}/oauth2/v2.0/authorize?{urlencode(params)}"
    
    def exchange_code_for_token(self, authorization_code):
        """Exchange authorization code for access token"""
        url = f"https://login.microsoftonline.com/{self.tenant_id}/oauth2/v2.0/token"
        
        data = {
            'client_id': self.client_id,
            'client_secret': self.client_secret,
            'code': authorization_code,
            'redirect_uri': self.redirect_uri,
            'grant_type': 'authorization_code'
        }
        
        response = requests.post(url, data=data)
        if response.status_code == 200:
            token_data = response.json()
            self.access_token = token_data['access_token']
            self.refresh_token = token_data.get('refresh_token')
            return True
        return False
    
    def refresh_access_token(self):
        """Refresh the access token using refresh token"""
        if not self.refresh_token:
            return False
            
        url = f"https://login.microsoftonline.com/{self.tenant_id}/oauth2/v2.0/token"
        
        data = {
            'client_id': self.client_id,
            'client_secret': self.client_secret,
            'refresh_token': self.refresh_token,
            'grant_type': 'refresh_token'
        }
        
        response = requests.post(url, data=data)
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
            
        url = f"{self.base_url}/communications/callRecords/{meeting_id}"
        headers = {'Authorization': f'Bearer {self.access_token}'}
        
        response = requests.get(url, headers=headers)
        if response.status_code == 200:
            return response.json()
        return None
    
    def create_meeting(self, subject, start_time, end_time, attendees=None):
        """Create a new meeting"""
        if not self.access_token:
            return None
            
        url = f"{self.base_url}/me/onlineMeetings"
        headers = {
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': 'application/json'
        }
        
        data = {
            'subject': subject,
            'startDateTime': start_time,
            'endDateTime': end_time
        }
        
        if attendees:
            data['attendees'] = [{'upn': attendee} for attendee in attendees]
        
        response = requests.post(url, headers=headers, json=data)
        if response.status_code == 201:
            return response.json()
        return None
    
    def join_meeting_url(self, meeting_id):
        """Generate join meeting URL"""
        meeting_info = self.get_meeting_info(meeting_id)
        if meeting_info:
            return meeting_info.get('joinUrl', f"https://teams.microsoft.com/l/meetup-join/{meeting_id}")
        return f"https://teams.microsoft.com/l/meetup-join/{meeting_id}" 