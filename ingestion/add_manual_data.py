import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.documents import Document

VECTORSTORE_DIR = os.path.join(
    os.path.dirname(__file__),
    "..", "data", "vectorstore"
)

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

# Manual product knowledge to fill data gaps
MANUAL_DATA = [
    # ── C3500 PoE ──────────────────────────────
    {
        "content": (
            "COMMANDO Marshall C3500 Series PoE Budget: "
            "Supports Perpetual PoE/PoE+ IEEE 802.3af/at "
            "15.4W and 30W per port. "
            "PoE budget for 24 port switch is 600W. "
            "PoE budget for 48 port switch is 800W. "
            "Perpetual PoE ensures no power downtime "
            "for network resiliency and high availability. "
            "Suitable for powering IP cameras, wireless APs, "
            "VoIP phones and IoT devices."
        ),
        "product": "C3500",
        "category": "switches",
        "section": "poe-specifications"
    },

    # ── C3500 Models ───────────────────────────
    {
        "content": (
            "COMMANDO Marshall C3500 Series Models: "
            "C3500-24X: 24x10GE SFP+ ports, 2x40G QSFP+ uplinks. "
            "C3500-24X-2G: 24x10GE SFP+ + 2x100G QSFP28 uplinks. "
            "C3500-24X-2C: 24x10GE SFP+ + 2x100G uplinks. "
            "C3500-48T: 48x1GE copper + 4x10GE SFP+ uplinks. "
            "C3500-48P: 48x1GE PoE+ copper + 4x10GE uplinks. "
            "C3500-48X: 48x10GE SFP+ + 4x40G uplinks. "
            "All C3500 models support stacking up to 16 units."
        ),
        "product": "C3500",
        "category": "switches",
        "section": "models"
    },

    # ── C3500 Stacking ─────────────────────────
    {
        "content": (
            "COMMANDO C3500 Series Stacking: "
            "The C3500 series supports physical stacking "
            "of up to 16 switches. "
            "Stack cable length recommended is 50cm only. "
            "Stacking management with active and standby "
            "for stack control with auto numbering. "
            "Hot swap of units in stack without downtime. "
            "All stacked switches managed as single unit "
            "with single IP address. "
            "Stack bandwidth supports high throughput "
            "for enterprise and data center deployments."
        ),
        "product": "C3500",
        "category": "switches",
        "section": "stacking"
    },

    # ── C3500 Data Center ──────────────────────
    {
        "content": (
            "COMMANDO Marshall C3500 Series Data Center: "
            "L3+ Core and Data Center Series Routing Switches. "
            "Designed for enterprise-class core and "
            "aggregation layer data center switches. "
            "Suitable for Security, IoT, Cloud networking. "
            "Supports VRRP, MPLS L2 and L3 VPN, VXLAN, "
            "Segment Routing, BGP, OSPF, IS-IS routing. "
            "Carrier Grade high-performance switching. "
            "Supports HCI Hyper-Converged Infrastructure networks. "
            "Dual power input AC and DC for redundancy."
        ),
        "product": "C3500",
        "category": "switches",
        "section": "datacenter"
    },

    # ── C2000 Complete Overview ────────────────
    {
        "content": (
            "COMMANDO Soldier C2000 Series Overview: "
            "L2+ Access Series Managed Switches. "
            "Fully managed Gigabit Ethernet switches. "
            "Supports Perpetual PoE/PoE+ IEEE 802.3af/at "
            "15.4W and 30W per port. "
            "PoE power budget up to 800W depending on model. "
            "24 port PoE model budget: up to 370W. "
            "48 port PoE model budget: up to 800W. "
            "Best suited for access layer deployments, "
            "enterprise edge, campus networks. "
            "NOT designed for data center core deployment. "
            "Ideal for connecting end devices like "
            "IP cameras, laptops, VoIP phones."
        ),
        "product": "C2000",
        "category": "switches",
        "section": "complete-overview"
    },

    # ── C2000 Models ───────────────────────────
    {
        "content": (
            "COMMANDO C2000 Series Models: "
            "C2000-24T: 24x1GE copper Non-PoE. "
            "C2000-24P: 24x1GE PoE+ up to 370W budget. "
            "C2000-48T: 48x1GE copper Non-PoE. "
            "C2000-48P: 48x1GE PoE+ up to 800W budget. "
            "All models include 4x1GE SFP uplink ports. "
            "Management via Web GUI, CLI, SNMP v1/v2c/v3. "
            "Supports 802.1x authentication, VLAN, QoS. "
            "Stacking: NOT supported on C2000 series. "
            "Switching capacity: up to 104Gbps."
        ),
        "product": "C2000",
        "category": "switches",
        "section": "models"
    },

    # ── C2000 vs C3500 Comparison ──────────────
    {
        "content": (
            "COMMANDO C3500 vs C2000 Comparison: "
            "C3500 is L3+ Core Data Center switch. "
            "C2000 is L2+ Access layer switch. "
            "C3500 supports advanced routing: BGP, OSPF, MPLS, VXLAN. "
            "C2000 supports basic L2+ switching only. "
            "C3500 supports stacking up to 16 units. "
            "C2000 does NOT support stacking. "
            "C3500 PoE budget: 600W or 800W models. "
            "C2000 PoE budget: 370W or 800W models. "
            "C3500 recommended for: Data Center, HCI, Metro, Enterprise core. "
            "C2000 recommended for: Campus access, Edge, SMB networks. "
            "C3500 has higher throughput and more advanced features. "
            "C2000 is simpler and more cost effective for access layer."
        ),
        "product": "C3500",
        "category": "switches",
        "section": "comparison-c2000"
    },

    # ── C3000 Complete Overview ────────────────
    {
        "content": (
            "COMMANDO Soldier C3000 Series Overview: "
            "L3 Aggregation and Access Series Routing Switches. "
            "Available in 24 and 48 port configurations. "
            "Supports PoE/PoE+ IEEE 802.3af/at. "
            "PoE budget: 600W for 24 port model. "
            "PoE budget: 800W for 48 port model. "
            "Supports physical stacking up to 8 units. "
            "Switching capacity: up to 336Gbps. "
            "Suitable for high-end campus and Metro Enterprise networks. "
            "Full software license free for lifetime."
        ),
        "product": "C3000",
        "category": "switches",
        "section": "complete-overview"
    },

    # ── C3000 Routing Protocols ────────────────
    {
        "content": (
            "COMMANDO C3000 Series Routing Protocols: "
            "Supports OSPF Open Shortest Path First routing. "
            "Supports BGP Border Gateway Protocol. "
            "Supports VRRP Virtual Router Redundancy Protocol. "
            "Supports IS-IS Intermediate System routing. "
            "Supports Static routing with BFD support. "
            "Supports RIP Routing Information Protocol. "
            "Supports MPLS L2 and L3 VPN. "
            "Supports VXLAN for overlay networks. "
            "Suitable for enterprise networks: YES. "
            "C3000 designed for Metro and Enterprise "
            "aggregation layer with carrier-grade performance. "
            "Management: Web GUI, CLI via SSH, SNMP v1/v2c/v3, "
            "Zero Touch Provisioning ZTP supported."
        ),
        "product": "C3000",
        "category": "switches",
        "section": "routing-protocols"
    },

    # ── C3000 Models ───────────────────────────
    {
        "content": (
            "COMMANDO C3000 Series Models: "
            "C3000-24T: 24x1GE copper + 4x10GE SFP+ uplinks. "
            "C3000-48T: 48x1GE copper + 4x10GE SFP+ uplinks. "
            "C3000-24P: 24x1GE PoE+ 600W + 4x10GE uplinks. "
            "C3000-48P: 48x1GE PoE+ 800W + 4x10GE uplinks. "
            "C3000-24S: 24xSFP + 4x10GE SFP+ uplinks. "
            "All models support L3 routing features. "
            "Stacking: up to 8 units supported. "
            "Full feature software license free for lifetime."
        ),
        "product": "C3000",
        "category": "switches",
        "section": "models"
    },

    # ── E3000 Complete Overview ────────────────
    {
        "content": (
            "COMMANDO Soldier E3000 Series Overview: "
            "L2+ managed switches for enterprise access layer. "
            "Available in 24 and 48 port configurations. "
            "Supports PoE/PoE+ with up to 600W budget. "
            "Management: Web GUI, CLI, SNMP v1/v2c/v3. "
            "Stacking: NOT supported on E3000 series. "
            "Switching capacity: up to 176Gbps. "
            "RJ45 console port and USB console port. "
            "Mini USB port for management. "
            "System designed for Green and Energy Saving. "
            "Suitable for enterprise access and campus networks."
        ),
        "product": "E3000",
        "category": "switches",
        "section": "complete-overview"
    },

    # ── E1100 PoE ──────────────────────────────
    {
        "content": (
            "COMMANDO E1100 Series PoE Features: "
            "Supports AI PoE Mode with 24 hour auto detection. "
            "Automatically detects abnormal PoE devices "
            "and restarts them automatically. "
            "Supports IEEE 802.3af 15.4W per port. "
            "Supports IEEE 802.3at 30W per port. "
            "PoE budget up to 400W for 48 port model. "
            "Available in 8, 24, and 48 port models. "
            "Fanless design or temperature-controlled FAN. "
            "Suitable for IP cameras, wireless APs, VoIP."
        ),
        "product": "E1100",
        "category": "switches",
        "section": "poe-specifications"
    },
]

