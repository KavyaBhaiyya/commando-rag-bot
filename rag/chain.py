import os
import sys
from dotenv import load_dotenv

load_dotenv()
sys.path.append(
    os.path.dirname(os.path.dirname(__file__))
)

from langchain_groq import ChatGroq
from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from rag.retriever import (
    get_retriever,
    get_vectorstore_instance,
    smart_retrieve
)

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

OUT_OF_DOMAIN_KEYWORDS = [
    "weather", "stock", "share price", "news",
    "sports", "chatgpt", "openai", "google",
    "amazon", "netflix", "movie", "film",
    "cricket", "football", "ipl", "match",
    "politics", "election", "vote",
    "recipe", "food", "cook", "travel", "hotel",
    "music", "song", "fashion", "clothing",
    "bitcoin", "crypto", "forex", "investment",
    "covid", "medicine", "doctor", "hospital",
    "exam", "university", "school",
    "instagram", "facebook", "twitter",
    "pasta", "pizza", "burger", "restaurant",
    "iphone", "samsung", "android", "laptop",
    "flight", "book a", "booking",
]

OUT_OF_DOMAIN_REPLY = (
    "I am specifically trained for "
    "*COMMANDO Networks* products only.\n\n"
    "I cannot help with that topic.\n\n"
    "*I can help you with:*\n"
    "• Switch specifications and models\n"
    "• PoE capabilities and budget\n"
    "• Stacking features\n"
    "• Routing and switching protocols\n"
    "• Product comparisons\n\n"
    "What would you like to know?"
)

FOLLOWUP_MAP = {
    "stacking": [
        "Would you like to know the recommended "
        "cable length for stacking?",
        "Shall I explain hot-swap capability "
        "in the stack?",
        "Would you like to know stack management "
        "and single IP address handling?",
        "Shall I explain active and standby "
        "stack control mechanism?"
    ],
    "poe": [
        "Would you like to know which models "
        "have the highest PoE budget?",
        "Shall I explain perpetual PoE "
        "and its benefits?",
        "Would you like to know how many "
        "IP cameras can be powered per switch?",
        "Shall I compare PoE budget across "
        "different COMMANDO models?"
    ],
    "model": [
        "Would you like to compare this with "
        "another product?",
        "Shall I explain the uplink port options?",
        "Would you like to know which model "
        "suits your specific use case?",
        "Shall I explain the difference between "
        "PoE and Non-PoE variants?"
    ],
    "security": [
        "Would you like to know about "
        "802.1x port authentication setup?",
        "Shall I explain DoS protection features?",
        "Would you like to know about "
        "MAC address attack prevention?",
        "Shall I explain RADIUS vs TACACS+ "
        "for enterprise login?"
    ],
    "routing": [
        "Would you like to know about "
        "OSPF configuration support?",
        "Shall I explain VRRP load balancing?",
        "Would you like to know about "
        "MPLS VPN capabilities?",
        "Shall I explain BGP support details?"
    ],
    "management": [
        "Would you like to know about "
        "Zero Touch Provisioning setup?",
        "Shall I explain SNMP v3 monitoring?",
        "Would you like to know about "
        "remote CLI access via SSH?",
        "Shall I explain web GUI capabilities?"
    ],
    "comparison": [
        "Would you like a detailed spec "
        "comparison table?",
        "Shall I explain which is better "
        "for your specific use case?",
        "Would you like to know about "
        "throughput differences?",
        "Shall I compare stacking capabilities "
        "of both products?"
    ],
    "recommendation": [
        "Would you like to know the PoE "
        "budget available in this model?",
        "Shall I explain stacking for "
        "expanding port capacity?",
        "Would you like to compare with "
        "another COMMANDO product?",
        "Shall I explain management options "
        "for this recommended switch?"
    ],
    "default": [
        "Would you like to know about "
        "PoE capabilities?",
        "Shall I explain the stacking features?",
        "Would you like to compare this "
        "with another model?",
        "Shall I explain management options?"
    ]
}


def get_llm():
    return ChatGroq(
        api_key=GROQ_API_KEY,
        model_name="llama-3.3-70b-versatile",
        temperature=0.1,
        max_tokens=700
    )


def format_docs(docs: list[Document]) -> str:
    formatted = []
    for i, doc in enumerate(docs):
        product = doc.metadata.get(
            "product", "Unknown"
        )
        category = doc.metadata.get(
            "category", "Unknown"
        )
        formatted.append(
            f"[Source {i+1} — {category}/{product}]\n"
            f"{doc.page_content}"
        )
    return "\n\n".join(formatted)


