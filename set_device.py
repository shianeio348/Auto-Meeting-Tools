from audio_device_utils import set_default_input_device

device_name = "Stereo Mix (Realtek HD Audio Stereo input)"  # Use the exact name from your list
success = set_default_input_device(device_name)
if success:
    print(f"Successfully set input device to: {device_name}")
else:
    print(f"Could not find device: {device_name}")