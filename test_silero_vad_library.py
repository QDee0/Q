import os
import wave
import numpy as np

def main():
    print("=== TEST SILERO VAD LIBRARY ===")
    
    try:
        from silero_vad import load_silero_vad, read_audio, get_speech_timestamps
        print("Successfully imported silero_vad!")
    except Exception as e:
        print(f"Failed to import silero_vad: {e}")
        return
        
    base_dir = os.path.dirname(os.path.abspath(__file__))
    wav_path = os.path.join(base_dir, "debug_ch0.wav")
    
    if not os.path.exists(wav_path):
        print(f"WAV file not found: {wav_path}")
        return
        
    try:
        model = load_silero_vad(onnx=True)
        print("Loaded silero VAD ONNX model using official wrapper.")
        
        # read_audio returns a torch tensor
        import torch
        # Read WAV directly
        wav = read_audio(wav_path, sampling_rate=16000)
        print(f"Wav tensor shape: {wav.shape}")
        
        timestamps = get_speech_timestamps(wav, model, sampling_rate=16000, threshold=0.4)
        print("Speech Timestamps:")
        print(timestamps)
        
    except Exception as e:
        print(f"Error during library usage: {e}")

if __name__ == "__main__":
    main()
