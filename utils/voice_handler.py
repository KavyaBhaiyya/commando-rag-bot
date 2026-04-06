import os
import re
import requests
import tempfile
from dotenv import load_dotenv

load_dotenv()

TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")

_whisper_model = None


def get_whisper_model():
    """Load Whisper model only when first needed"""
    global _whisper_model
    if _whisper_model is None:
        try:
            import whisper
            print("Loading Whisper model...")
            _whisper_model = whisper.load_model("base")
            print("Whisper ready")
        except ImportError:
            print(
                "Whisper not installed. "
                "Run: pip install openai-whisper"
            )
            return None
        except Exception as e:
            print(f"Whisper load error: {e}")
            return None
    return _whisper_model


def normalize_transcript(text: str) -> str:
    """
    Fix common Whisper transcription issues:
    - C-3500 → C3500
    - C 3500 → C3500
    - e 3000 → E3000
    - c-2000 → C2000
    Handles all COMMANDO product name formats
    """
    if not text:
        return text

    # Fix hyphenated product names: C-3500 → C3500
    text = re.sub(
        r'\b([A-Za-z])-(\d{3,4})\b',
        lambda m: m.group(1).upper() + m.group(2),
        text
    )

    # Fix spaced product names: C 3500 → C3500
    text = re.sub(
        r'\b([A-Za-z])\s(\d{3,4})\b',
        lambda m: m.group(1).upper() + m.group(2),
        text
    )

    # Fix common spoken variations
    replacements = {
        "see 3500": "C3500",
        "see 3000": "C3000",
        "see 2000": "C2000",
        "see 1000": "C1000",
        "e 3000": "E3000",
        "e 2000": "E2000",
        "e 1100": "E1100",
        "e 300": "E300",
        "e 100": "E100",
        "poe": "PoE",
        "p.o.e": "PoE",
        "p o e": "PoE",
        "vlan": "VLAN",
        "v.l.a.n": "VLAN",
        "ospf": "OSPF",
        "bgp": "BGP",
        "sfp": "SFP",
    }

    text_lower = text.lower()
    for wrong, correct in replacements.items():
        text_lower = text_lower.replace(wrong, correct)

    # Restore sentence case
    if text_lower:
        text_lower = (
            text_lower[0].upper() + text_lower[1:]
        )

    # Clean extra whitespace
    text_lower = " ".join(text_lower.split())

    return text_lower


def convert_audio(input_path: str) -> str:
    """
    Convert any audio format to WAV using ffmpeg.
    WAV format gives best Whisper accuracy.
    """
    output_path = input_path.rsplit(".", 1)[0] + ".wav"

    try:
        exit_code = os.system(
            f'ffmpeg -i "{input_path}" '
            f'-ar 16000 -ac 1 -c:a pcm_s16le '
            f'"{output_path}" -y -loglevel quiet'
        )

        if exit_code == 0 and os.path.exists(output_path):
            print(f"Converted to WAV: {output_path}")
            # Remove original file
            if input_path != output_path:
                try:
                    os.remove(input_path)
                except Exception:
                    pass
            return output_path

        print(
            "FFmpeg conversion failed, "
            "using original file"
        )
        return input_path

    except Exception as e:
        print(f"Conversion error: {e}")
        return input_path


def download_twilio_audio(media_url: str) -> str:
    """Download audio from Twilio to temp file"""
    try:
        response = requests.get(
            media_url,
            auth=(TWILIO_ACCOUNT_SID,
                  TWILIO_AUTH_TOKEN),
            timeout=30
        )
        response.raise_for_status()

        content_type = response.headers.get(
            "Content-Type", ""
        )

        if "mpeg" in content_type:
            suffix = ".mp3"
        elif "mp4" in content_type:
            suffix = ".mp4"
        elif "wav" in content_type:
            suffix = ".wav"
        else:
            suffix = ".ogg"

        tmp = tempfile.NamedTemporaryFile(
            delete=False,
            suffix=suffix
        )
        tmp.write(response.content)
        tmp.close()

        print(
            f"Downloaded: {suffix} "
            f"({len(response.content)} bytes)"
        )

        return tmp.name

    except Exception as e:
        print(f"Audio download error: {e}")
        return ""


def transcribe_audio(audio_path: str) -> str:
    """Convert audio file to text using Whisper"""
    model = get_whisper_model()

    if not model:
        return ""

    wav_path = audio_path

    try:
        # Convert to WAV if not already
        if not audio_path.endswith(".wav"):
            wav_path = convert_audio(audio_path)

        result = model.transcribe(
            wav_path,
            language="en",
            fp16=False,
            task="transcribe"
        )

        raw_text = result["text"].strip()
        print(f"Raw transcript: {raw_text}")

        # Normalize product names
        clean_text = normalize_transcript(raw_text)
        print(f"Normalized: {clean_text}")

        return clean_text

    except Exception as e:
        print(f"Transcription error: {e}")
        return ""

    finally:
        # Clean up temp WAV file
        if wav_path and wav_path != audio_path:
            if os.path.exists(wav_path):
                try:
                    os.remove(wav_path)
                except Exception:
                    pass


def process_whatsapp_audio(
    media_url: str,
    media_type: str
) -> str:
    """Full audio processing pipeline"""

    supported = [
        "audio/ogg", "audio/mpeg",
        "audio/mp4", "audio/wav",
        "audio/aac", "audio/x-m4a"
    ]

    if not any(t in media_type for t in supported):
        print(f"Unsupported audio type: {media_type}")
        return ""

    print(f"Processing voice note: {media_type}")

    audio_path = download_twilio_audio(media_url)

    if not audio_path:
        print("Audio download failed")
        return ""

    text = transcribe_audio(audio_path)

    # Clean up original if still exists
    if audio_path and os.path.exists(audio_path):
        try:
            os.remove(audio_path)
        except Exception:
            pass

    return text


def transcribe_local_audio(
    audio_path: str
) -> str:
    """Transcribe local audio file — for testing"""
    if not os.path.exists(audio_path):
        print(f"File not found: {audio_path}")
        return ""
    return transcribe_audio(audio_path)