import sys
import os
import time

# Add parent directory to path to import audio_manager
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from audio_manager import set_default_device
from pycaw.pycaw import AudioUtilities

def get_current_default(data_flow):
    device_enumerator = AudioUtilities.GetDeviceEnumerator()
    try:
        default_imm = device_enumerator.GetDefaultAudioEndpoint(data_flow, 1) # eMultimedia
        curr_id = default_imm.GetId()
        
        # Look up in all devices to get friendly name
        devices = AudioUtilities.GetAllDevices()
        for d in devices:
            if d.id == curr_id:
                return d.FriendlyName, curr_id
        return "Unknown", curr_id
    except Exception as e:
        print(f"Failed to get default endpoint: {e}")
        return None, None

def test_integration():
    print("=== INTEGRATION TEST ===")
    
    # 1. INPUT (Microphone) Cycling
    print("\n--- Testing INPUT (microphone) cycling ---")
    orig_name, orig_id = get_current_default(1)
    print(f"Original Default Input: {orig_name} (ID: {orig_id})")
    
    success, msg = set_default_device("мікрофон на інший")
    print(f"Call Result: {success}, Message: {msg}")
    
    time.sleep(1.0)
    new_name, new_id = get_current_default(1)
    print(f"New Default Input: {new_name} (ID: {new_id})")
    
    # 2. OUTPUT (Playback) Cycling
    print("\n--- Testing OUTPUT (playback) cycling ---")
    orig_out_name, orig_out_id = get_current_default(0)
    print(f"Original Default Output: {orig_out_name} (ID: {orig_out_id})")
    
    success_out, msg_out = set_default_device("динамік на інший")
    print(f"Call Result: {success_out}, Message: {msg_out}")
    
    time.sleep(1.0)
    new_out_name, new_out_id = get_current_default(0)
    print(f"New Default Output: {new_out_name} (ID: {new_out_id})")
    
    print("\n=== Integration Test Finished ===")

if __name__ == "__main__":
    test_integration()
