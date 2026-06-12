#!/usr/bin/env python3
"""
Text-to-Speech Generator
========================

A Python CLI tool that converts up to 200,000 characters of text into speech
and saves BOTH a high-quality .mp3 and a .wav file.

- Asks for text (or path to .txt file)
- Asks where to save the files (directory)
- Asks what base name to use
- Produces:  <name>.mp3   and   <name>.wav   in the chosen folder
- Interactive voice selection for the WAV output:
    • Lists all available system voices
    • Lets you test any voice by speaking the example phrase:
        "Hello this is my voice."
    • You can try as many voices as you want ("checking other voices")
    • Confirm your final choice by pressing Ctrl+Shift+S (or typing confirm / c / Enter)

MP3  = Google TTS (excellent natural quality, requires internet)
WAV  = System TTS via pyttsx3 (offline, uses installed voices)

No ffmpeg required.

Requirements:
    pip install gtts pyttsx3

Usage:
    python3 tts_generator.py
"""

import os
import re
import sys
import tempfile
import time
import traceback
import tty
import termios
import wave


def check_dependencies():
    """Verify gtts and pyttsx3 are importable. Give clear install instructions if not."""
    missing = []
    try:
        import gtts  # noqa: F401
    except ImportError:
        missing.append("gtts")

    try:
        import pyttsx3  # noqa: F401
    except ImportError:
        missing.append("pyttsx3")

    if missing:
        print("❌ Missing required packages:", ", ".join(missing))
        print("\nPlease install them with:")
        print("    pip install gtts pyttsx3")
        print("\n(Use --break-system-packages if you are on a managed Python environment.)")
        return False
    return True


def chunk_text(text, max_length=4500):
    """
    Split long text into TTS-friendly chunks.
    Prefers sentence boundaries; falls back to hard splits.
    """
    if len(text) <= max_length:
        return [text]

    # Split after sentence punctuation
    sentences = re.split(r'(?<=[.!?])\s+', text.strip())
    chunks = []
    current = ""

    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue
        if len(current) + len(sentence) + 1 > max_length:
            if current:
                chunks.append(current.strip())
            current = sentence
        else:
            current = (current + " " + sentence).strip()

    if current:
        chunks.append(current.strip())

    # Hard split any remaining oversized chunks
    final = []
    for ch in chunks:
        if len(ch) > max_length:
            for i in range(0, len(ch), max_length):
                final.append(ch[i:i + max_length])
        else:
            final.append(ch)
    return final


def combine_wav_files(input_paths, output_path):
    """Join multiple WAV files (must share the same format) using stdlib wave module."""
    if not input_paths:
        return False

    try:
        with wave.open(input_paths[0], 'rb') as first:
            params = first.getparams()
            frames = first.readframes(first.getnframes())

        for path in input_paths[1:]:
            with wave.open(path, 'rb') as wf:
                frames += wf.readframes(wf.getnframes())

        with wave.open(output_path, 'wb') as out:
            out.setparams(params)
            out.writeframes(frames)

        return True
    except Exception as ex:
        print(f"      (combine error: {ex})")
        return False


def wait_for_ctrl_shift_s():
    """
    Wait in raw terminal mode specifically for Ctrl+Shift+S confirmation.
    Ctrl+Shift+S usually sends the same code as Ctrl+S (0x13) in most terminals.
    Also accepts 'c'/'C', or Enter as alternatives for convenience.
    """
    print("\n[CONFIRM VOICE]")
    print("Press Ctrl+Shift+S to confirm your voice choice and continue with file generation.")
    print("(You can also press 'c' or just Enter)")

    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        while True:
            ch = sys.stdin.read(1)
            if ch == '\x13':  # Ctrl+S (what Ctrl+Shift+S typically produces)
                print("\r[Ctrl+Shift+S] Voice confirmed. Proceeding...")
                return
            if ch.lower() == 'c':
                print("\r['c'] Voice confirmed. Proceeding...")
                return
            if ch in ('\r', '\n'):
                print("\r[Enter] Voice confirmed. Proceeding...")
                return
            if ch == '\x03':  # Ctrl+C safety net
                print("\r[Ctrl+C] Cancelling voice confirmation...")
                raise KeyboardInterrupt
            # All other keys are ignored — we are strictly waiting for the confirm action
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
    time.sleep(0.15)


