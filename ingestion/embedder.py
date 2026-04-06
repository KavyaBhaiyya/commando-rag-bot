import os
import sys
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.documents import Document

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from ingestion.pdf_loader import run_loader

# Where ChromaDB will persist data
VECTORSTORE_DIR = os.path.join(
    os.path.dirname(__file__), "..", "data", "vectorstore"
)

# Embedding model — runs locally, no API needed
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


def get_embeddings():
    """Load the embedding model"""
    print("🧠 Loading embedding model...")
    print(f"   Model: {EMBEDDING_MODEL}")
    print("   (First run downloads ~90MB — please wait)\n")

    embeddings = HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True}
    )

    print("✅ Embedding model loaded\n")
    return embeddings


def build_vectorstore(chunks: list[Document], embeddings) -> Chroma:
    """Build ChromaDB from document chunks"""

    print(f"🗄️  Building vector store...")
    print(f"   Chunks to embed: {len(chunks)}")
    print(f"   Storage location: {VECTORSTORE_DIR}")
    print("   (This may take 2-5 minutes...)\n")

    os.makedirs(VECTORSTORE_DIR, exist_ok=True)

    # Build ChromaDB — this embeds all chunks and stores them
    vectorstore = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=VECTORSTORE_DIR,
        collection_name="commando_products"
    )

    print(f"✅ Vector store built successfully!")
    print(f"📊 Total vectors stored: {vectorstore._collection.count()}")

    return vectorstore


def load_vectorstore(embeddings) -> Chroma:
    """Load existing ChromaDB from disk"""

    print("📂 Loading existing vector store...")

    vectorstore = Chroma(
        persist_directory=VECTORSTORE_DIR,
        embedding_function=embeddings,
        collection_name="commando_products"
    )

    count = vectorstore._collection.count()
    print(f"✅ Loaded vector store with {count} vectors")

    return vectorstore


def test_retrieval(vectorstore: Chroma):
    """Test that retrieval works correctly"""

    print("\n🧪 Testing retrieval...")
    print("=" * 60)

    test_queries = [
        "What is the C3500 switch?",
        "Which switches support stacking?",
        "What are the PoE features of C2000?"
    ]

    for query in test_queries:
        print(f"\n❓ Query: {query}")

        results = vectorstore.similarity_search(query, k=2)

        for i, doc in enumerate(results):
            print(f"\n   Result {i+1}:")
            print(f"   Product : {doc.metadata.get('product')}")
            print(f"   Content : {doc.page_content[:200]}...")

        print("-" * 60)


def run_embedder():
    """Main function — build complete vector store"""

    print("🚀 Starting embedding pipeline...\n")

    # Check if vectorstore already exists
    if os.path.exists(VECTORSTORE_DIR) and \
       os.listdir(VECTORSTORE_DIR):
        print("⚠️  Vector store already exists.")
        choice = input("   Rebuild? (y/n): ").strip().lower()

        if choice != "y":
            embeddings = get_embeddings()
            vectorstore = load_vectorstore(embeddings)
            test_retrieval(vectorstore)
            return vectorstore

    # Load and chunk documents
    chunks = run_loader()

    if not chunks:
        print("❌ No chunks to embed. Run scraper first.")
        return None

    # Get embedding model
    embeddings = get_embeddings()

    # Build vector store
    vectorstore = build_vectorstore(chunks, embeddings)

    # Test it works
    test_retrieval(vectorstore)

    print("\n✅ Phase 4 Complete — Vector store ready!")
    return vectorstore


if __name__ == "__main__":
    run_embedder()