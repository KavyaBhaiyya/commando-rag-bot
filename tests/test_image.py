import sys
import os
import requests
sys.path.append(
    os.path.dirname(os.path.dirname(__file__))
)

from PIL import Image, ImageDraw, ImageFont
from utils.image_handler import extract_text_from_image

BASE_URL = "http://localhost:8001"


def create_test_image(text: str,
                      path: str = "test_query.png"):
    """Create a white image with black text"""
    img = Image.new(
        "RGB", (600, 100),
        color=(255, 255, 255)
    )
    draw = ImageDraw.Draw(img)

    # Try system font, fallback to default
    try:
        font = ImageFont.truetype(
            "arial.ttf", size=20
        )
    except Exception:
        font = ImageFont.load_default()

    draw.text((20, 35), text,
              fill=(0, 0, 0), font=font)
    img.save(path)
    return img


def test_ocr_extraction():
    """Test OCR text extraction"""
    print("\n🧪 OCR Image Test\n" + "="*50)

    test_cases = [
        "What is the C3500 switch?",
        "Which switches support stacking?",
        "What is the PoE budget of C2000?",
        "Tell me about E3000 series",
    ]

    passed = 0
    for question in test_cases:
        img = create_test_image(question)
        extracted = extract_text_from_image(img)
        extracted_clean = " ".join(
            extracted.lower().split()
        )
        question_clean = question.lower()[:15]
        match = question_clean[:8] in extracted_clean

        status = "✅" if match else "⚠️"
        print(f"{status} Input:     {question}")
        print(f"   Extracted: {extracted.strip()}")
        print()

        if match:
            passed += 1

    print(f"OCR Accuracy: {passed}/{len(test_cases)}")
    return passed


def test_image_to_bot():
    """
    Test full pipeline:
    image → OCR → /ask endpoint → answer
    """
    print("\n🤖 Image → Bot Pipeline Test\n" + "="*50)

    question = "What is the PoE budget of C3500?"
    img = create_test_image(question)

    # Extract text
    extracted = extract_text_from_image(img)
    print(f"📝 Extracted: {extracted.strip()}")

    # Send to bot
    response = requests.post(
        f"{BASE_URL}/ask",
        json={
            "question": extracted.strip(),
            "user_id": "image_test"
        },
        timeout=30
    )
    result = response.json()

    print(f"🤖 Answer: {result.get('answer','')[:300]}")
    print(f"📚 Sources: {result.get('sources', [])}")

    # Clean up
    if os.path.exists("test_query.png"):
        os.remove("test_query.png")


if __name__ == "__main__":
    test_ocr_extraction()
    test_image_to_bot()