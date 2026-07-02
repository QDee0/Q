from pycaw.pycaw import AudioUtilities
import warnings

print("Listing all audio devices found by pycaw:")
try:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        devices = AudioUtilities.GetAllDevices()
        for i, d in enumerate(devices):
            print(f"{i}: Name='{d.FriendlyName}' ID='{d.id}' State='{d.state}'")
except Exception as e:
    print(f"Error listing devices: {e}")