def add_manual_data():
    """Add manual knowledge chunks to ChromaDB"""

    print("🧠 Loading embedding model...")
    embeddings = HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True}
    )

    print("📂 Loading existing vector store...")
    vectorstore = Chroma(
        persist_directory=VECTORSTORE_DIR,
        embedding_function=embeddings,
        collection_name="commando_products"
    )

    print(f"   Current vectors: {vectorstore._collection.count()}")

    documents = []

    for item in MANUAL_DATA:
        doc = Document(
            page_content=item["content"],
            metadata={
                "product": item["product"],
                "category": item["category"],
                "source": f"manual/{item['section']}",
                "filename": f"{item['product']}.txt",
                "chunk_id": f"manual_{item['product']}_{item['section']}"
            }
        )

        documents.append(doc)
        print(f"   📝 Adding: {item['product']} — {item['section']}")

    vectorstore.add_documents(documents)

    new_count = vectorstore._collection.count()

    print(f"\n✅ Done! Vectors: {new_count}")
    print(f"   Added: {len(documents)} chunks")

    print("\n🧪 Testing PoE retrieval...")

    results = vectorstore.similarity_search(
        "What is the PoE budget of C3500?", k=3
    )

    for i, r in enumerate(results):
        print(
            f"   Result {i+1}: "
            f"{r.metadata.get('product')} — "
            f"{r.page_content[:80]}"
        )


if __name__ == "__main__":
    add_manual_data()