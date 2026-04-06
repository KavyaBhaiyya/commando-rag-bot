import os
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings

VECTORSTORE_DIR = os.path.join(
    os.path.dirname(__file__),
    "..", "data", "vectorstore"
)

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

ENTERPRISE_PRODUCTS = ["C3500", "C3000"]

ENTERPRISE_KEYWORDS = [
    "ztp", "zero touch", "mpls", "vxlan",
    "segment routing", "bgp", "data center",
    "enterprise", "hci", "hyper-converged",
    "iot", "smart building", "campus core",
    "carrier grade", "aggregation"
]

_vectorstore = None
_embeddings = None


def get_embeddings():
    global _embeddings
    if _embeddings is None:
        _embeddings = HuggingFaceEmbeddings(
            model_name=EMBEDDING_MODEL,
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True}
        )
    return _embeddings


def get_vectorstore_instance() -> Chroma:
    """
    Singleton vectorstore — created once,
    reused on every call. Prevents reload
    overhead and embedding drift.
    """
    global _vectorstore
    if _vectorstore is None:
        print("Initializing vectorstore singleton...")
        _vectorstore = Chroma(
            persist_directory=VECTORSTORE_DIR,
            embedding_function=get_embeddings(),
            collection_name="commando_products"
        )
        count = _vectorstore._collection.count()
        print(f"Vectorstore ready — {count} vectors")
    return _vectorstore


def get_retriever():
    """Standard retriever for startup"""
    print("Loading vector store...")
    vs = get_vectorstore_instance()
    retriever = vs.as_retriever(
        search_type="mmr",
        search_kwargs={
            "k": 5,
            "fetch_k": 15,
            "lambda_mult": 0.7
        }
    )
    count = vs._collection.count()
    print(f"Retriever ready — {count} vectors loaded")
    return retriever


def force_product_fetch(
    vectorstore: Chroma,
    question: str,
    product: str,
    k: int = 5
) -> list:
    """
    DIRECT metadata filter — bypasses semantic
    ranking entirely. Gets docs ONLY for the
    specified product using ChromaDB where clause.
    This is the true entity lock — semantic
    similarity cannot override it.
    """
    try:
        results = vectorstore._collection.query(
            query_texts=[question],
            n_results=k,
            where={"product": product}
        )

        if not results or not results["documents"]:
            return []

        # Convert raw results to Document objects
        from langchain_core.documents import Document
        docs = []
        documents = results["documents"][0]
        metadatas = results["metadatas"][0]

        for text, meta in zip(documents, metadatas):
            docs.append(
                Document(
                    page_content=text,
                    metadata=meta
                )
            )

        print(
            f"Force fetch: {len(docs)} docs "
            f"for {product}"
        )
        return docs

    except Exception as e:
        print(f"Force fetch error: {e}")
        return []


def retrieve_with_entity_lock(
    vectorstore: Chroma,
    question: str,
    locked_product: str,
    k: int = 5
) -> list:
    """
    STRICT ENTITY LOCK:
    Step 1: Force fetch locked product docs
            using metadata filter (not semantic)
    Step 2: If enough found → return ONLY those
    Step 3: If not enough → semantic search
            but filter results to locked product
    Step 4: Last resort → semantic with priority
    """
    # Step 1: Direct metadata filter
    locked_docs = force_product_fetch(
        vectorstore, question, locked_product, k
    )

    if len(locked_docs) >= 2:
        print(
            f"Entity lock SUCCESS: "
            f"{len(locked_docs)} docs for "
            f"{locked_product}"
        )
        return locked_docs[:k]

    # Step 2: Broader semantic then filter
    print(
        f"Force fetch insufficient "
        f"({len(locked_docs)}), "
        f"trying semantic filter..."
    )

    all_docs = vectorstore.max_marginal_relevance_search(
        question,
        k=25,
        fetch_k=40,
        lambda_mult=0.5
    )

    filtered = [
        d for d in all_docs
        if d.metadata.get(
            "product", ""
        ).lower() == locked_product.lower()
    ]

    if filtered:
        print(
            f"Semantic filter: "
            f"{len(filtered)} docs for "
            f"{locked_product}"
        )
        return filtered[:k]

    # Step 3: Last resort — return ONLY locked docs
    # NEVER return other product docs
    # Entity lock is absolute — no cross-product fallback
    print(
        f"Warning: minimal data for "
        f"{locked_product} — "
        f"returning partial locked results only"
    )
    return locked_docs  # May be empty — that is correct
    


def retrieve_with_enterprise_priority(
    vectorstore: Chroma,
    question: str,
    k: int = 5
) -> list:
    """Prioritize C3500/C3000 for enterprise queries"""
    all_docs = vectorstore.max_marginal_relevance_search(
        question,
        k=15,
        fetch_k=25,
        lambda_mult=0.6
    )

    enterprise_docs = [
        d for d in all_docs
        if d.metadata.get(
            "product", ""
        ).upper() in ENTERPRISE_PRODUCTS
    ]

    other_docs = [
        d for d in all_docs
        if d.metadata.get(
            "product", ""
        ).upper() not in ENTERPRISE_PRODUCTS
    ]

    if enterprise_docs:
        return (enterprise_docs + other_docs)[:k]
    return all_docs[:k]


def smart_retrieve(
    vectorstore: Chroma,
    question: str,
    locked_product: str = "",
    intent: str = "new_query",
    k: int = 5
) -> list:
    """
    Master retrieval with entity lock.

    Decision:
    1. Follow-up intents → STRICT entity lock
    2. Pronoun in question + locked product
       → STRICT entity lock
    3. Enterprise keyword → enterprise priority
    4. Default → standard MMR
    """
    q_lower = question.lower()

    has_pronoun = any(
        p in f" {q_lower} "
        for p in [
            " it ", " its ", " they ",
            " those ", " that ", " these ",
            " this ", " the same ",
            "in it", "for it", "of it",
            "for those", "those switches",
            "that switch", "for it?",
            "of those", "in those"
        ]
    )

    # STRICT LOCK conditions
    should_lock = (
        locked_product and (
            intent in [
                "confirmation", "expansion"
            ] or has_pronoun
        )
    )

    if should_lock:
        print(
            f"STRICT LOCK: {locked_product} "
            f"(pronoun={has_pronoun}, "
            f"intent={intent})"
        )
        return retrieve_with_entity_lock(
            vectorstore, question,
            locked_product, k
        )

    # Enterprise detection
    is_enterprise_q = any(
        kw in q_lower
        for kw in ENTERPRISE_KEYWORDS
    )

    if is_enterprise_q and not locked_product:
        print("Enterprise priority retrieval")
        return retrieve_with_enterprise_priority(
            vectorstore, question, k
        )

    # Standard retrieval
    return vectorstore.max_marginal_relevance_search(
        question,
        k=k,
        fetch_k=15,
        lambda_mult=0.7
    )