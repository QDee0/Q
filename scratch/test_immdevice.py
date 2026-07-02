from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
from ctypes import cast, POINTER
from comtypes import CLSCTX_ALL
import comtypes

# We want to enumerate COM MMDevice objects
# The standard Core Audio Enumerator in pycaw is:
from pycaw.pycaw import MMDeviceEnumerator

print("Enumerating via MMDeviceEnumerator:")
try:
    # CoInitialize if needed (comtypes usually handles it, but let's be safe)
    comtypes.CoInitialize()
    
    # Create enumerator
    device_enumerator = comtypes.client.CreateObject(
        "{BCDE0395-E52F-467C-8E3D-C4579291692E}",
        interface=comtypes.gen.MMDeviceAPILib.IMMDeviceEnumerator
    )
    
    # Enumerate audio render devices (eRender = 0, eCapture = 1, eAll = 2)
    # state: DEVICE_STATE_ACTIVE = 1
    devices_collection = device_enumerator.EnumAudioEndpoints(0, 1)
    count = devices_collection.GetCount()
    print(f"Active Render endpoints count: {count}")
    
    for i in range(count):
        dev = devices_collection.Item(i)
        
        # Get properties
        props = dev.OpenPropertyStore(0)
        # PKEY_Device_FriendlyName = {a45c254e-df1c-4efd-8020-67d146a850e0}, 14
        # We can use pycaw helpers or just query interface
        # Wait, dev has dev.GetId()
        dev_id = dev.GetId()
        
        # Friendly name can be queried via OpenPropertyStore
        # Or let's see if we can use dev.GetId() to find the match from GetAllDevices()
        print(f"Device {i}: ID='{dev_id}'")
        
        # Let's test if we can activate IAudioEndpointVolume
        try:
            interface = dev.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            volume = cast(interface, POINTER(IAudioEndpointVolume))
            vol = volume.GetMasterVolumeLevelScalar()
            print(f"  Activated successfully! Current volume scalar: {vol:.2f}")
        except Exception as e:
            print(f"  Failed to activate: {e}")
            
except Exception as e:
    print(f"Error: {e}")
