import sys
import os
sys.path.insert(0, os.getcwd())

from audio_manager import set_device_volume, get_audio_device_by_keyword

print("Searching for 'медіа' device...")
device = get_audio_device_by_keyword("медіа")
if device:
    print(f"Found device: FriendlyName='{device.FriendlyName}' ID='{device.id}'")
else:
    print("Device not found for 'медіа'")

print("\nSetting volume of 'медіа' to 10%...")
success, msg = set_device_volume("медіа", 10)
print(f"Result: success={success}, msg='{msg}'")

print("\nSearching for 'гра' device...")
device_game = get_audio_device_by_keyword("гра")
if device_game:
    print(f"Found device: FriendlyName='{device_game.FriendlyName}' ID='{device_game.id}'")
else:
    print("Device not found for 'гра'")

print("\nSetting volume of 'гра' to 20%...")
success, msg = set_device_volume("гра", 20)
print(f"Result: success={success}, msg='{msg}'")
