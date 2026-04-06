import os
from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document


SCRAPED_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "scraped")

# Minimum file size to be considered valid (bytes)
MIN_FILE_SIZE = 5000

# Phrases that indicate bad/empty content
JUNK_PHRASES = [
    "error loading content",
    "failed to load cli gui datasheets",
    "don't have an account",
    "partner program",
    "partner application",
    "schedule meeting",
    "subscribe for latest",
    "privacy policy"
]


def is_valid_file(filepath: str) -> bool:
    """Check if file has enough real content"""
    size = os.path.getsize(filepath)
    if size < MIN_FILE_SIZE:
        return False
    return True


def clean_document_text(text: str) -> str:
    """Remove junk lines from document text"""
    lines = text.split("\n")
    cleaned = []

    skip_exact = [
        "Support", "Downloads", "Partners", "Gallery",
        "Company", "Product Overview", "Features and Benefits",
        "Software", "Hardware", "Specifications",
        "Ordering Information", "Support and Warranty",
        "News", "Catalog", "Warranty", "Tech Support"
    ]

    for line in lines:
        line = line.strip()

        # Skip short lines
        if len(line) < 10:
            continue

        # Skip exact navigation items
        if line in skip_exact:
            continue

        # Skip junk phrases
        if any(junk in line.lower() for junk in JUNK_PHRASES):
            continue

        cleaned.append(line)

    return "\n".join(cleaned)


def load_documents() -> list[Document]:
    """Load only valid text files"""

    all_documents = []

    print("📂 Loading scraped files...")
    print(f"   Minimum file size: {MIN_FILE_SIZE} bytes\n")

    for root, dirs, files in os.walk(SCRAPED_DIR):
        for filename in files:
            if not filename.endswith(".txt"):
                continue

            filepath = os.path.join(root, filename)

            # Skip small/bad files
            if not is_valid_file(filepath):
                print(f"   ⏭️  Skipped (too small): {filename} "
                      f"({os.path.getsize(filepath)} bytes)")
                continue

            try:
                parts = filepath.replace("\\", "/").split("/")
                category = parts[-2]
                product = filename.replace(".txt", "")

                loader = TextLoader(filepath, encoding="utf-8")
                docs = loader.load()

                for doc in docs:
                    # Clean the text
                    doc.page_content = clean_document_text(doc.page_content)
                    doc.metadata = {
                        "source": filepath,
                        "product": product,
                        "category": category,
                        "filename": filename
                    }

                # Only add if still has content after cleaning
                if docs and len(docs[0].page_content) > 200:
                    all_documents.extend(docs)
                    size = os.path.getsize(filepath)
                    print(f"   ✅ Loaded: {category}/{product} "
                          f"({size} bytes)")
                else:
                    print(f"   ⏭️  Skipped (empty after cleaning): {filename}")

            except Exception as e:
                print(f"   ❌ Failed: {filename}: {e}")

    print(f"\n📄 Total valid documents loaded: {len(all_documents)}")
    return all_documents


def chunk_documents(documents: list[Document]) -> list[Document]:
    """Split documents into chunks"""

    print("\n✂️  Chunking documents...")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=100,
        separators=["\n\n", "\n", ". ", " ", ""]
    )

    chunks = splitter.split_documents(documents)

    # Filter out chunks that still contain junk
    clean_chunks = []
    for i, chunk in enumerate(chunks):
        content = chunk.page_content.lower()
        if any(junk in content for junk in JUNK_PHRASES):
            continue
        if len(chunk.page_content.strip()) < 50:
            continue

        chunk.metadata["chunk_id"] = i
        chunk.metadata["chunk_size"] = len(chunk.page_content)
        clean_chunks.append(chunk)

    print(f"✅ Total chunks created: {len(clean_chunks)}")
    print(f"📊 Average chunk size: "
          f"{sum(len(c.page_content) for c in clean_chunks) // len(clean_chunks)} chars")

    return clean_chunks


def preview_chunks(chunks: list[Document], n: int = 3):
    """Preview first n chunks"""

    print(f"\n👀 Preview of first {n} chunks:")
    print("=" * 60)

    for i, chunk in enumerate(chunks[:n]):
        print(f"\nChunk {i+1}:")
        print(f"Product  : {chunk.metadata.get('product')}")
        print(f"Category : {chunk.metadata.get('category')}")
        print(f"Size     : {chunk.metadata.get('chunk_size')} chars")
        print(f"Content  :\n{chunk.page_content[:300]}")
        print("-" * 60)


def run_loader() -> list[Document]:
    """Main function"""

    documents = load_documents()

    if not documents:
        print("❌ No valid documents found.")
        return []

    chunks = chunk_documents(documents)
    preview_chunks(chunks)

    return chunks


if __name__ == "__main__":
    run_loader()    