def select_and_preview_voice():
    """
    Display available voices, let the user test them with the exact example phrase
    "Hello this is my voice.", allow checking other voices freely, then confirm
    the selection by pressing Ctrl+Shift+S (via wait_for_ctrl_shift_s).
    Returns the chosen voice.id (string) or None.
    """
    import pyttsx3

    test_phrase = "Hello this is my voice."

    print("\n" + "=" * 56)
    print("   VOICE SELECTION & PREVIEW")
    print("=" * 56)
    print(f'Test phrase that will be spoken for every preview: "{test_phrase}"')
    print("You can try as many voices as you like before confirming.")
    print("After the initial example, enter a number to test any other voice.")
    print("When you like one, confirm by pressing Ctrl+Shift+S.")
    print("=" * 56)

    engine = None
    try:
        engine = pyttsx3.init()
        voices = engine.getProperty('voices') or []

        if not voices:
            print("No system voices were found. The WAV will use the system default.")
            return None

        # Display the list
        print(f"\n{len(voices)} voices available on this system:\n")
        for i, v in enumerate(voices):
            # Normalize language info (often bytes)
            raw_langs = v.languages or []
            lang_parts = []
            for item in raw_langs:
                if isinstance(item, (bytes, bytearray)):
                    try:
                        lang_parts.append(item.decode('utf-8', errors='replace'))
                    except Exception:
                        lang_parts.append(str(item))
                else:
                    lang_parts.append(str(item))
            lang_str = ", ".join(lang_parts) if lang_parts else "unknown"

            gender = getattr(v, "gender", None) or "unknown"
            name = (v.name or "Unnamed")[:42]
            print(f"  {i:3d}. {name:<42}  langs: {lang_str[:28]:<28}  gender: {gender}")

        # Pick a sensible default (prefer English voices)
        default_idx = 0
        for i, v in enumerate(voices):
            n = (v.name or "").lower()
            l = str(v.languages or "").lower()
            if "en" in n or "english" in n or "en-us" in l or "en-gb" in l or "english" in l:
                default_idx = i
                break

        # Set default and immediately play the example phrase
        chosen = voices[default_idx]
        engine.setProperty("voice", chosen.id)
        print(f"\n▶ Playing example with recommended voice #{default_idx}: {chosen.name}")
        engine.say(test_phrase)
        engine.runAndWait()
        print("   ↑ You just heard: \"Hello this is my voice.\" in this voice.")

        last_voice_id = chosen.id
        last_voice_name = chosen.name

        # Interactive "check other voices" loop
        while True:
            print("\nEnter a voice NUMBER to hear the test phrase in that voice,")
            print("or type 'confirm', 'c', or just press Enter to move to confirmation step.")
            choice = input(f"Voice number (0–{len(voices)-1}) or confirm: ").strip().lower()

            if choice in ("", "c", "confirm", "done", "ok", "y", "yes"):
                break

            try:
                idx = int(choice)
                if 0 <= idx < len(voices):
                    chosen = voices[idx]
                    engine.setProperty("voice", chosen.id)
                    last_voice_id = chosen.id
                    last_voice_name = chosen.name

                    print(f"▶ Testing voice #{idx}: {chosen.name}")
                    engine.say(test_phrase)
                    engine.runAndWait()
                    print("   ↑ Heard the example in this voice.")
                else:
                    print("   Number is out of range. Try again.")
            except ValueError:
                print("   Please enter a number from the list, or 'confirm' / 'c'.")

        # User is ready — now require the special Ctrl+Shift+S confirmation
        print(f"\nYou last tested: #{[i for i,v in enumerate(voices) if v.id==last_voice_id][0] if last_voice_id else '?'} — {last_voice_name}")
        wait_for_ctrl_shift_s()

        print(f"✅ Voice locked in: {last_voice_name}")
        return last_voice_id

    except Exception as e:
        print(f"Voice selection / preview error: {e}")
        traceback.print_exc(limit=4)
        return None
    finally:
        if engine is not None:
            try:
                engine.stop()
            except Exception:
                pass