def is_out_of_domain(question: str) -> bool:
    q = question.lower()
    return any(
        kw in q for kw in OUT_OF_DOMAIN_KEYWORDS
    )


def get_followup(
    answer: str,
    product: str,
    intent: str = "new_query",
    last_followup: str = ""
) -> str:
    a = answer.lower()

    if "compare" in intent or any(
        w in a for w in ["vs", "versus", "compared"]
    ):
        pool = FOLLOWUP_MAP["comparison"]
    elif any(
        w in a for w in
        ["recommend", "suggest", "should choose",
         "best for", "suitable for"]
    ):
        pool = FOLLOWUP_MAP["recommendation"]
    elif any(
        w in a for w in
        ["stack", "stacking", "stack cable",
         "16 switch", "hot swap"]
    ):
        pool = FOLLOWUP_MAP["stacking"]
    elif any(
        w in a for w in
        ["poe", "power over ethernet",
         "watt", "budget", "600", "800",
         "15.4", "30w"]
    ):
        pool = FOLLOWUP_MAP["poe"]
    elif any(
        w in a for w in
        ["model", "variant", "24 port",
         "48 port", "sfp", "series",
         "c3500-", "c3000-"]
    ):
        pool = FOLLOWUP_MAP["model"]
    elif any(
        w in a for w in
        ["security", "radius", "tacacs",
         "802.1x", "dos", "acl",
         "authentication"]
    ):
        pool = FOLLOWUP_MAP["security"]
    elif any(
        w in a for w in
        ["ospf", "bgp", "vrrp", "mpls",
         "routing", "vlan", "protocol",
         "segment routing", "ztp",
         "zero touch"]
    ):
        pool = FOLLOWUP_MAP["routing"]
    elif any(
        w in a for w in
        ["gui", "cli", "snmp", "ztp",
         "management", "console", "ssh"]
    ):
        pool = FOLLOWUP_MAP["management"]
    else:
        pool = FOLLOWUP_MAP["default"]

    selected = pool[0]
    for candidate in pool:
        if candidate.lower() != last_followup.lower():
            selected = candidate
            break

    if product:
        selected = selected.replace(
            "this product", f"the *{product}*"
        ).replace(
            "this switch", f"the *{product}*"
        ).replace(
            "this series", f"the *{product}* series"
        ).replace(
            "this model", f"the *{product}*"
        )

    return selected


def build_rag_chain():
    retriever = get_retriever()
    llm = get_llm()

    new_query_system = (
        "You are a professional technical assistant "
        "for COMMANDO Networks products.\n\n"
        "STRICT RULES:\n"
        "- Answer ONLY from the provided context\n"
        "- If info not in context say: "
        "I dont have that specific information "
        "for [product name]\n"
        "- NEVER hallucinate or assume specs\n"
        "- NEVER mix product details between models\n"
        "- Always clearly state which product "
        "you are referring to\n\n"
        "RECOMMENDATION AND USE-CASE HANDLING:\n"
        "- For IoT/smart building queries: "
        "recommend C3500 — it supports IoT, "
        "Security, Cloud networking, "
        "stacking and enterprise-class features\n"
        "- For capacity queries (users/devices): "
        "reason from specs: "
        "C3500 48 ports x 16 stack = 768 ports max, "
        "C3000 48 ports x 8 stack = 384 ports max\n"
        "- For ZTP queries: C3500 and C3000 "
        "support Zero Touch Provisioning\n"
        "- Give specific recommendation "
        "with clear reasoning\n\n"
        "RESPONSE FORMAT:\n"
        "- Start directly with the answer\n"
        "- Use bullet points\n"
        "- Use *bold* for product names "
        "and key specs\n"
        "- Max 2 section headers as *Header*\n"
        "- Keep response under 180 words\n"
        "- Do NOT say Great question "
        "Sure Certainly\n"
        "- Do NOT repeat the question back\n"
        "- Do NOT end with a follow-up question\n\n"
        "SOURCE DISCIPLINE:\n"
        "- Only reference products explicitly "
        "in question\n"
        "- For pronoun queries, only reference "
        "the locked product from conversation\n"
        "- Never mention unrelated products\n\n"
        "Context:\n{context}"
    )

    continuation_system = (
        "You are continuing a conversation about "
        "COMMANDO Networks products.\n\n"
        "The user confirmed or asked to continue "
        "the previous topic.\n\n"
        "CRITICAL RULES:\n"
        "- Stay on EXACTLY the same product "
        "from conversation history\n"
        "- If a follow-up question was shown, "
        "answer THAT question now\n"
        "- Provide NEW information not yet mentioned\n"
        "- NEVER repeat information already given\n"
        "- NEVER introduce unrelated products\n"
        "- NEVER show the same follow-up question "
        "that was just shown\n\n"
        "RESPONSE FORMAT:\n"
        "- Continue naturally from previous answer\n"
        "- Use bullet points\n"
        "- Use *bold* for key specs\n"
        "- Under 180 words\n"
        "- Do NOT end with a follow-up question\n\n"
        "Context:\n{context}"
    )

    new_query_prompt = ChatPromptTemplate.from_messages([
        ("system", new_query_system),
        ("human", (
            "Conversation History:\n"
            "{chat_history}\n\n"
            "Question: {question}\n\n"
            "Answer directly and accurately:"
        ))
    ])

    continuation_prompt = ChatPromptTemplate.from_messages([
        ("system", continuation_system),
        ("human", (
            "Conversation History:\n"
            "{chat_history}\n\n"
            "Previous follow-up shown to user: "
            "{pending_followup}\n\n"
            "User replied: {question}\n\n"
            "Continue with relevant new information:"
        ))
    ])

    return (
        retriever, llm,
        new_query_prompt,
        continuation_prompt
    )


