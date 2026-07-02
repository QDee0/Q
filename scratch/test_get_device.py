from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
from ctypes import cast, POINTER
from comtypes import CLSCTX_ALL
import comtypes
import comtypes.client

# 1. Find device via GetAllDevices
print("Searching for 'медіа'...")
keyword = "медіа"
synonyms = {"медіа": "media"}
search_term = synonyms.get(keyword, keyword)

target_device = None
devices = AudioUtilities.GetAllDevices()
for d in devices:
    if d.FriendlyName and "sonar" in d.FriendlyName.lower() and search_term in d.FriendlyName.lower():
        target_device = d
        break

if not target_device:
    print("Device not found")
    sys.exit(1)

print(f"Found pycaw device wrapper: FriendlyName='{target_device.FriendlyName}' ID='{target_device.id}'")

# 2. Get actual IMMDevice from ID
print("Creating IMMDeviceEnumerator via GetDeviceEnumerator...")
try:
    device_enumerator = AudioUtilities.GetDeviceEnumerator()
    
    print(f"Retrieving direct IMMDevice for ID...")
    imm_device = device_enumerator.GetDevice(target_device.id)
    print("Successfully retrieved IMMDevice COM object!")
    
    print("Activating IAudioEndpointVolume...")
    interface = imm_device.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    volume = cast(interface, POINTER(IAudioEndpointVolume))
    
    current_vol = volume.GetMasterVolumeLevelScalar()
    print(f"Success! Current volume: {current_vol*100:.1f}%")
    
    # Let's try setting it to 10%
    print("Setting volume to 10%...")
    volume.SetMasterVolumeLevelScalar(0.10, None)
    print("Set successfully! Checking new volume...")
    new_vol = volume.GetMasterVolumeLevelScalar()
    print(f"New volume: {new_vol*100:.1f}%")
    
except Exception as e:
    print(f"Error: {e}")
