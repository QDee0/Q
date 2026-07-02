import time
import sys
import os
sys.path.insert(0, os.getcwd())

# We want to measure the time it takes to import various modules
modules_to_measure = [
    "customtkinter",
    "PIL",
    "pystray",
    "speech_recognition",
    "keyboard",
    "pygame",
    "numpy",
    "faster_whisper",
    "torch",
    "duckduckgo_search",
    "google.generativeai", # if imported
    "openai", # if imported
]

print("Measuring raw import times of individual packages:")
for mod in modules_to_measure:
    t0 = time.perf_counter()
    try:
        __import__(mod)
        t1 = time.perf_counter()
        print(f"  {mod}: {(t1-t0)*1000:.1f} ms")
    except ImportError:
        print(f"  {mod}: Not installed / not found")

print("\nMeasuring import time of project files:")
project_files = [
    "app_config",
    "shortcuts_manager",
    "memory_manager",
    "rag_manager",
    "audio_stream_processor",
    "tts_engine",
    "ai_agent",
    "main",
    "gui"
]

for mod in project_files:
    # Remove from sys.modules if already imported to force reload/measure
    if mod in sys.modules:
        del sys.modules[mod]
    t0 = time.perf_counter()
    try:
        __import__(mod)
        t1 = time.perf_counter()
        print(f"  {mod}: {(t1-t0)*1000:.1f} ms")
    except Exception as e:
        print(f"  {mod}: Error: {e}")