def ask_question(
    retriever,
    llm,
    new_query_prompt,
    continuation_prompt,
    question: str,
    chat_history: str = "",
    last_topic: str = "",
    intent: str = "new_query",
    pending_followup: str = "",
    last_followup: str = ""
) -> dict:

    # Block out-of-domain
    if is_out_of_domain(question):
        return {
            "answer": OUT_OF_DOMAIN_REPLY,
            "sources": [],
            "docs_retrieved": 0,
            "enriched_question": question,
            "followup": "",
            "intent": intent
        }

    # Choose prompt
    if intent in ["confirmation", "expansion"]:
        active_prompt = continuation_prompt
    else:
        active_prompt = new_query_prompt

    # ── SMART RETRIEVAL WITH ENTITY LOCK ───────
    vectorstore = get_vectorstore_instance()

    is_comparison = any(
        word in question.lower()
        for word in [
            "compare", "difference", "vs",
            "versus", "better", "choose between",
            "which one", "should i choose",
            "recommend"
        ]
    )

    if is_comparison:
        # For comparisons — use standard retrieval
        docs = vectorstore.max_marginal_relevance_search(
            question, k=6, fetch_k=15,
            lambda_mult=0.6
        )
    else:
        # Use smart retrieval with entity lock
        docs = smart_retrieve(
            vectorstore=vectorstore,
            question=question,
            locked_product=last_topic,
            intent=intent,
            k=5
        )

    context = format_docs(docs)

    # Build prompt inputs
    prompt_inputs = {
        "context": context,
        "chat_history": chat_history,
        "question": question,
    }

    if intent in ["confirmation", "expansion"]:
        prompt_inputs["pending_followup"] = (
            pending_followup
            if pending_followup
            else "No specific follow-up pending"
        )

    formatted_prompt = active_prompt.format_messages(
        **prompt_inputs
    )

    response = llm.invoke(formatted_prompt)
    answer = response.content

    if not answer or len(answer.strip()) < 20:
        answer = (
            "I dont have enough information "
            "to answer that specifically.\n\n"
            "*Try asking about:*\n"
            "• Product specs or models\n"
            "• PoE or stacking features\n"
            "• Switch comparisons"
        )

    followup = get_followup(
        answer, last_topic, intent, last_followup
    )

    # ── SOURCE DISCIPLINE ──────────────────────
    if is_comparison:
        sources = list(set([
            f"{d.metadata.get('category')}/"
            f"{d.metadata.get('product')}"
            for d in docs
        ]))
    elif last_topic and intent in [
        "confirmation", "expansion", "continuation"
    ]:
        # ONLY show locked product as source
        sources = [f"switches/{last_topic}"]
    else:
        asked_products = []
        for product in [
            "C3500", "C3000", "C2000", "E3000",
            "E2000", "E1100", "E300", "E100"
        ]:
            if product.lower() in question.lower():
                asked_products.append(product)

        if asked_products:
            sources = [
                f"switches/{p}"
                for p in asked_products
            ]
        else:
            sources = list(set([
                f"{d.metadata.get('category')}/"
                f"{d.metadata.get('product')}"
                for d in docs[:2]
            ]))

    return {
        "answer": answer,
        "sources": sources,
        "docs_retrieved": len(docs),
        "enriched_question": question,
        "followup": followup,
        "intent": intent
    }