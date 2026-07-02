import edge_tts
import inspect

c = edge_tts.Communicate("test", "uk-UA-OstapNeural")
print("tts_config:", c.tts_config)
print("tts_config attributes:", dir(c.tts_config))
try:
    print("Source of Communicate.save:")
    print(inspect.getsource(edge_tts.Communicate.save))
except Exception as e:
    print(e)
