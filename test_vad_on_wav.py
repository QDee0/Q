import os
import wave
import numpy as np
import onnxruntime as ort

def main():
    print("=== TEST VAD ON EXPORTED WAV ===")
    
    base_dir = os.path.dirname(os.path.abspath(__file__))
    wav_path = os.path.join(base_dir, "debug_ch0.wav")
    
    if not os.path.exists(wav_path):
        print(f"WAV file not found: {wav_path}")
        return
        
    # Read WAV file
    with wave.open(wav_path, "rb") as wf:
        n_channels = wf.getnchannels()
        sampwidth = wf.getsampwidth()
        framerate = wf.getframerate()
        n_frames = wf.getnframes()
        raw_bytes = wf.readframes(n_frames)
        
    print(f"WAV Properties:")
    print(f"  Channels: {n_channels}")
    print(f"  Sample width: {sampwidth} bytes ({sampwidth*8} bits)")
    print(f"  Frame rate (samplerate): {framerate} Hz")
    print(f"  Frames count: {n_frames}")
    
    # Convert bytes to numpy int16 array
    samples_int16 = np.frombuffer(raw_bytes, dtype=np.int16)
    print(f"Parsed samples count: {len(samples_int16)}")
    
    # Normalize to [-1.0, 1.0]
    samples_float = samples_int16.astype(np.float32) / 32768.0
    print(f"Range: {np.min(samples_float):.4f} to {np.max(samples_float):.4f}")
    
    # Load ONNX model
    model_path = os.path.join(base_dir, "models", "silero_vad.onnx")
    session = ort.InferenceSession(model_path)
    
    chunk_size = 512
    sr = np.array(16000, dtype=np.int64)
    state = np.zeros((2, 1, 128), dtype=np.float32)
    
    total_chunks = len(samples_float) // chunk_size
    speech_chunks = 0
    probs = []
    
    for i in range(total_chunks):
        chunk = samples_float[i*chunk_size : (i+1)*chunk_size]
        inputs = {
            "input": np.expand_dims(chunk, axis=0),
            "state": state,
            "sr": sr
        }
        out, new_state = session.run(None, inputs)
        state = new_state
        prob = float(out[0][0])
        probs.append(prob)
        if prob >= 0.4:
            speech_chunks += 1
            
    print(f"\nVAD Results:")
    print(f"  Processed {total_chunks} chunks.")
    print(f"  Max VAD probability: {max(probs):.2%}")
    print(f"  Speech chunks count (>= 40%): {speech_chunks} ({speech_chunks/total_chunks:.2%})")

if __name__ == "__main__":
    main()
