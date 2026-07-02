import warnings
from ctypes import cast, POINTER
from comtypes import CLSCTX_ALL
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

def get_audio_device_by_keyword(keyword):
    """Шукає пристрій за ключовим словом."""
    keyword = keyword.lower()
    
    # Словник синонімів для Sonar
    synonyms = {
        "гра": "gaming",
        "game": "gaming",
        "чат": "chat",
        "медіа": "media",
        "media": "media",
        "мікрофон": "microphone",
        "mic": "microphone",
        "допоміжний": "aux",
        "aux": "aux"
    }
    
    search_term = synonyms.get(keyword, keyword)
    
    if search_term in ["system_master", "master", "default", "системна", "загальна", "звук", "гучність"]:
        try:
            return AudioUtilities.GetSpeakers()
        except Exception as e:
            print(f"Помилка отримання стандартного пристрою виводу: {e}")
            return None
            
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            devices = AudioUtilities.GetAllDevices()
            
            # Шукаємо точний збіг для Sonar
            for d in devices:
                if d.FriendlyName and "sonar" in d.FriendlyName.lower() and search_term in d.FriendlyName.lower():
                    return d
            
            # Якщо не Sonar, шукаємо будь-який пристрій з цим словом (наприклад "навушники" або "колонки")
            for d in devices:
                if d.FriendlyName and search_term in d.FriendlyName.lower():
                    return d
                    
    except Exception as e:
        print(f"Помилка пошуку аудіопристрою: {e}")
        
    return None

def set_device_volume(keyword, volume_percent):
    """Встановлює гучність пристрою (0-100) у безпечному COM-потоці."""
    import threading
    
    result = [False, ""]
    
    def _worker():
        import comtypes
        try:
            comtypes.CoInitialize()
        except Exception:
            pass
            
        try:
            device = get_audio_device_by_keyword(keyword)
            if not device:
                result[0] = False
                result[1] = f"Пристрій для '{keyword}' не знайдено."
                return
                
            # Отримуємо прямий COM-об'єкт IMMDevice за допомогою ID
            device_enumerator = AudioUtilities.GetDeviceEnumerator()
            imm_device = device_enumerator.GetDevice(device.id)
            
            interface = imm_device.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            volume = cast(interface, POINTER(IAudioEndpointVolume))
            
            vol_scalar = max(0.0, min(1.0, volume_percent / 100.0))
            volume.SetMasterVolumeLevelScalar(vol_scalar, None)
            
            result[0] = True
            result[1] = f"Гучність '{device.FriendlyName}' встановлено на {volume_percent}%."
        except Exception as e:
            result[0] = False
            result[1] = f"Помилка встановлення гучності: {e}"
        finally:
            try:
                comtypes.CoUninitialize()
            except Exception:
                pass
                
    t = threading.Thread(target=_worker)
    t.start()
    t.join()
    return result[0], result[1]

def set_default_device(keyword):
    """Перемикає пристрій за замовчуванням у безпечному COM-потоці."""
    import threading
    
    result = [False, ""]
    
    def _worker():
        import comtypes
        try:
            comtypes.CoInitialize()
        except Exception:
            pass
            
        try:
            nonlocal keyword
            keyword = keyword.lower()
            
            # Визначаємо, чи користувач хоче перемикнути на "інший" пристрій
            is_other = "інш" in keyword or "other" in keyword
            
            # Визначаємо тип пристрою: ввід (мікрофон) чи вивід (динамік)
            is_input = any(w in keyword for w in ["мікрофон", "микрофон", "ввід", "запис", "mic", "input"])
            
            if is_other:
                from pycaw.pycaw import ERole
                # Отримуємо всі пристрої
                devices = AudioUtilities.GetAllDevices()
                
                # Фільтруємо за типом (ввід або вивід) та активним станом
                if is_input:
                    # Вхідні пристрої (eCapture) - ID починається з {0.0.1.
                    active_devices = [d for d in devices if d.state.value == 1 and d.id.startswith("{0.0.1.")]
                    role = [ERole.eConsole, ERole.eMultimedia, ERole.eCommunications]
                else:
                    # Вихідні пристрої (eRender) - ID починається з {0.0.0.
                    active_devices = [d for d in devices if d.state.value == 1 and d.id.startswith("{0.0.0.")]
                    role = [ERole.eConsole, ERole.eMultimedia, ERole.eCommunications]
                    
                if not active_devices:
                    result[0] = False
                    result[1] = "Не знайдено активних пристроїв даного типу."
                    return
                    
                # Отримуємо поточний пристрій за замовчуванням
                device_enumerator = AudioUtilities.GetDeviceEnumerator()
                data_flow = 1 if is_input else 0
                
                try:
                    default_imm = device_enumerator.GetDefaultAudioEndpoint(data_flow, 1) # eMultimedia role
                    current_default_id = default_imm.GetId()
                except Exception:
                    current_default_id = None
                
                # Знаходимо поточний пристрій у нашому списку
                current_idx = -1
                if current_default_id:
                    for idx, d in enumerate(active_devices):
                        if d.id == current_default_id:
                            current_idx = idx
                            break
                
                # Обираємо наступний пристрій (циклічно)
                next_idx = (current_idx + 1) % len(active_devices)
                target_device = active_devices[next_idx]
                
                # Якщо обраний пристрій такий самий (бо він єдиний активний)
                if target_device.id == current_default_id and len(active_devices) > 1:
                    next_idx = (next_idx + 1) % len(active_devices)
                    target_device = active_devices[next_idx]
                    
                AudioUtilities.SetDefaultDevice(target_device.id, roles=role)
                result[0] = True
                result[1] = f"Пристрій '{target_device.FriendlyName}' встановлено за замовчуванням."
                return
                
            # Звичайний пошук за ключовим словом
            device = get_audio_device_by_keyword(keyword)
            if not device:
                result[0] = False
                result[1] = f"Пристрій '{keyword}' не знайдено."
                return
                
            from pycaw.pycaw import ERole
            AudioUtilities.SetDefaultDevice(device.id, roles=[ERole.eConsole, ERole.eMultimedia, ERole.eCommunications])
            result[0] = True
            result[1] = f"Пристрій '{device.FriendlyName}' встановлено за замовчуванням."
        except Exception as e:
            result[0] = False
            result[1] = f"Помилка перемикання пристрою: {e}"
        finally:
            try:
                comtypes.CoUninitialize()
            except Exception:
                pass
                
    t = threading.Thread(target=_worker)
    t.start()
    t.join()
    return result[0], result[1]
