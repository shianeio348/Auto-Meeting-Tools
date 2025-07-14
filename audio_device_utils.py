#!/usr/bin/env python3
"""
Audio device utilities for better device detection and configuration
"""

import sounddevice as sd
import numpy as np
import subprocess
import platform
import os
from typing import Dict, Any, Optional, Tuple, List, cast

def list_sound_devices():
    """Return a list of available sound devices."""
    return sd.query_devices()

def set_default_input_device(device_name):
    """Set the default input device by name. Returns True if successful, False otherwise."""
    devices = sd.query_devices()
    for idx, dev in enumerate(devices):
        if device_name.lower() in dev['name'].lower():
            sd.default.device = (idx, idx)
            return True
    return False

def list_audio_devices():
    """List all available audio devices with detailed information"""
    devices = sd.query_devices()
    
    print("=== AUDIO DEVICES ===")
    print(f"Default input device: {sd.default.device[0]}")
    print(f"Default output device: {sd.default.device[1]}")
    print()
    
    print("INPUT DEVICES:")
    for idx, device in enumerate(devices):
        device_dict = cast(Dict[str, Any], device)
        if device_dict['max_input_channels'] > 0:
            print(f"  {idx}: {device_dict['name']}")
            print(f"      Channels: {device_dict['max_input_channels']}")
            print(f"      Sample rates: {device_dict['default_samplerate']}")
            print(f"      Host API: {device_dict['hostapi']}")
            print()
    
    print("OUTPUT DEVICES:")
    for idx, device in enumerate(devices):
        device_dict = cast(Dict[str, Any], device)
        if device_dict['max_output_channels'] > 0:
            print(f"  {idx}: {device_dict['name']}")
            print(f"      Channels: {device_dict['max_output_channels']}")
            print(f"      Sample rates: {device_dict['default_samplerate']}")
            print(f"      Host API: {device_dict['hostapi']}")
            print()

def find_vb_cable_device():
    """Find VB-Cable device index"""
    devices = sd.query_devices()
    
    for idx, device in enumerate(devices):
        device_dict = cast(Dict[str, Any], device)
        name = device_dict['name'].lower()
        if ('vb-audio' in name or 
            'virtual cable' in name or 
            'cable input' in name or
            'cable output' in name):
            return idx, device_dict
    
    return None, None

def find_system_audio_devices():
    """Find common system audio devices"""
    devices = sd.query_devices()
    system_devices = []
    
    for idx, device in enumerate(devices):
        device_dict = cast(Dict[str, Any], device)
        name = device_dict['name'].lower()
        if any(keyword in name for keyword in ['speakers', 'headphones', 'monitor', 'realtek', 'intel']):
            system_devices.append((idx, device_dict))
    
    return system_devices

def test_audio_device(device_idx, duration=3):
    """Test recording from a specific audio device"""
    try:
        print(f"Testing device {device_idx} for {duration} seconds...")
        audio = sd.rec(int(duration * 16000), samplerate=16000, channels=1, dtype='float32', device=device_idx)
        sd.wait()
        
        # Calculate audio levels
        rms = np.sqrt(np.mean(audio**2))
        peak = np.max(np.abs(audio))
        
        print(f"  RMS level: {rms:.6f}")
        print(f"  Peak level: {peak:.6f}")
        
        if rms > 0.001:
            print(f"  ✅ Device {device_idx} is capturing audio")
            return True
        else:
            print(f"  ❌ Device {device_idx} is silent")
            return False
            
    except Exception as e:
        print(f"  ❌ Error testing device {device_idx}: {e}")
        return False

def setup_audio_routing():
    """Provide instructions for setting up audio routing"""
    print("=== AUDIO ROUTING SETUP ===")
    
    # Check if we're on Windows
    if platform.system() == "Windows":
        print("Windows detected. Here's how to set up audio routing:")
        print()
        print("1. Install VB-Audio Virtual Cable:")
        print("   - Download from: https://vb-audio.com/Cable/")
        print("   - Install and restart your computer")
        print()
        print("2. Configure Windows Audio Settings:")
        print("   - Right-click speaker icon → Sound settings")
        print("   - Set 'CABLE Input (VB-Audio Virtual Cable)' as default output")
        print("   - This routes all system audio to VB-Cable")
        print()
        print("3. Configure your application:")
        print("   - Set 'CABLE Output (VB-Audio Virtual Cable)' as input device")
        print("   - This captures the audio routed through VB-Cable")
        print()
        print("4. Alternative: Use Windows Stereo Mix")
        print("   - Enable Stereo Mix in Sound settings")
        print("   - Use Stereo Mix as input device instead of VB-Cable")
    else:
        print("For non-Windows systems, consider using:")
        print("- PulseAudio loopback (Linux)")
        print("- BlackHole (macOS)")

def get_best_audio_device():
    """Get the best available audio device for recording"""
    # First try VB-Cable
    vb_idx, vb_device = find_vb_cable_device()
    if vb_idx is not None and vb_device is not None:
        print(f"Found VB-Cable device: {vb_device['name']} (index {vb_idx})")
        if test_audio_device(vb_idx):
            return vb_idx
    
    # Try default input device
    default_idx = sd.default.device[0]
    print(f"Trying default input device (index {default_idx})")
    if test_audio_device(default_idx):
        return default_idx
    
    # Try system audio devices
    system_devices = find_system_audio_devices()
    for idx, device in system_devices:
        print(f"Trying system device: {device['name']} (index {idx})")
        if test_audio_device(idx):
            return idx
    
    return None

def record_audio_fallback(duration=5, samplerate=16000):
    """
    Record audio with fallback to different devices
    """
    # Try to find the best device
    device_idx = get_best_audio_device()
    
    if device_idx is None:
        print("❌ No suitable audio device found!")
        print("Please check your audio configuration")
        return None
    
    try:
        print(f"Recording from device {device_idx}...")
        audio = sd.rec(int(duration * samplerate), samplerate=samplerate, channels=1, dtype='float32', device=device_idx)
        sd.wait()
        return np.squeeze(audio)
    except Exception as e:
        print(f"❌ Recording failed: {e}")
        return None

if __name__ == "__main__":
    print("🔊 AUDIO DEVICE UTILITIES")
    print("=" * 40)
    
    list_audio_devices()
    print()
    
    vb_idx, vb_device = find_vb_cable_device()
    if vb_idx is not None and vb_device is not None:
        print(f"✅ VB-Cable found at index {vb_idx}")
        test_audio_device(vb_idx)
    else:
        print("❌ VB-Cable not found")
        setup_audio_routing()
    
    print()
    print("Testing best available device...")
    best_device = get_best_audio_device()
    if best_device is not None:
        print(f"✅ Best device found: index {best_device}")
    else:
        print("❌ No working audio device found") 