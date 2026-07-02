import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Set environment keys so it doesn't crash on init
os.environ["GEMINI_API_KEY"] = "fake"

from ai_agent import process_command

def test():
    cmd = "Переключи пристрій мікрофона на інший"
    print(f"Parsing: '{cmd}'")
    try:
        res = process_command(cmd)
        print(f"Result: {res}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test()
