# Implementation Plan: Adding Runtime Feature Toggles and Responsive Layout to Q Assistant GUI

This plan addresses:
1. Adding toggle switches for absolutely all runtime assistant functions (Assistant Status, Gestures, HUD Widget, Telegram Control) in the "Відладка / Чутливість" (Debug/Sensitivity) settings tab.
2. Adjusting the quick action buttons in the chat frame header so they adapt and wrap cleanly based on window width instead of clipping/disappearing when the window is squeezed.

## Proposed Changes

### [gui.py](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/gui.py)

#### [MODIFY] [gui.py](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/gui.py)
1. **Modify `setup_chat_frame`**:
   - Save the container frame of top quick actions as `self.top_frame`.
   - Remove hardcoded packing of header buttons (`self.lbl_status`, `self.btn_toggle`, `self.btn_gestures`, `self.btn_hud`, `self.btn_stop_action`).
   - Bind `<Configure>` event of `self.top_frame` to `self.reorganize_top_bar`.

2. **Add `reorganize_top_bar(self, event)` method**:
   - Detect width of `self.top_frame`.
   - Adapt layout based on three width categories:
     - **Wide (>= 650px)**: Display all elements in a single horizontal row.
     - **Medium (>= 450px and < 650px)**: Wrap elements into 2 rows:
       - Row 0: `self.lbl_status` (left-aligned) & `self.btn_stop_action` (right-aligned)
       - Row 1: `self.btn_toggle`, `self.btn_gestures`, `self.btn_hud` (evenly distributed)
     - **Narrow (< 450px)**: Wrap elements into 3 rows:
       - Row 0: `self.lbl_status` (left-aligned)
       - Row 1: `self.btn_toggle`, `self.btn_stop_action` (evenly distributed)
       - Row 2: `self.btn_gestures`, `self.btn_hud` (evenly distributed)

3. **Modify `setup_settings_frame` ("Відладка / Чутливість" tab)**:
   - Add new switches at the top of the Debug tab:
     - `self.switch_debug_assistant` ("Асистент К'ю") -> bound to `self.toggle_assistant`.
     - `self.switch_debug_gestures` ("Жест-контроль") -> bound to `self.toggle_gestures`.
     - `self.switch_debug_hud` ("HUD віджет") -> bound to `self.toggle_hud`.
     - `self.switch_debug_telegram` ("Telegram керування") -> bound to `self.toggle_telegram`.
   - Initialize these switch states based on current runtime statuses:
     - `self.is_active` for Assistant.
     - `gesture_controller_instance.is_running` for Gestures.
     - `self.hud_widget` for HUD.
     - `cfg.get("telegram_enabled")` for Telegram.

4. **Add `toggle_telegram(self)` method**:
   - Toggles `telegram_enabled` value in config, saves it, synchronizes UI switches in both settings tabs, and restarts core assistant service if active to update the bot process.

5. **Modify `toggle_assistant`, `toggle_gestures`, `toggle_hud`, and `save_telegram_settings`**:
   - Ensure these methods update their corresponding switches in the Debug settings tab to keep status states perfectly synchronized.

## Verification Plan

### Automated Tests
- Run `python -m py_compile gui.py` to ensure clean compilation.
- Run `python gui.py` (or through the start batch file) to verify execution.

### Manual Verification
- Resize the main application window and observe that header buttons wrap correctly to keep all items visible and usable.
- Toggle features from both locations (header buttons and settings switches) and check that:
  - The feature states toggle correctly.
  - UI indicators (colors/text) update instantly and remain in sync.
- Toggle the Telegram switch and check that it updates state, saves config, and successfully enables/disables the Telegram bot service.
