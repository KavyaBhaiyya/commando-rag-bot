import sys
import os
import requests
sys.path.append(
    os.path.dirname(os.path.dirname(__file__))
)

BASE_URL = "http://localhost:8001"

GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
RESET = "\033[0m"


def test_voice_transcription():
    from utils.voice_handler import transcribe_local_audio

    print(
        f"\n{YELLOW}🎙️  Voice Transcription Test"
        f"\n{'='*50}{RESET}"
    )

    # Test audio files to try
    test_files = [
        ("tests/test_voice.wav",
         "What is the C3500 switch?"),
        ("tests/test_voice_stacking.wav",
         "Which switches support stacking?"),
        ("tests/test_voice_poe.wav",
         "What is the PoE budget of C3500?"),
    ]

    found = False
    for audio_path, expected_text in test_files:
        if not os.path.exists(audio_path):
            continue

        found = True
        print(f"\n{BLUE}📁 File:{RESET} {audio_path}")
        print(f"{BLUE}📝 Expected:{RESET} {expected_text}")

        # Transcribe
        text = transcribe_local_audio(audio_path)

        if text:
            print(f"{GREEN}✅ Transcribed:{RESET} {text}")

            # Send to bot
            try:
                response = requests.post(
                    f"{BASE_URL}/ask",
                    json={
                        "question": text,
                        "user_id": "voice_test"
                    },
                    timeout=30
                )
                result = response.json()
                answer = result.get("answer", "")
                sources = result.get("sources", [])

                print(
                    f"{GREEN}🤖 Bot Answer:{RESET} "
                    f"{answer[:200]}"
                )
                print(
                    f"{BLUE}📚 Sources:{RESET} "
                    f"{sources}"
                )

            except Exception as e:
                print(f"{RED}❌ Bot error: {e}{RESET}")
        else:
            print(f"{RED}❌ Transcription failed{RESET}")

        print("-" * 50)

    if not found:
        print(
            f"{YELLOW}⚠️  No test audio found.\n"
            f"Run first:{RESET}\n"
            f"   python tests/generate_test_audio.py\n"
            f"Then run this test again."
        )


if __name__ == "__main__":
    test_voice_transcription()