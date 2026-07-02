import os
import re
import threading
import time
import uuid
import pygame
from app_config import load_config

class QMediaPlayer:
    def __init__(self):
        self.library_dir = os.path.abspath("Music/Q_Library")
        os.makedirs(self.library_dir, exist_ok=True)
        self.temp_dir = os.path.abspath("Music/Temp")
        os.makedirs(self.temp_dir, exist_ok=True)
        
        self.playlist = []
        self.current_index = -1
        self.is_playing = False
        self.is_paused = False
        self.current_volume = 0.5
        self.is_ducked = False
        self.temp_files_to_clean = []
        
        # Cleanup temporary files from previous sessions
        self.cleanup_temp_files()

        # Watcher thread for automatic track switching
        self.watcher_thread = threading.Thread(target=self._playlist_watcher, daemon=True)
        self.watcher_thread.start()

    def cleanup_temp_files(self):
        """Removes leftover temporary music files."""
        if os.path.exists(self.temp_dir):
            for file in os.listdir(self.temp_dir):
                try:
                    os.remove(os.path.join(self.temp_dir, file))
                except:
                    pass

    def scan_library(self):
        """Scans the music library for mp3, wav, and ogg files."""
        new_playlist = []
        if os.path.exists(self.library_dir):
            for file in os.listdir(self.library_dir):
                if file.lower().endswith(('.mp3', '.wav', '.ogg')):
                    new_playlist.append(os.path.join(self.library_dir, file))
        new_playlist.sort()
        self.playlist = new_playlist
        print(f"[Медіа-плеєр] Бібліотеку проскановано. Знайдено треків: {len(self.playlist)}")
        return self.playlist

    def play_index(self, index):
        """Plays the song at the specified playlist index."""
        if not self.playlist:
            return False, "Список відтворення порожній."
            
        if index < 0 or index >= len(self.playlist):
            return False, "Неправильний індекс треку."
            
        self.current_index = index
        song_path = self.playlist[self.current_index]
        
        try:
            pygame.mixer.music.load(song_path)
            pygame.mixer.music.set_volume(self.current_volume)
            pygame.mixer.music.play()
            self.is_playing = True
            self.is_paused = False
            
            song_name = os.path.basename(song_path)
            print(f"[Медіа-плеєр] Грає: {song_name}")
            return True, f"Зараз грає: {song_name}"
        except Exception as e:
            print(f"[Медіа-плеєр] Помилка відтворення: {e}")
            return False, f"Помилка відтворення: {e}"

    def play_spotify(self):
        """Launches Spotify if not running, and sends a system-wide play/pause key."""
        try:
            import pyautogui
            import time
            import subprocess
            try:
                output = subprocess.check_output('tasklist', shell=True).decode('utf-8', errors='ignore')
                is_running = "spotify.exe" in output.lower()
            except Exception as te:
                print(f"[Медіа-плеєр] Не вдалося виконати tasklist: {te}")
                is_running = False
                
            if not is_running:
                from ai_agent import resolve_app_path
                resolved_path, friendly_name = resolve_app_path("spotify")
                if resolved_path:
                    os.startfile(resolved_path)
                    time.sleep(2.5)  # Wait for Spotify to initialize
            
            pyautogui.press('playpause')
            return True, "Музику в Spotify знято з паузи."
        except Exception as e:
            print(f"[Медіа-плеєр] Помилка відтворення Spotify: {e}")
            return False, f"Не вдалося керувати Spotify: {e}"

    def play(self, target=None):
        """Starts or resumes playback."""
        if target == "spotify" or (target and "spotify" in str(target).lower()):
            return self.play_spotify()
            
        if not self.playlist:
            self.scan_library()
            if not self.playlist:
                return self.play_spotify()
                
        if self.is_paused:
            pygame.mixer.music.unpause()
            self.is_paused = False
            self.is_playing = True
            return True, "Відтворення відновлено."
            
        if self.current_index == -1:
            self.current_index = 0
            
        return self.play_index(self.current_index)

    def pause(self, target=None):
        """Pauses playback."""
        if target == "spotify" or (target and "spotify" in str(target).lower()):
            try:
                import pyautogui
                pyautogui.press('playpause')
                return True, "Музику в Spotify поставлено на паузу."
            except Exception as e:
                return False, f"Не вдалося поставити Spotify на паузу: {e}"
                
        if self.is_playing and not self.is_paused:
            pygame.mixer.music.pause()
            self.is_paused = True
            return True, "Музику поставлено на паузу."
            
        # Fallback to system playpause if local media isn't playing
        try:
            import pyautogui
            pyautogui.press('playpause')
            return True, "Надіслано команду паузи до системи (Spotify)."
        except Exception as e:
            return False, "Не вдалося поставити музику на паузу."

    def stop(self):
        """Stops playback."""
        pygame.mixer.music.stop()
        self.is_playing = False
        self.is_paused = False
        return True, "Відтворення зупинено."

    def next(self):
        """Plays the next song in the playlist."""
        if not self.playlist:
            try:
                import pyautogui
                pyautogui.press('nexttrack')
                return True, "Надіслано команду наступного треку до системи (Spotify)."
            except Exception as e:
                return False, "Список відтворення порожній."
        next_idx = (self.current_index + 1) % len(self.playlist)
        return self.play_index(next_idx)

    def prev(self):
        """Plays the previous song in the playlist."""
        if not self.playlist:
            try:
                import pyautogui
                pyautogui.press('prevtrack')
                return True, "Надіслано команду попереднього треку до системи (Spotify)."
            except Exception as e:
                return False, "Список відтворення порожній."
        prev_idx = (self.current_index - 1) % len(self.playlist)
        if prev_idx < 0:
            prev_idx = len(self.playlist) - 1
        return self.play_index(prev_idx)

    def set_volume(self, level_percent):
        """Sets the player volume (0 to 100)."""
        level = max(0.0, min(1.0, level_percent / 100.0))
        self.current_volume = level
        if not self.is_ducked:
            pygame.mixer.music.set_volume(self.current_volume)
        return True, f"Гучність плеєра встановлено на {level_percent}%."

    def duck_volume(self):
        """Ducks the volume (e.g. when assistant is speaking)."""
        if self.is_playing and not self.is_ducked:
            pygame.mixer.music.set_volume(self.current_volume * 0.15)
            self.is_ducked = True

    def unduck_volume(self):
        """Restores the volume after ducking."""
        if self.is_playing and self.is_ducked:
            pygame.mixer.music.set_volume(self.current_volume)
            self.is_ducked = False

    def _playlist_watcher(self):
        """Thread worker that automatically advances to next song upon completion."""
        while True:
            time.sleep(1)
            # If we are in active play mode (not paused) but mixer music stopped,
            # it means the song ended.
            if self.is_playing and not self.is_paused:
                if not pygame.mixer.music.get_busy():
                    # Clean temporary downloaded files from YouTube stream
                    if self.temp_files_to_clean:
                        try:
                            pygame.mixer.music.unload()
                        except:
                            pass
                        for temp_file in list(self.temp_files_to_clean):
                            if os.path.exists(temp_file):
                                try:
                                    os.remove(temp_file)
                                    self.temp_files_to_clean.remove(temp_file)
                                    print(f"[Медіа-плеєр] Вилучено тимчасовий файл: {os.path.basename(temp_file)}")
                                except Exception as e:
                                    print(f"[Медіа-плеєр] Не вдалося видалити тимчасовий файл {temp_file}: {e}")
                    self.next()

    def download_and_play(self, query, download_only=False):
        """Downloads audio from YouTube in a background thread and plays it."""
        def _task():
            # Setup static-ffmpeg if installed
            try:
                import static_ffmpeg
                static_ffmpeg.add_paths()
            except Exception as e:
                print(f"[FFmpeg] Не вдалося ініціалізувати static-ffmpeg: {e}")
                
            from tts_engine import speak
            
            clean_query = query.replace("завантаж пісню", "").replace("завантаж", "").replace("увімкни пісню", "").replace("увімкни", "").strip()
            if not clean_query:
                speak("Будь ласка, вкажіть назву пісні.")
                return

            speak(f"Шукаю пісню {clean_query}...")
            
            try:
                import yt_dlp
                
                # Setup output file templates
                if download_only:
                    # Save permanently in library
                    out_tmpl = os.path.join(self.library_dir, '%(title)s.%(ext)s')
                else:
                    # "Stream" to temp directory
                    temp_id = uuid.uuid4().hex
                    out_tmpl = os.path.join(self.temp_dir, f"temp_{temp_id}.%(ext)s")
                
                ydl_opts = {
                    'format': 'bestaudio/best',
                    'outtmpl': out_tmpl,
                    'postprocessors': [{
                        'key': 'FFmpegExtractAudio',
                        'preferredcodec': 'mp3',
                        'preferredquality': '192',
                    }],
                    'quiet': True,
                    'noplaylist': True,
                    'default_search': 'ytsearch',
                }
                
                print(f"[yt-dlp] Запуск пошуку запиту: '{clean_query}'")
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(f"ytsearch:{clean_query}", download=True)
                    if 'entries' in info and len(info['entries']) > 0:
                        entry = info['entries'][0]
                        title = entry.get('title', 'Unknown Title')
                        filename = ydl.prepare_filename(entry)
                        # The postprocessor changes the extension to mp3
                        base_name, _ = os.path.splitext(filename)
                        downloaded_file = f"{base_name}.mp3"
                    else:
                        speak("На жаль, пісню не знайдено на YouTube.")
                        return

                if os.path.exists(downloaded_file):
                    if download_only:
                        # Scan library to find the new file
                        self.scan_library()
                        # Find the index of the newly downloaded file
                        try:
                            new_index = self.playlist.index(downloaded_file)
                            speak(f"Завантажено: {title}. Починаю відтворення.")
                            self.play_index(new_index)
                        except ValueError:
                            # Fallback if not found in list
                            self.playlist.append(downloaded_file)
                            self.play_index(len(self.playlist) - 1)
                    else:
                        # Temporary playback
                        # Stop active music
                        pygame.mixer.music.stop()
                        pygame.mixer.music.load(downloaded_file)
                        pygame.mixer.music.set_volume(self.current_volume)
                        pygame.mixer.music.play()
                        self.is_playing = True
                        self.is_paused = False
                        # Register temporary file for cleanup
                        self.temp_files_to_clean.append(downloaded_file)
                        speak(f"Відтворюю: {title}.")
                        print(f"[Медіа-плеєр] Тимчасове відтворення: {title}")
                else:
                    speak("Помилка під час конвертації аудіо.")
            except Exception as e:
                print(f"[Медіа-плеєр] Помилка завантаження: {e}")
                speak("Сталася помилка під час завантаження музики.")
                
        threading.Thread(target=_task, daemon=True).start()

# Global instance
media_player_instance = QMediaPlayer()
