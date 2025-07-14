import utils.http_session
import utils.transport
import utils.session
from flask import Flask, render_template, request, redirect, url_for, flash, session
import subprocess
import os
from config import Config
from zoom_api import ZoomAPI
from teams_api import TeamsAPI

app = Flask(__name__)
app.secret_key = 'your_secret_key'
config = Config()

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        meeting_link = request.form['meeting_link']
        
        if not meeting_link:
            flash('Please enter a meeting link.')
            return redirect(url_for('index'))
        
        # Auto-detect platform from link
        def detect_platform(link):
            if 'meet.google.com' in link:
                return 'meet'
            elif 'zoom.us' in link:
                return 'zoom'
            elif 'teams.live.com' in link:
                return 'teams'
            else:
                return None
        platform = detect_platform(meeting_link)
        if not platform:
            flash('Could not detect platform from the meeting link. Please check your link.')
            return redirect(url_for('index'))
        # Check if API credentials are configured
        if platform == 'zoom':
            zoom_config = config.get_zoom_config()
            if not zoom_config.get('client_id') or not zoom_config.get('client_secret'):
                flash('Zoom API credentials not configured. Please set them up first.')
                return redirect(url_for('index'))
        elif platform == 'teams':
            teams_config = config.get_teams_config()
            if not teams_config.get('client_id') or not teams_config.get('client_secret'):
                flash('Teams API credentials not configured. Please set them up first.')
                return redirect(url_for('index'))
        # Start the transcription process
        try:
            print(f"Starting transcription process for {platform} meeting...")
            print(f"Command: python auto_transcribe_meeting.py {platform} {meeting_link}")
            # Use the virtual environment's Python interpreter
            venv_python = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'venv', 'Scripts', 'python.exe')
            if os.path.exists(venv_python):
                python_cmd = venv_python
            else:
                python_cmd = 'python'  # fallback to system python
            
            process = subprocess.Popen(
                [python_cmd, 'auto_transcribe_meeting.py', platform, meeting_link],
                cwd=os.path.dirname(os.path.abspath(__file__)),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            try:
                stdout, stderr = process.communicate(timeout=15)
                output = (stdout or '') + '\n' + (stderr or '')
                if 'Google login required' in output or 'login' in output.lower():
                    flash('Google login required. Please log in in the opened browser window.')
                elif 'error' in output.lower() or 'fail' in output.lower():
                    flash('An error occurred: ' + output)
                else:
                    flash('Transcription started! Check transcript.txt after the meeting.')
            except subprocess.TimeoutExpired:
                print("Transcription process started successfully!")
                flash('Transcription started! Check transcript.txt after the meeting.')
        except Exception as e:
            flash(f'Error starting transcription: {str(e)}')
            print(f"Detailed error: {e}")
        return redirect(url_for('index'))
    return render_template('index.html')

@app.route('/setup')
def setup():
    """Configuration setup page"""
    return render_template('setup.html', config=config.config)

@app.route('/setup/zoom', methods=['POST'])
def setup_zoom():
    """Setup Zoom API credentials"""
    client_id = request.form.get('zoom_client_id')
    client_secret = request.form.get('zoom_client_secret')
    
    if client_id and client_secret:
        config.update_zoom_config(client_id, client_secret)
        flash('Zoom API credentials updated successfully!')
    else:
        flash('Please provide both Client ID and Client Secret.')
    
    return redirect(url_for('setup'))

@app.route('/setup/teams', methods=['POST'])
def setup_teams():
    """Setup Teams API credentials"""
    client_id = request.form.get('teams_client_id')
    client_secret = request.form.get('teams_client_secret')
    tenant_id = request.form.get('teams_tenant_id', '')
    
    if client_id and client_secret:
        config.update_teams_config(client_id, client_secret, tenant_id)
        flash('Teams API credentials updated successfully!')
    else:
        flash('Please provide both Client ID and Client Secret.')
    
    return redirect(url_for('setup'))

@app.route('/setup/huggingface', methods=['POST'])
def setup_huggingface():
    """Setup HuggingFace token"""
    token = request.form.get('huggingface_token')
    
    if token:
        config.update_huggingface_token(token)
        flash('HuggingFace token updated successfully!')
    else:
        flash('Please provide a HuggingFace token.')
    
    return redirect(url_for('setup'))

@app.route('/zoom/auth')
def zoom_auth():
    """Initiate Zoom OAuth flow"""
    zoom_config = config.get_zoom_config()
    if not zoom_config.get('client_id'):
        flash('Zoom API credentials not configured.')
        return redirect(url_for('setup'))
    
    zoom_api = ZoomAPI(
        zoom_config['client_id'],
        zoom_config['client_secret'],
        zoom_config['redirect_uri']
    )
    
    auth_url = zoom_api.get_authorization_url()
    return redirect(auth_url)

@app.route('/zoom/callback')
def zoom_callback():
    """Handle Zoom OAuth callback"""
    code = request.args.get('code')
    if not code:
        flash('Authorization failed.')
        return redirect(url_for('index'))
    
    zoom_config = config.get_zoom_config()
    zoom_api = ZoomAPI(
        zoom_config['client_id'],
        zoom_config['client_secret'],
        zoom_config['redirect_uri']
    )
    
    if zoom_api.exchange_code_for_token(code):
        session['zoom_access_token'] = zoom_api.access_token
        session['zoom_refresh_token'] = zoom_api.refresh_token
        flash('Zoom authentication successful!')
    else:
        flash('Zoom authentication failed.')
    
    return redirect(url_for('index'))

@app.route('/teams/auth')
def teams_auth():
    """Initiate Teams OAuth flow"""
    teams_config = config.get_teams_config()
    if not teams_config.get('client_id'):
        flash('Teams API credentials not configured.')
        return redirect(url_for('setup'))
    
    teams_api = TeamsAPI(
        teams_config['client_id'],
        teams_config['client_secret'],
        teams_config['redirect_uri'],
        teams_config.get('tenant_id')
    )
    
    auth_url = teams_api.get_authorization_url()
    return redirect(auth_url)

@app.route('/teams/callback')
def teams_callback():
    """Handle Teams OAuth callback"""
    code = request.args.get('code')
    if not code:
        flash('Authorization failed.')
        return redirect(url_for('index'))
    
    teams_config = config.get_teams_config()
    teams_api = TeamsAPI(
        teams_config['client_id'],
        teams_config['client_secret'],
        teams_config['redirect_uri'],
        teams_config.get('tenant_id')
    )
    
    if teams_api.exchange_code_for_token(code):
        session['teams_access_token'] = teams_api.access_token
        session['teams_refresh_token'] = teams_api.refresh_token
        flash('Teams authentication successful!')
    else:
        flash('Teams authentication failed.')
    
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True, use_reloader=False) 