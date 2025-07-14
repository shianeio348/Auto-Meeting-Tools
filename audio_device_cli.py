import argparse
from audio_device_utils import list_sound_devices, set_default_input_device

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Audio Device Utility using nircmd")
    parser.add_argument('--nircmd', type=str, default='nircmd.exe', help='Path to nircmd.exe')
    parser.add_argument('--list', action='store_true', help='List all sound devices')
    parser.add_argument('--set', type=str, help='Set the default input device by name')
    args = parser.parse_args()

    if args.list:
        list_sound_devices(nircmd_path=args.nircmd)
    elif args.set:
        set_default_input_device(args.set, nircmd_path=args.nircmd)
    else:
        parser.print_help() 