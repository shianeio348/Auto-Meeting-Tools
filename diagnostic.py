#!/usr/bin/env python3
"""
Diagnostic script to identify issues with meeting content capture
"""

import sounddevice as sd
import numpy as np
import os
import sys
import whisper
import tempfile
import soundfile as sf

def check_audio_devices():
    """Check available audio devices and VB-Cable status"""
    print("=== AUDIO DEVICE DIAGNOSTIC ===")
    devices = sd.query_devices()
    
    print(f"Total devices found: {len(devices)}")
    
    vb_cable_found = False
    print("\nInput devices:")
    for idx, device in enumerate(devices):
        if device['max_input_channels'] > 0:
            print(f"  {idx}: {device['name']} (channels: {device['max_input_channels']})")
            if 'vb-audio' in device['name'].lower() or 'virtual cable' in device['name'].lower():
                vb_cable_found = True
                print(f"    *** VB-Cable device found at index {idx} ***")
    
    if not vb_cable_found:
        print("\n❌ VB-Cable device not found!")
        print("Please install VB-Audio Virtual Cable and set it as your default audio output")
        return False
    
    print("\n✅ VB-Cable device found")
    return True

def test_audio_recording():
    """Test audio recording functionality"""
    print("\n=== AUDIO RECORDING TEST ===")
    
    try:
        # Try to record 3 seconds of audio
        print("Recording 3 seconds of audio...")
        audio = sd.rec(int(3 * 16000), samplerate=16000, channels=1, dtype='float32')
        sd.wait()
        
        # Check if audio has any content
        audio_rms = np.sqrt(np.mean(audio**2))
        print(f"Audio RMS level: {audio_rms:.6f}")
        
        if audio_rms < 0.001:
            print("❌ Audio recording is very quiet or silent")
            print("This suggests VB-Cable is not capturing system audio properly")
            return False
        else:
            print("✅ Audio recording appears to be working")
            return True
            
    except Exception as e:
        print(f"❌ Audio recording failed: {e}")
        return False

def test_whisper_transcription():
    """Test Whisper transcription"""
    print("\n=== WHISPER TRANSCRIPTION TEST ===")
    
    try:
        # Create a simple test audio (silence)
        test_audio = np.zeros(16000 * 3)  # 3 seconds of silence
        
        # Save to temp file
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=True) as tmpfile:
            sf.write(tmpfile.name, test_audio, 16000)
            
            # Test Whisper
            print("Loading Whisper model...")
            model = whisper.load_model('base')
            
            print("Transcribing test audio...")
            result = model.transcribe(tmpfile.name)
            
            print(f"✅ Whisper transcription working: '{result['text']}'")
            return True
            
    except Exception as e:
        print(f"❌ Whisper transcription failed: {e}")
        return False

def check_transcript_file():
    """Check transcript file status"""
    print("\n=== TRANSCRIPT FILE CHECK ===")
    
    transcript_path = "transcript.txt"
    
    if os.path.exists(transcript_path):
        size = os.path.getsize(transcript_path)
        print(f"Transcript file exists, size: {size} bytes")
        
        if size > 0:
            with open(transcript_path, 'r', encoding='utf-8') as f:
                content = f.read()
                print(f"Content preview: {content[:100]}...")
        else:
            print("❌ Transcript file is empty")
    else:
        print("❌ Transcript file does not exist")

def check_meeting_scripts():
    """Check if meeting join scripts exist"""
    print("\n=== MEETING SCRIPTS CHECK ===")
    
    scripts = ['meeting_transcriber.py', 'zoom_auto_join.py', 'teams_auto_join.py']
    
    for script in scripts:
        if os.path.exists(script):
            print(f"✅ {script} exists")
        else:
            print(f"❌ {script} missing")

def main():
    print("🔍 MEETING CONTENT CAPTURE DIAGNOSTIC")
    print("=" * 50)
    
    # Run all diagnostics
    audio_devices_ok = check_audio_devices()
    audio_recording_ok = test_audio_recording()
    whisper_ok = test_whisper_transcription()
    check_transcript_file()
    check_meeting_scripts()
    
    print("\n" + "=" * 50)
    print("📋 DIAGNOSTIC SUMMARY")
    print("=" * 50)
    
    if not audio_devices_ok:
        print("❌ MAIN ISSUE: VB-Cable audio device not found")
        print("   SOLUTION: Install VB-Audio Virtual Cable and configure it")
    elif not audio_recording_ok:
        print("❌ MAIN ISSUE: Audio recording is not capturing sound")
        print("   SOLUTION: Check VB-Cable configuration and system audio routing")
    elif not whisper_ok:
        print("❌ MAIN ISSUE: Whisper transcription is not working")
        print("   SOLUTION: Check Whisper installation and dependencies")
    else:
        print("✅ All core components appear to be working")
        print("   The issue might be in the meeting join process or timing")
    
    print("\n💡 TROUBLESHOOTING TIPS:")
    print("1. Make sure VB-Audio Virtual Cable is installed and set as default audio output")
    print("2. Check that system audio is being routed through VB-Cable")
    print("3. Verify meeting join scripts are working properly")
    print("4. Check if the meeting platform requires authentication")

if __name__ == "__main__":
    main() 