def get_text_input():
    """Ask for text or a text file path."""
    print("\nEnter the text (paste or type),")
    print("or enter the full path to a .txt / .md file to read from:")
    user_in = input("> ").strip()

    if not user_in:
        return ""

    if os.path.isfile(user_in):
        try:
            with open(user_in, "r", encoding="utf-8", errors="ignore") as f:
                loaded = f.read()
            print(f"✅ Loaded from file — {len(loaded):,} characters.")
            return loaded
        except Exception as e:
            print(f"❌ Could not read file: {e}")
            return ""

    print(f"✅ Using direct text input — {len(user_in):,} characters.")
    return user_in


def get_save_directory():
    """Prompt for (and create if necessary) the output directory."""
    print("\nSpecify the folder where both audio files should be saved:")
    path = input("Directory (leave blank for current folder): ").strip() or os.getcwd()

    try:
        os.makedirs(path, exist_ok=True)
        # Quick write test
        probe = os.path.join(path, ".tts_probe")
        with open(probe, "w") as f:
            f.write("ok")
        os.remove(probe)
        print(f"✅ Output directory ready: {path}")
        return path
    except Exception as e:
        print(f"❌ Problem with that folder: {e}")
        return get_save_directory()


def get_base_name():
    """Ask for filename stem and sanitize it."""
    print("\nWhat base name should the files use?")
    print("Example: my_podcast  →  my_podcast.mp3  and  my_podcast.wav")
    name = input("Base name (no extension): ").strip()

    if not name:
        name = "speech"

    # Remove dangerous filename characters
    name = re.sub(r'[\\/*?:"<>|]', "", name).strip()
    name = re.sub(r"\s+", " ", name).strip(" .")

    return name or "speech"


def generate_mp3(text, lang, out_dir, base_name):
    """Generate the MP3 using gTTS (Google). Handles long text internally."""
    from gtts import gTTS

    mp3_path = os.path.join(out_dir, f"{base_name}.mp3")
    print(f"\n🔊 Generating MP3 (Google TTS, language='{lang}')...")
    print("   (Google will automatically split very long text)")

    try:
        tts = gTTS(text=text, lang=lang, slow=False)
        tts.save(mp3_path)
        size = os.path.getsize(mp3_path)
        print(f"   ✅ MP3 created: {mp3_path}  ({size/1024:.1f} KB)")
        return mp3_path
    except Exception as e:
        print(f"   ❌ MP3 generation failed: {e}")
        print("      (Check internet connection — gTTS uses Google's servers.)")
        return None


