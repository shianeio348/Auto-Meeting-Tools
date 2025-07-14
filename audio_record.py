import sounddevice as sd
import numpy as np
import time
from typing import cast, Dict, Any, List
import os

# Ensure the recordings directory exists
os.makedirs('recordings', exist_ok=True)

# Ensure recordings/meeting.wav exists (create empty file if not)
recording_path = 'recordings/meeting.wav'
if not os.path.exists(recording_path):
    with open(recording_path, 'wb') as f:
        pass  # Create an empty file

def record_vbcable_audio(duration=5, samplerate=16000, device_name='VB-Audio Virtual Cable'):
    """
    Records system audio from the specified VB-Cable input device for a given duration and sample rate.
    Returns:
        np.ndarray: Recorded audio data as a NumPy array (float32).
    """
    devices: List[Dict[str, Any]] = list(sd.query_devices())
    device_index = None
    
    # Try to find VB-Cable device
    for idx, device in enumerate(devices):
        device_dict = cast(Dict[str, Any], device)
        if device_name.lower() in device_dict['name'].lower() and device_dict['max_input_channels'] > 0:
            device_index = idx
            break
    
    if device_index is not None and isinstance(device_index, int):
        device_dict = cast(Dict[str, Any], devices[device_index])
        print(f"Recording from device: {device_dict['name']}")
        audio = sd.rec(int(duration * samplerate), samplerate=samplerate, channels=1, dtype='float32', device=device_index)
        sd.wait()
        # Check if audio has content
        audio_rms = np.sqrt(np.mean(audio**2))
        if audio_rms < 0.001:
            print(f"Warning: Audio from VB-Cable is very quiet (RMS: {audio_rms:.6f})")
            print("Trying fallback audio devices...")
            return record_audio_fallback(duration, samplerate)
        return np.squeeze(audio)
    else:
        print(f"VB-Cable device '{device_name}' not found. Trying fallback devices...")
        return record_audio_fallback(duration, samplerate)

def record_audio_fallback(duration=5, samplerate=16000):
    """
    Fallback audio recording that tries different devices
    """
    devices: List[Dict[str, Any]] = list(sd.query_devices())
    
    # Try different device types in order of preference
    device_candidates = []
    
    # 1. Try any VB-Cable related device
    for idx, device in enumerate(devices):
        device_dict = cast(Dict[str, Any], device)
        name = device_dict['name'].lower()
        if ('vb-audio' in name or 'virtual cable' in name or 'cable' in name) and device_dict['max_input_channels'] > 0:
            device_candidates.append((idx, device_dict, "VB-Cable"))
    
    # 2. Try Stereo Mix
    for idx, device in enumerate(devices):
        device_dict = cast(Dict[str, Any], device)
        name = device_dict['name'].lower()
        if 'stereo mix' in name and device_dict['max_input_channels'] > 0:
            device_candidates.append((idx, device_dict, "Stereo Mix"))
    
    # 3. Try default input device
    default_idx = sd.default.device[0]
    if default_idx is not None and isinstance(default_idx, int) and default_idx < len(devices):
        device_candidates.append((default_idx, cast(Dict[str, Any], devices[default_idx]), "Default"))
    
    # 4. Try any input device
    for idx, device in enumerate(devices):
        device_dict = cast(Dict[str, Any], device)
        if device_dict['max_input_channels'] > 0 and idx not in [c[0] for c in device_candidates]:
            device_candidates.append((idx, device_dict, "Generic"))
    
    # Test each candidate
    for idx, device_dict, device_type in device_candidates:
        try:
            print(f"Testing {device_type} device: {device_dict['name']} (index {idx})")
            audio = sd.rec(int(duration * samplerate), samplerate=samplerate, channels=1, dtype='float32', device=idx)
            sd.wait()
            
            # Check audio level
            audio_rms = np.sqrt(np.mean(audio**2))
            print(f"  Audio RMS level: {audio_rms:.6f}")
            
            if audio_rms > 0.001:
                print(f"✅ Using {device_type} device: {device_dict['name']}")
                return np.squeeze(audio)
            else:
                print(f"  ❌ {device_type} device is too quiet")
                
        except Exception as e:
            print(f"  ❌ Error with {device_type} device: {e}")
            continue
    
    print("❌ No suitable audio device found!")
    print("Please check your audio configuration:")
    print("1. Make sure VB-Audio Virtual Cable is installed")
    print("2. Set 'CABLE Input' as your default audio output")
    print("3. Enable 'Stereo Mix' in Windows sound settings")
    
    # Return silence as fallback
    return np.zeros(int(duration * samplerate), dtype=np.float32)

def test_audio_devices():
    """
    Test all available audio devices and show their levels
    """
    print("=== AUDIO DEVICE TESTING ===")
    devices: List[Dict[str, Any]] = list(sd.query_devices())
    
    for idx, device in enumerate(devices):
        device_dict = cast(Dict[str, Any], device)
        if device_dict['max_input_channels'] > 0:
            try:
                print(f"\nTesting device {idx}: {device_dict['name']}")
                audio = sd.rec(int(3 * 16000), samplerate=16000, channels=1, dtype='float32', device=idx)
                sd.wait()
                
                audio_rms = np.sqrt(np.mean(audio**2))
                audio_peak = np.max(np.abs(audio))
                
                print(f"  RMS: {audio_rms:.6f}, Peak: {audio_peak:.6f}")
                
                if audio_rms > 0.001:
                    print(f"  ✅ Good audio level")
                else:
                    print(f"  ❌ Very quiet")
                    
            except Exception as e:
                print(f"  ❌ Error: {e}")

# Example usage:
# audio_data = record_vbcable_audio()
# print(audio_data.shape)
# test_audio_devices() 