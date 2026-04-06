import os
import requests
from io import BytesIO
from dotenv import load_dotenv

load_dotenv()

TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")

# Tesseract path for Windows
TESSERACT_PATH = os.getenv(
    "TESSERACT_PATH",
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

_tesseract_available = None


def check_tesseract() -> bool:
    """Check if Tesseract is installed"""
    global _tesseract_available

    if _tesseract_available is not None:
        return _tesseract_available

    try:
        import pytesseract
        from PIL import Image

        pytesseract.pytesseract.tesseract_cmd = (
            TESSERACT_PATH
        )

        # Quick test
        test_img = Image.new(
            "RGB", (10, 10),
            color=(255, 255, 255)
        )
        pytesseract.image_to_string(test_img)
        _tesseract_available = True
        print("✅ Tesseract OCR available")

    except Exception as e:
        _tesseract_available = False
        print(f"⚠️  Tesseract not available: {e}")

    return _tesseract_available


def preprocess_image(image):
    """Enhance image for better OCR accuracy"""
    try:
        from PIL import ImageEnhance, ImageFilter

        # Convert to grayscale
        image = image.convert("L")

        # Increase contrast
        enhancer = ImageEnhance.Contrast(image)
        image = enhancer.enhance(2.5)

        # Sharpen
        image = image.filter(ImageFilter.SHARPEN)

        # Convert back to RGB for tesseract
        image = image.convert("RGB")

        return image

    except Exception:
        return image


def extract_text_from_image(image) -> str:
    """Extract text from PIL Image using OCR"""

    if not check_tesseract():
        return ""

    try:
        import pytesseract

        pytesseract.pytesseract.tesseract_cmd = (
            TESSERACT_PATH
        )

        # Preprocess for better accuracy
        processed = preprocess_image(image)

        # Try multiple PSM configs
        configs = [
            "--psm 6 --oem 3",
            "--psm 3 --oem 3",
            "--psm 11 --oem 3",
        ]

        best_text = ""
        for config in configs:
            try:
                text = pytesseract.image_to_string(
                    processed,
                    config=config
                ).strip()
                if len(text) > len(best_text):
                    best_text = text
            except Exception:
                continue

        # Clean extracted text
        best_text = " ".join(best_text.split())
        return best_text

    except Exception as e:
        print(f"❌ OCR error: {e}")
        return ""


def download_twilio_image(media_url: str):
    """Download image from Twilio with auth"""
    try:
        from PIL import Image

        response = requests.get(
            media_url,
            auth=(TWILIO_ACCOUNT_SID,
                  TWILIO_AUTH_TOKEN),
            timeout=15
        )
        response.raise_for_status()
        return Image.open(BytesIO(response.content))

    except Exception as e:
        print(f"❌ Image download error: {e}")
        return None


def process_whatsapp_image(
    media_url: str,
    media_type: str
) -> str:
    """Full image processing pipeline"""

    if not media_type.startswith("image/"):
        return ""

    if not check_tesseract():
        print("⚠️  Tesseract not available")
        return ""

    print(f"🖼️  Processing image...")

    image = download_twilio_image(media_url)

    if image is None:
        return ""

    text = extract_text_from_image(image)

    if text and len(text) > 5:
        print(f"✅ Extracted: {text[:100]}")
        return text
    else:
        print("⚠️  No readable text found")
        return ""


def process_local_image(image_path: str) -> str:
    """Process local image file — for testing"""
    try:
        from PIL import Image
        image = Image.open(image_path)
        return extract_text_from_image(image)
    except Exception as e:
        print(f"❌ Local image error: {e}")
        return ""