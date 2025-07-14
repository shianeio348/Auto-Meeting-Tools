from audio_device_utils import list_sound_devices

devices = list_sound_devices()
for idx, dev in enumerate(devices):
    print(f"{idx}: {dev['name']}")