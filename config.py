import os
import json
from pathlib import Path

class Config:
    def __init__(self, config_file="config.json"):
        self.config_file = Path(config_file)
        self.config = self.load_config()
    
    def load_config(self):
        """Load configuration from file or create default"""
        if self.config_file.exists():
            with open(self.config_file, 'r') as f:
                return json.load(f)
        else:
            # Default configuration
            default_config = {
                "zoom": {
                    "client_id": "",
                    "client_secret": "",
                    "redirect_uri": "http://localhost:5000/zoom/callback"
                },
                "teams": {
                    "client_id": "",
                    "client_secret": "",
                    "redirect_uri": "http://localhost:5000/teams/callback",
                    "tenant_id": ""
                },
                "huggingface_token": "",
                "reference_samples": {
                    "Alice": "alice.wav",
                    "Bob": "bob.wav"
                }
            }
            self.save_config(default_config)
            return default_config
    
    def save_config(self, config=None):
        """Save configuration to file"""
        if config:
            self.config = config
        with open(self.config_file, 'w') as f:
            json.dump(self.config, f, indent=2)
    
    def get_zoom_config(self):
        """Get Zoom API configuration"""
        return self.config.get("zoom", {})
    
    def get_teams_config(self):
        """Get Teams API configuration"""
        return self.config.get("teams", {})
    
    def get_huggingface_token(self):
        """Get HuggingFace token"""
        return self.config.get("huggingface_token", "")
    
    def get_reference_samples(self):
        """Get reference speaker samples"""
        return self.config.get("reference_samples", {})
    
    def update_zoom_config(self, client_id, client_secret):
        """Update Zoom configuration"""
        self.config["zoom"]["client_id"] = client_id
        self.config["zoom"]["client_secret"] = client_secret
        self.save_config()
    
    def update_teams_config(self, client_id, client_secret, tenant_id=""):
        """Update Teams configuration"""
        self.config["teams"]["client_id"] = client_id
        self.config["teams"]["client_secret"] = client_secret
        self.config["teams"]["tenant_id"] = tenant_id
        self.save_config()
    
    def update_huggingface_token(self, token):
        """Update HuggingFace token"""
        self.config["huggingface_token"] = token
        self.save_config()
    
    def update_reference_samples(self, samples):
        """Update reference speaker samples"""
        self.config["reference_samples"] = samples
        self.save_config() 