"""
Generate test audio using Windows Text-to-Speech
No microphone needed — runs on any Windows machine
"""
import os
import sys
import subprocess


def generate_with_powershell(text: str,
                              output_path: str):
    """Use Windows TTS via PowerShell"""

    # PowerShell command to generate speech as WAV
    ps_command = f"""
Add-Type -AssemblyName System.Speech
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
$synth.SetOutputToWaveFile('{output_path}')
$synth.Speak('{text}')
$synth.Dispose()
"""
    result = subprocess.run(
        ["powershell", "-Command", ps_command],
        capture_output=True,
        text=True
    )

    if result.returncode == 0:
        print(f"✅ Audio saved: {output_path}")
        return True
    else:
        print(f"❌ Error: {result.stderr}")
        return False


def main():
    os.makedirs("tests", exist_ok=True)

    test_phrases = [
        (
            "What is the C3500 switch?",
            "tests/test_voice.wav"
        ),
        (
            "Which switches support stacking?",
            "tests/test_voice_stacking.wav"
        ),
        (
            "What is the PoE budget of C3500?",
            "tests/test_voice_poe.wav"
        ),
    ]

    print("🎙️  Generating test audio files...\n")

    for text, path in test_phrases:
        print(f"📝 Text: {text}")
        generate_with_powershell(text, path)
        print()

    print("✅ All test audio files generated!")
    print("\nGenerated files:")
    for _, path in test_phrases:
        if os.path.exists(path):
            size = os.path.getsize(path)
            print(f"   {path} ({size} bytes)")


if __name__ == "__main__":
    main()