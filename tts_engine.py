import os
import pygame
import uuid
import asyncio
import edge_tts
import re
import queue
import threading
import time
from app_config import load_config

# VOICE configuration
VOICE = "uk-UA-OstapNeural"

# Globals for thread control
stop_flag = False
playback_queue = queue.Queue()
playback_active = False
threads_lock = threading.Lock()

# Initialize audio system lazily
def init_mixer():
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init()
    except Exception as e:
        print(f"Помилка ініціалізації аудіо: {e}")

def clean_text_for_tts(text):
    """Preprocess text to remove Markdown markup, code blocks and format raw URLs for speech."""
    if not text:
        return ""
    # 1. Replace code blocks with "блок коду"
    text = re.sub(r'```[\s\S]*?```', 'блок коду', text)
    # 2. Convert markdown links [anchor](url) to "anchor"
    text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)
    # 3. Replace raw URL addresses with "посилання"
    text = re.sub(r'https?://[^\s]+', 'посилання', text)
    # 4. Remove asterisks, hashtags, underscores, backticks, and angle brackets
    text = re.sub(r'[*#_`~>]', '', text)
    # 5. Clean up redundant whitespaces
    text = re.sub(r'\s+', ' ', text).strip()
    return text

def split_into_sentences(text):
    """Split text into sentences for streaming playback."""
    # Split by sentence-ending punctuation followed by space or newline
    parts = re.split(r'(?<=[.!?;\n])\s+', text.strip())
    return [p.strip() for p in parts if p.strip()]

async def async_speak_sentence(text):
    """Synthesize a single sentence and return the temp filename."""
    filename = f"temp_voice_sent_{uuid.uuid4().hex}.mp3"
    communicate = edge_tts.Communicate(text, VOICE)
    await communicate.save(filename)
    return filename

def stop_tts():
    """Immediately stops playback and clears the queue."""
    with threads_lock:
        stop_tts_locked()

def stop_tts_locked():
    global stop_flag, playback_queue
    stop_flag = True
    
    # Clear the queue
    while not playback_queue.empty():
        try:
            filename = playback_queue.get_nowait()
            if os.path.exists(filename):
                os.remove(filename)
        except:
            pass
            
    # Stop active pygame voice channel
    try:
        if pygame.mixer.get_init():
            voice_channel = pygame.mixer.Channel(1)
            if voice_channel.get_busy():
                voice_channel.stop()
        
        # Unduck music volume
        from media_player import media_player_instance
        media_player_instance.unduck_volume()
    except Exception as e:
        print(f"Error stopping voice channel: {e}")

def play_audio_file(filename):
    """Load and play a single audio file via pygame Sound Channel, waiting for completion."""
    global stop_flag
    try:
        init_mixer()
        config = load_config()
        volume = float(config.get("voice_volume", 1.0))
        
        voice_channel = pygame.mixer.Channel(1)
        sound = pygame.mixer.Sound(filename)
        voice_channel.set_volume(volume)
        
        # Duck music volume if playing
        from media_player import media_player_instance
        media_player_instance.duck_volume()
        
        voice_channel.play(sound)
        
        # Poll until playback finishes or stop_flag is set
        while voice_channel.get_busy() and not stop_flag:
            pygame.time.Clock().tick(10)
            
        voice_channel.stop()
        
        # Unduck music volume
        media_player_instance.unduck_volume()
    except Exception as e:
        print(f"Error playing voice Sound: {e}")
    finally:
        # Cleanup file
        if os.path.exists(filename):
            try:
                os.remove(filename)
            except:
                pass

def generator_worker(sentences):
    """Background thread that synthesizes sentences one by one."""
    global stop_flag, playback_queue
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    for sentence in sentences:
        if stop_flag:
            break
            
        try:
            # Synthesize sentence
            filename = loop.run_until_complete(async_speak_sentence(sentence))
            playback_queue.put(filename)
        except Exception as e:
            print(f"Error synthesizing sentence: {e}")
            
    loop.close()

def player_worker(gen_thread):
    """Background thread that plays audio files from the queue."""
    global stop_flag, playback_queue, playback_active
    
    playback_active = True
    while not stop_flag:
        try:
            # Wait for 0.5s for new audio files
            filename = playback_queue.get(timeout=0.5)
            play_audio_file(filename)
            playback_queue.task_done()
        except queue.Empty:
            # If the generator thread has finished and the queue is empty, we exit
            if not gen_thread.is_alive() and playback_queue.empty():
                break
            if stop_flag:
                break
            continue
            
    playback_active = False

def speak(text, lang='uk'):
    """Synthesizes and plays text asynchronously sentence-by-sentence."""
    global stop_flag, playback_queue
    with threads_lock:
        init_mixer()
        
        # 1. Stop any active speaking (internal locked call)
        stop_tts_locked()
        time.sleep(0.1)  # Allow time for threads to shut down and clean up
        
        # 2. Reset stop flag
        stop_flag = False
        
        # 3. Clean queue
        while not playback_queue.empty():
            try: playback_queue.get_nowait()
            except: pass
            
        cleaned_text = clean_text_for_tts(text)
        sentences = split_into_sentences(cleaned_text)
        if not sentences:
            return
            
        print(f"К'ю каже: {text}")
        
        # 4. Start generator and player threads
        t_gen = threading.Thread(target=generator_worker, args=(sentences,), daemon=True)
        t_play = threading.Thread(target=player_worker, args=(t_gen,), daemon=True)
        
        t_gen.start()
        t_play.start()
