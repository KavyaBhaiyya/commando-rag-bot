import re

INTRO_PATTERNS = [
    r"^introduction to.*\n?",
    r"^here is.*information.*\n?",
    r"^here's.*information.*\n?",
    r"^below is.*information.*\n?",
    r"^the following.*\n?",
    r"^let me.*explain.*\n?",
    r"^sure[,!].*\n?",
    r"^certainly[,!].*\n?",
    r"^of course[,!].*\n?",
    r"^great question.*\n?",
    r"^absolutely[,!].*\n?",
    r"^definitely[,!].*\n?",
    r"^glad you asked.*\n?",
    r"^happy to help.*\n?",
]

FOLLOWUP_NOISE_PATTERNS = [
    r"\n+would you like to know more.*\??$",
    r"\n+do you want.*more.*\??$",
    r"\n+is there anything.*\??$",
    r"\n+what would you like to know.*\??$",
    r"\n+would you like.*details.*\??$",
    r"\n+are you interested in.*\??$",
    r"\n+shall i.*\??$",
    r"\n+do you have.*questions.*\??$",
    r"\n+feel free to ask.*$",
    r"\n+let me know if.*$",
    r"\n+hope this helps.*$",
    r"\n+i hope.*helped.*$",
    r"\n+please.*let me know.*$",
]


def remove_intros(text: str) -> str:
    """Remove AI filler intro sentences"""
    for pattern in INTRO_PATTERNS:
        text = re.sub(
            pattern, "",
            text,
            flags=re.IGNORECASE | re.MULTILINE
        )
    return text.strip()


def remove_followup_noise(text: str) -> str:
    """Remove LLM-generated follow-up noise"""
    for pattern in FOLLOWUP_NOISE_PATTERNS:
        text = re.sub(
            pattern, "",
            text,
            flags=re.IGNORECASE | re.MULTILINE
        )
    return text.strip()


def fix_headers(text: str) -> str:
    """
    Convert markdown headers to WhatsApp bold.
    Limit to max 2 headers.
    """
    lines = text.split("\n")
    header_count = 0
    cleaned = []

    for line in lines:
        if re.match(r"^#{1,3}\s", line):
            header_text = re.sub(
                r"^#{1,3}\s*", "", line
            ).strip()
            if header_count < 2:
                cleaned.append(f"*{header_text}*")
                header_count += 1
        else:
            cleaned.append(line)

    return "\n".join(cleaned)


def fix_bullets(text: str) -> str:
    """Standardize all bullet styles"""
    # Convert **bold** to *bold*
    text = re.sub(
        r'\*\*(.*?)\*\*', r'*\1*', text
    )
    # Standardize bullet points
    text = re.sub(r'\n\* ', '\n• ', text)
    text = re.sub(r'\n- ', '\n• ', text)
    text = re.sub(r'\n\d+\. ', '\n• ', text)
    return text


def trim_length(
    text: str,
    max_chars: int = 900
) -> str:
    """Trim to WhatsApp-friendly length"""
    if len(text) <= max_chars:
        return text

    trimmed = text[:max_chars]
    last_break = max(
        trimmed.rfind(".\n"),
        trimmed.rfind(". "),
        trimmed.rfind("• ")
    )

    if last_break > 500:
        trimmed = trimmed[:last_break + 1]

    return (
        trimmed.strip()
        + "\n\n_Reply *more* for full details_"
    )


def add_sources(
    text: str,
    sources: list
) -> str:
    """Add clean source attribution"""
    if not sources:
        return text

    products = []
    for source in sources:
        product = source.split("/")[-1]
        if product not in products:
            products.append(product)

    if products and len(products) <= 3:
        text += f"\n\n_Source: {', '.join(products)}_"

    return text


def add_followup(
    text: str,
    followup: str
) -> str:
    """Add contextual follow-up suggestion"""
    if followup and len(followup.strip()) > 10:
        text += f"\n\n💡 _{followup}_"
    return text


def format_whatsapp_response(
    answer: str,
    sources: list = None,
    followup: str = ""
) -> str:
    """
    Complete WhatsApp formatting pipeline.

    Steps:
    1. Remove AI intro filler
    2. Fix markdown headers → WhatsApp bold
    3. Remove LLM follow-up noise
    4. Fix bullet points
    5. Clean blank lines
    6. Trim to 900 chars max
    7. Add sources
    8. Add curated follow-up question
    """
    formatted = answer.strip()

    # Step 1
    formatted = remove_intros(formatted)

    # Step 2
    formatted = fix_headers(formatted)

    # Step 3
    formatted = remove_followup_noise(formatted)

    # Step 4
    formatted = fix_bullets(formatted)

    # Step 5
    formatted = re.sub(r'\n{3,}', '\n\n', formatted)

    # Step 6
    formatted = trim_length(formatted, 900)

    # Step 7
    formatted = add_sources(formatted, sources or [])

    # Step 8
    formatted = add_followup(formatted, followup)

    return formatted