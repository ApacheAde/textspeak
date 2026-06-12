TextSpeak - Text to Speech Generator
=====================================

A simple yet powerful Python command-line tool that turns text into speech.

It creates BOTH an MP3 (high-quality Google voice) and a WAV (system voice) file
from your text, with a hard limit of 200,000 characters.

NEW: Interactive voice selection with live previews!

FILES
-----
- textspeak.py   : The program (run this)
- readme.txt     : This instructions file

REQUIREMENTS
------------
You only need two Python packages:

    pip install gtts pyttsx3

    (If you get a "externally-managed-environment" error, use:
     pip install gtts pyttsx3 --break-system-packages)

No ffmpeg or other system tools are required.

HOW TO RUN
----------
Open a terminal and run:

    python3 textspeak.py

(or `python textspeak.py` on some systems)

The program will guide you step-by-step with clear prompts.

STEP-BY-STEP USAGE
------------------
1. Enter your text
   - Type or paste the text directly, OR
   - Enter the full path to a .txt / .md file (recommended for long text)

2. Choose MP3 language
   - Examples: en (English), es (Spanish), fr (French), de (German), etc.
   - Default is "en"

3. Voice Selection & Preview (the fun part!)
   - A list of all available system voices is shown (numbered 0, 1, 2, ...)
   - The program immediately plays the test phrase using a recommended voice:
         "Hello this is my voice."
   - To test any other voice, simply type its number and press Enter.
     You will hear the same example phrase spoken in that voice.
   - You can test as many voices as you like ("checking other voices").
   - When you are happy with a voice:
     - Type "c", "confirm", or just press Enter to reach the confirmation step.
     - Then press **Ctrl + Shift + S** to lock in your choice and continue.
     - (You can also press "c" or Enter inside the confirmation prompt.)

4. Choose where to save
   - Enter the full path to the folder (it will be created if it doesn't exist).
   - Press Enter to use the current folder.

5. Choose the base filename
   - Just type a name like "my_podcast" or "chapter1" (no extension needed).
   - The program will create:
         my_podcast.mp3
         my_podcast.wav

FEATURES
--------
- Supports up to 200,000 characters of text.
- Two output formats in one run:
    • .mp3  → High quality, small file size (uses Google TTS - needs internet)
    • .wav  → Uncompressed, uses your chosen system voice (works offline)
- Smart chunking for very long text.
- Clean progress messages during generation.
- Safe filename sanitization.
- Full keyboard control, including the special Ctrl+Shift+S confirmation.

TIPS
----
- For long documents, save your text as a .txt file first and load it in step 1.
- The MP3 uses Google's cloud voices (good quality, requires internet).
- The WAV uses whatever voices are installed on your computer (espeak-ng, etc.).
- On Linux you usually get dozens or hundreds of language voices to choose from.
- The test phrase "Hello this is my voice." is spoken every time you preview a voice
  so you can easily compare them.

TROUBLESHOOTING
---------------
- "No module named gtts" or "pyttsx3" → run the pip install command above.
- No voices appear → your system may not have espeak-ng or similar installed.
  On Ubuntu/Debian try: sudo apt install espeak-ng
- MP3 generation fails → check your internet connection.
- Ctrl+Shift+S does nothing → in the confirmation step you can also just press "c" or Enter.
- Very long text takes time (especially many voices to test).

ENJOY!
------
This tool was built to be easy to use while giving you full control over the voice
you actually hear in the final WAV file.

Just run:

    python3 textspeak.py

...and follow the prompts. Your audio files will be waiting in the folder you chose.

Version: 2026-06 (with voice preview + Ctrl+Shift+S confirmation)