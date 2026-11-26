"""
SignSync - Speech Engine
Provides offline Text-to-Speech (TTS) capabilities.
Prioritizes native Windows SAPI (SpVoice) for instant, non-blocking audio,
with pyttsx3 fallback for maximum cross-system compatibility.
"""

import threading
import queue
import time
import os
from typing import List, Dict, Optional, Any

# Flag for active SAPI
_HAS_SAPI = False
try:
    import win32com.client
    import pythoncom
    _HAS_SAPI = True
except ImportError:
    _HAS_SAPI = False


class SpeechEngine:
    """Thread-safe, non-blocking offline speech synthesis engine."""

    def __init__(self, rate: int = 1, volume: int = 100, enabled: bool = True, voice_id: Optional[str] = None):
        """
        rate: Speech rate (-10 to 10 for SAPI, ~160 for pyttsx3)
        volume: 0 to 100
        enabled: Whether speech audio output is enabled
        voice_id: Specific voice identifier or None for default
        """
        self.rate = max(-10, min(10, rate))
        self.volume = max(0, min(100, volume))
        self.is_enabled = enabled
        self.current_voice_id: Optional[str] = voice_id

        self.use_sapi = _HAS_SAPI
        self._sapi_voice = None
        self._is_speaking = False
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._queue = queue.Queue()

        if self.use_sapi:
            try:
                pythoncom.CoInitialize()
                self._sapi_voice = win32com.client.Dispatch("SAPI.SpVoice")
                self._sapi_voice.Rate = self.rate
                self._sapi_voice.Volume = self.volume
                if self.current_voice_id:
                    self._apply_sapi_voice(self.current_voice_id)
            except Exception as e:
                print(f"[SpeechEngine] Native SAPI init failed ({e}), falling back to pyttsx3.")
                self.use_sapi = False

        # If not SAPI, use background thread with pyttsx3
        if not self.use_sapi:
            self._thread = threading.Thread(target=self._pyttsx3_worker, daemon=True)
            self._thread.start()

    def _apply_sapi_voice(self, voice_id: str) -> bool:
        """Applies a specific voice token to SAPI."""
        if not self._sapi_voice:
            return False
        try:
            pythoncom.CoInitialize()
            tokens = self._sapi_voice.GetVoices()
            for i in range(tokens.Count):
                t = tokens.Item(i)
                if t.Id == voice_id or t.GetDescription() == voice_id:
                    self._sapi_voice.Voice = t
                    self.current_voice_id = t.Id
                    return True
        except Exception as e:
            print(f"[SpeechEngine] Error applying SAPI voice: {e}")
        return False

    def _pyttsx3_worker(self):
        """Worker thread for pyttsx3 with COM initialization and dynamic setting dispatch."""
        try:
            try:
                import pythoncom
                pythoncom.CoInitialize()
            except Exception:
                pass

            import pyttsx3
            engine = pyttsx3.init()
            wpm = 160 + (self.rate * 10)
            engine.setProperty("rate", max(80, min(300, wpm)))
            engine.setProperty("volume", max(0.0, min(1.0, self.volume / 100.0)))

            voices = engine.getProperty("voices")
            if self.current_voice_id and voices:
                for v in voices:
                    if v.id == self.current_voice_id or v.name == self.current_voice_id:
                        engine.setProperty("voice", v.id)
                        break
            elif voices:
                engine.setProperty("voice", voices[0].id)
                self.current_voice_id = voices[0].id
        except Exception as e:
            print(f"[SpeechEngine] pyttsx3 worker init error: {e}")
            return

        while not self._stop_event.is_set():
            try:
                item = self._queue.get(timeout=0.2)
            except queue.Empty:
                continue

            if item is None:
                break

            # Handle control command dictionaries
            if isinstance(item, dict):
                cmd = item.get("action")
                if cmd == "set_voice":
                    try:
                        engine.setProperty("voice", item["voice_id"])
                    except Exception as e:
                        print(f"[SpeechEngine] pyttsx3 set_voice error: {e}")
                elif cmd == "set_rate":
                    try:
                        engine.setProperty("rate", item["rate"])
                    except Exception as e:
                        print(f"[SpeechEngine] pyttsx3 set_rate error: {e}")
                elif cmd == "set_volume":
                    try:
                        engine.setProperty("volume", item["volume"])
                    except Exception as e:
                        print(f"[SpeechEngine] pyttsx3 set_volume error: {e}")
                self._queue.task_done()
                continue

            # Handle speech text
            text = str(item).strip()
            if not text:
                self._queue.task_done()
                continue

            with self._lock:
                self._is_speaking = True

            try:
                engine.say(text)
                engine.runAndWait()
            except Exception as e:
                print(f"[SpeechEngine] Speech error: {e}")
            finally:
                with self._lock:
                    self._is_speaking = False
                self._queue.task_done()

    def get_available_voices(self) -> List[Dict[str, str]]:
        """
        Enumerates all available TTS voices on the system.
        Returns a list of dicts: [{'id': str, 'name': str}]
        """
        voices_list = []
        if self.use_sapi and self._sapi_voice is not None:
            try:
                pythoncom.CoInitialize()
                tokens = self._sapi_voice.GetVoices()
                for i in range(tokens.Count):
                    t = tokens.Item(i)
                    voices_list.append({
                        "id": t.Id,
                        "name": t.GetDescription()
                    })
                if voices_list:
                    return voices_list
            except Exception as e:
                print(f"[SpeechEngine] SAPI get_available_voices error: {e}")

        # Fallback to pyttsx3 voices enumeration
        try:
            import pyttsx3
            eng = pyttsx3.init()
            for v in eng.getProperty("voices"):
                voices_list.append({
                    "id": v.id,
                    "name": v.name
                })
        except Exception as e:
            print(f"[SpeechEngine] pyttsx3 get_available_voices error: {e}")

        if not voices_list:
            voices_list.append({"id": "default", "name": "System Default Voice"})

        return voices_list

    def set_voice(self, voice_id: str) -> bool:
        """Sets the active voice by ID or description."""
        if not voice_id:
            return False

        self.current_voice_id = voice_id

        if self.use_sapi and self._sapi_voice is not None:
            return self._apply_sapi_voice(voice_id)
        else:
            self._queue.put({"action": "set_voice", "voice_id": voice_id})
            return True

    def set_rate(self, rate: int):
        """Sets speech rate (-10 to 10)."""
        self.rate = max(-10, min(10, rate))
        if self.use_sapi and self._sapi_voice is not None:
            try:
                pythoncom.CoInitialize()
                self._sapi_voice.Rate = self.rate
            except Exception as e:
                print(f"[SpeechEngine] Failed to set SAPI rate: {e}")
        else:
            wpm = 160 + (self.rate * 10)
            self._queue.put({"action": "set_rate", "rate": max(80, min(300, wpm))})

    def set_volume(self, volume: int):
        """Sets speech volume (0 to 100)."""
        self.volume = max(0, min(100, volume))
        if self.use_sapi and self._sapi_voice is not None:
            try:
                pythoncom.CoInitialize()
                self._sapi_voice.Volume = self.volume
            except Exception as e:
                print(f"[SpeechEngine] Failed to set SAPI volume: {e}")
        else:
            vol_float = max(0.0, min(1.0, self.volume / 100.0))
            self._queue.put({"action": "set_volume", "volume": vol_float})

    def set_enabled(self, enabled: bool):
        """Toggles speech audio output."""
        self.is_enabled = bool(enabled)
        if not self.is_enabled:
            self.clear_queue()

    def speak(self, text: str, bypass_enabled: bool = False):
        """
        Speaks text out loud asynchronously without blocking the video frame loop.
        If bypass_enabled is True, speaks even if speech is disabled (used for Voice Preview).
        """
        if not text or not text.strip():
            return
        if not self.is_enabled and not bypass_enabled:
            return

        text = text.strip()

        if self.use_sapi and self._sapi_voice is not None:
            try:
                # 1 = SVSFlagsAsync (Speak asynchronously on Windows)
                # 2 = SVSFPurgeBeforeSpeak (Stop any prior speech and play current)
                # Flag combination: 1 | 2 = 3
                pythoncom.CoInitialize()
                self._sapi_voice.Speak(text, 1 | 2)
            except Exception as e:
                print(f"[SpeechEngine] SAPI speak error: {e}")
        else:
            self._queue.put(text)

    def preview_voice(self, voice_id: Optional[str] = None, text: str = "This is a preview of the selected voice in SignSync."):
        """Previews a voice with sample speech without blocking the GUI."""
        if voice_id:
            self.set_voice(voice_id)
        self.speak(text, bypass_enabled=True)

    def is_speaking(self) -> bool:
        """Returns True if speech is currently playing."""
        if self.use_sapi and self._sapi_voice is not None:
            try:
                # RunningState == 2 indicates speech is actively outputting audio
                return self._sapi_voice.Status.RunningState == 2
            except Exception:
                return False
        else:
            with self._lock:
                return self._is_speaking or not self._queue.empty()

    def clear_queue(self):
        """Clears any pending speech."""
        if self.use_sapi and self._sapi_voice is not None:
            try:
                # SVSFPurgeBeforeSpeak with empty string cancels active speech
                self._sapi_voice.Speak("", 2)
            except Exception:
                pass
        else:
            with self._queue.mutex:
                self._queue.queue.clear()

    def stop(self):
        """Stops the speech engine."""
        self.clear_queue()
        self._stop_event.set()
        if not self.use_sapi:
            self._queue.put(None)


# Global singleton instance
_default_engine = None


def get_speech_engine() -> SpeechEngine:
    global _default_engine
    if _default_engine is None:
        _default_engine = SpeechEngine()
    return _default_engine


def speak(text: str):
    get_speech_engine().speak(text)


if __name__ == "__main__":
    print("Testing SignSync SpeechEngine...")
    engine = SpeechEngine()
    voices = engine.get_available_voices()
    print(f"Available voices ({len(voices)}):")
    for v in voices:
        print(f" - {v['name']} ({v['id']})")
    engine.speak("SignSync offline speech engine is working!")
    time.sleep(2)
    print("Speech test completed.")