def generate_wav(text, out_dir, base_name, voice_id=None):
    """Generate the WAV using pyttsx3 (system voice) + chunking + stdlib join.
    If voice_id is provided it will be applied before synthesis.
    """
    import pyttsx3

    wav_path = os.path.join(out_dir, f"{base_name}.wav")
    print(f"\n🔊 Generating WAV (system TTS voice)...")

    chunks = chunk_text(text)
    print(f"   Split into {len(chunks)} chunk(s) for reliable processing.")

    temp_files = []
    engine = None

    try:
        engine = pyttsx3.init()

        # Apply user-chosen voice from the interactive selector (if any)
        if voice_id:
            try:
                engine.setProperty("voice", voice_id)
                print("   Using the voice you selected and tested earlier.")
            except Exception:
                print("   (Could not set your chosen voice — falling back to system default.)")

        # Reasonable default speed (optional)
        try:
            rate = engine.getProperty('rate')
            engine.setProperty('rate', int(rate * 1.0))  # keep default
        except Exception:
            pass

        for i, chunk in enumerate(chunks, 1):
            print(f"   [{i}/{len(chunks)}] Synthesizing chunk ({len(chunk):,} chars)...")
            tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".wav")
            tmp.close()
            tmp_path = tmp.name
            temp_files.append(tmp_path)

            engine.save_to_file(chunk, tmp_path)
            engine.runAndWait()

            # pyttsx3 save can be asynchronous on some drivers — wait for the file
            for _ in range(30):  # max ~3 seconds total
                if os.path.exists(tmp_path) and os.path.getsize(tmp_path) > 100:
                    break
                time.sleep(0.1)

            # Verify the chunk file was actually written
            if not os.path.exists(tmp_path) or os.path.getsize(tmp_path) < 100:
                raise RuntimeError(f"pyttsx3 did not produce a valid WAV at {tmp_path}")

        # Join all temporary WAVs
        print("   Combining WAV chunks...")
        if combine_wav_files(temp_files, wav_path):
            size = os.path.getsize(wav_path)
            print(f"   ✅ WAV created: {wav_path}  ({size/1024:.1f} KB)")
            return wav_path
        else:
            print("   ❌ Failed to combine WAV files.")
            return None

    except Exception as e:
        print(f"   ❌ WAV generation failed: {e}")
        traceback.print_exc(limit=6)
        return None

    finally:
        # Cleanup temp chunk files
        for p in temp_files:
            try:
                if os.path.exists(p):
                    os.unlink(p)
            except Exception:
                pass
        if engine is not None:
            try:
                engine.stop()
            except Exception:
                pass


def main():
    print("=" * 58)
    print("   TEXT-TO-SPEECH GENERATOR")
    print("   200,000 character limit  •  Creates .mp3 + .wav")
    print("   Includes interactive voice testing with sample phrase")
    print("=" * 58)

    if not check_dependencies():
        sys.exit(1)

    # --- Gather inputs ---
    text = get_text_input()
    if not text or not text.strip():
        print("\nNo text entered. Exiting.")
        return

    text = text.strip()
    char_count = len(text)
    print(f"\nTotal characters to process: {char_count:,}")

    if char_count > 200000:
        print("❌ Error: Input exceeds the 200,000 character limit.")
        print("   Reduce the text or process it in smaller batches.")
        return

    # Language for Google TTS (pyttsx3 uses system default voice)
    lang = input("\nLanguage for MP3 (Google) — e.g. en, es, fr, de (default=en): ").strip().lower() or "en"

    # NEW: Voice type selection + live testing of "Hello this is my voice."
    # User can freely check other voices, then confirms with Ctrl+Shift+S
    selected_voice_id = select_and_preview_voice()

    save_dir = get_save_directory()
    base_name = get_base_name()

    print("\n" + "-" * 50)
    print(f"Output folder : {save_dir}")
    print(f"Base filename : {base_name}")
    print(f"MP3 language  : {lang}")
    if selected_voice_id:
        print(f"WAV voice id  : {selected_voice_id}")
    else:
        print("WAV voice     : system default")
    print("-" * 50)

    # --- Generate both formats ---
    mp3_result = generate_mp3(text, lang, save_dir, base_name)
    wav_result = generate_wav(text, save_dir, base_name, selected_voice_id)

    # --- Summary ---
    print("\n" + "=" * 50)
    if mp3_result or wav_result:
        print("🎉 Generation complete!")
        if mp3_result:
            print(f"   MP3 → {mp3_result}")
        if wav_result:
            print(f"   WAV → {wav_result}")
        print(f"\nBoth files (when successful) are in:\n   {save_dir}")
    else:
        print("Generation finished with errors. See messages above.")

    print("=" * 50)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nInterrupted by user. Exiting.")
        sys.exit(0)
