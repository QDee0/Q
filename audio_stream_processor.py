import sounddevice as sd
import numpy as np
import collections
import threading
import time
from vad_detector import VADDetector

class AudioStreamProcessor:
    def __init__(self, input_device=None, sample_rate=16000, speech_threshold=0.5, silence_timeout=0.8, rolling_seconds=45):
        self.sample_rate = sample_rate
        self.speech_threshold = speech_threshold
        self.silence_timeout = silence_timeout  # Seconds of silence to finalize speech
        self.rolling_seconds = rolling_seconds
        self.input_device = input_device
        self.device_sample_rate = 16000
        self.mic_gain = 1.0
        self.resample_indices = None
        self.resample_xp = None
        
        # VAD detector
        self.vad = VADDetector()
        
        # Audio buffers
        self.rolling_buffer = collections.deque(maxlen=int(sample_rate * rolling_seconds))
        self.speech_buffer = []
        
        # State
        self.is_speaking = False
        self.silence_samples = 0
        self.silence_limit = int(sample_rate * silence_timeout)
        self.stream = None
        self.lock = threading.Lock()
        
        # Raw dictation recording
        self.raw_recording = False
        self.raw_buffer = []
        
        # Callbacks
        self.on_speech_start_callback = None  # Called on speech onset (useful for Barge-in)
        self.on_speech_final_callback = None  # Called with full audio bytes of speech
        
        # For checking if TTS is currently playing
        self.is_tts_playing_func = lambda: False
        
        # Thread safety control
        self.running = False


    def start(self):
        with self.lock:
            if self.running:
                return
            self.running = True
            self.is_speaking = False
            self.silence_samples = 0
            self.speech_buffer = []
            self.vad.reset_state()
            
            # Query device info to get default sample rate
            try:
                if self.input_device is None:
                    dev_info = sd.query_devices(kind='input')
                else:
                    dev_info = sd.query_devices(self.input_device, 'input')
                self.device_sample_rate = int(dev_info.get('default_samplerate', 16000))
            except Exception as e:
                print(f"[-] Error querying device sample rate: {e}. Defaulting to 16000")
                self.device_sample_rate = 16000
                
            if self.device_sample_rate != 16000:
                # Calculate block size to get exactly ~512 samples resampled to 16000Hz
                self.chunk_size = int(512 * self.device_sample_rate / 16000)
                print(f"[+] Audio stream will use native rate {self.device_sample_rate}Hz with blocksize {self.chunk_size}")
            else:
                self.chunk_size = 512
            
            try:
                self.stream = sd.InputStream(
                    device=self.input_device,
                    channels=1,
                    samplerate=self.device_sample_rate,
                    blocksize=self.chunk_size,
                    dtype='float32',
                    callback=self._audio_callback
                )
                self.stream.start()
                print(f"[+] Audio stream started on device {self.input_device or 'default'}")
            except Exception as e:
                self.running = False
                print(f"[-] Error starting audio stream: {e}")
                raise e

    def stop(self):
        with self.lock:
            if not self.running:
                return
            self.running = False
            if self.stream:
                try:
                    self.stream.stop()
                    self.stream.close()
                except Exception as e:
                    print(f"[-] Error stopping stream: {e}")
                self.stream = None
            print("[+] Audio stream stopped")

    def reset(self):
        """Reset VAD detector and clear speech buffers."""
        with self.lock:
            self.is_speaking = False
            self.silence_samples = 0
            self.speech_buffer = []
            self.vad.reset_state()
            print("[Аудіо] Стан VAD та буфери прослуховування скинуто.")

    def set_device(self, device_index_or_name):
        """Change input device at runtime."""
        was_running = self.running
        if was_running:
            self.stop()
        self.input_device = device_index_or_name
        if was_running:
            self.start()

    def get_rolling_audio(self):
        """Get the accumulated rolling audio as a float32 numpy array."""
        with self.lock:
            return np.array(self.rolling_buffer, dtype=np.float32)

    def clear_rolling_audio(self):
        with self.lock:
            self.rolling_buffer.clear()

    def _audio_callback(self, indata, frames, time_info, status):
        if status:
            pass # print(f"Audio stream status: {status}")
            
        # indata is shape (chunk_size, 1), we flatten it
        audio_frame = indata[:, 0].copy()
        
        # Resample to 16000Hz if the stream is running at a different rate
        if self.device_sample_rate != 16000:
            if self.resample_indices is None or len(self.resample_xp) != len(audio_frame):
                self.resample_indices = np.linspace(0, len(audio_frame) - 1, 512)
                self.resample_xp = np.arange(len(audio_frame))
            audio_frame = np.interp(
                self.resample_indices,
                self.resample_xp,
                audio_frame
            ).astype(np.float32)
            
        # Apply mic gain and clip
        if self.mic_gain != 1.0:
            audio_frame = audio_frame * self.mic_gain
            audio_frame = np.clip(audio_frame, -1.0, 1.0)
            
        # Check if raw dictation recording is active
        if self.raw_recording:
            with self.lock:
                self.raw_buffer.append(audio_frame)
            return
            
        # 1. Update the rolling buffer (for third person room context)
        with self.lock:
            self.rolling_buffer.extend(audio_frame)
            
        # 2. VAD processing
        try:
            # Measure RMS amplitude to quickly filter out silence before calling VAD model
            rms = np.sqrt(np.mean(audio_frame**2))
            if rms < 0.0015:
                prob = 0.0
            else:
                # Note: we need to reset the VAD state if we were silent for a long time
                prob = self.vad.get_speech_probability(audio_frame, self.sample_rate)
        except Exception as e:
            print(f"VAD error: {e}")
            return
            
        # If speech is detected
        if prob >= self.speech_threshold:
            # Check for Barge-in (user starts speaking while TTS is active)
            if self.is_tts_playing_func():
                if self.on_speech_start_callback:
                    # Trigger barge-in immediately
                    self.on_speech_start_callback()
                    
            if not self.is_speaking:
                self.is_speaking = True
                self.speech_buffer = []
                print("[VAD] Початок мовлення...")
                
            self.speech_buffer.append(audio_frame)
            self.silence_samples = 0
        else:
            if self.is_speaking:
                self.speech_buffer.append(audio_frame)
                self.silence_samples += len(audio_frame)
                
                # If silence duration exceeds the timeout, finalize speech
                if self.silence_samples >= self.silence_limit:
                    self.is_speaking = False
                    self.silence_samples = 0
                    
                    # Finalize audio buffer
                    full_speech = np.concatenate(self.speech_buffer)
                    self.speech_buffer = []
                    self.vad.reset_state()
                    
                    print("[VAD] Кінець мовлення.")
                    
                    # Trigger final callback in worker thread to avoid blocking audio thread
                    if self.on_speech_final_callback:
                        threading.Thread(
                            target=self.on_speech_final_callback, 
                            args=(full_speech,), 
                            daemon=True
                        ).start()

    def start_raw_recording(self):
        """Starts recording raw audio samples bypassing VAD."""
        with self.lock:
            self.raw_buffer = []
            self.raw_recording = True
            print("[Аудіо] Запущено сирий запис для диктування...")

    def stop_raw_recording(self):
        """Stops recording raw audio and returns the concatenated float32 array."""
        with self.lock:
            self.raw_recording = False
            if self.raw_buffer:
                data = np.concatenate(self.raw_buffer)
            else:
                data = np.array([], dtype=np.float32)
            self.raw_buffer = []
            print(f"[Аудіо] Зупинено сирий запис. Записано {len(data)/self.sample_rate:.1f} сек.")
            return data
