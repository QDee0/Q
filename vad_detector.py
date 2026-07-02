import os
import numpy as np
import onnxruntime as ort

class VADDetector:
    def __init__(self, model_path=None):
        if model_path is None:
            # Default location
            base_dir = os.path.dirname(os.path.abspath(__file__))
            model_path = os.path.join(base_dir, "models", "silero_vad.onnx")
        
        if not os.path.exists(model_path):
            raise FileNotFoundError(f"Silero VAD ONNX model not found at {model_path}")
        
        # Disable excessive logging from ONNX Runtime and restrict threads
        opts = ort.SessionOptions()
        opts.log_severity_level = 3
        opts.intra_op_num_threads = 1
        opts.inter_op_num_threads = 1
        
        # Load the ONNX model
        self.session = ort.InferenceSession(model_path, sess_options=opts, providers=['CPUExecutionProvider'])
        self.reset_state()

    def reset_state(self):
        """Reset the recurrent state of the VAD model."""
        self._state = np.zeros((2, 1, 128), dtype=np.float32)
        self._context = np.zeros((1, 0), dtype=np.float32)

    def get_speech_probability(self, audio_chunk, sample_rate=16000):
        """
        Calculate speech probability for a given float32 audio chunk.
        
        Args:
            audio_chunk (np.ndarray): numpy array of float32 values, normalized to [-1.0, 1.0].
                                      Supported chunk sizes (at 16kHz): 512, 1024, 1536.
            sample_rate (int): Sample rate of the audio chunk. Supported: 8000, 16000.
            
        Returns:
            float: Speech probability (0.0 to 1.0).
        """
        # Ensure 2D shape [1, chunk_size]
        if audio_chunk.ndim == 1:
            audio_chunk = np.expand_dims(audio_chunk, axis=0)
        elif audio_chunk.ndim == 2 and audio_chunk.shape[0] != 1:
            audio_chunk = audio_chunk.T
            
        context_size = 64 if sample_rate == 16000 else 32
        
        if self._context.shape[1] != context_size:
            self._context = np.zeros((1, context_size), dtype=np.float32)
            
        audio_with_context = np.concatenate([self._context, audio_chunk], axis=1)
        
        inputs = {
            "input": audio_with_context.astype(np.float32),
            "state": self._state,
            "sr": np.array(sample_rate, dtype=np.int64)
        }
        
        # Run inference
        out, new_state = self.session.run(None, inputs)
        
        # Update recurrent state
        self._state = new_state
        
        # Update context with the last context_size samples of audio_chunk
        self._context = audio_chunk[:, -context_size:].copy()
        
        # Return probability (value is in first element of out)
        return float(out[0][0])
