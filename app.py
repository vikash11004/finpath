"""
app.py — Streamlit Frontend for FinPath AI

Regulatory-Aware Financial Navigation System with RAG-powered Chatbot.

Author : FinPath AI Team
Version: 1.0.0
"""

import streamlit as st
from rag_pipeline import initialize_vector_store, retrieve_context
from llm_service import generate_response_stream

# ---------------------------------------------------------------------------
# Page Configuration
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="FinPath AI",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Custom CSS
# ---------------------------------------------------------------------------
st.markdown(
    """
    <style>
    /* Header styling */
    .main-title {
        font-size: 2.4rem;
        font-weight: 800;
        color: #1a1a2e;
        margin-bottom: 0;
    }
    .subtitle {
        font-size: 1.1rem;
        color: #6c757d;
        margin-top: -8px;
        margin-bottom: 24px;
    }
    /* Suggested action buttons */
    .stButton > button {
        border-radius: 20px;
        font-size: 0.85rem;
        padding: 6px 18px;
    }
    /* Sidebar polish */
    section[data-testid="stSidebar"] > div {
        padding-top: 1.5rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Session State Initialisation
# ---------------------------------------------------------------------------
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []  # list of {"role": ..., "content": ...}
if "vector_store" not in st.session_state:
    st.session_state.vector_store = None
if "selected_product" not in st.session_state:
    st.session_state.selected_product = ""
if "user_profile" not in st.session_state:
    st.session_state.user_profile = ""

# ---------------------------------------------------------------------------
# Load / Build FAISS vector store (cached across reruns)
# ---------------------------------------------------------------------------
@st.cache_resource(show_spinner="Loading knowledge base …")
def get_vector_store():
    """Load or build the FAISS vector store (runs once per session)."""
    return initialize_vector_store()


try:
    st.session_state.vector_store = get_vector_store()
except Exception as e:
    st.error(f"Failed to initialise knowledge base: {e}")
    st.stop()

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    st.image(
        "https://img.icons8.com/fluency/96/bank-building.png",
        width=64,
    )
    st.markdown("## FinPath AI")
    st.caption("Regulatory-Aware Financial Navigation")

    st.divider()

    # Product selection
    product_options = ["", "Savings Account", "Personal Loan", "KYC Verification"]
    selected_product = st.selectbox(
        "📂 Select Financial Product",
        options=product_options,
        index=product_options.index(st.session_state.selected_product)
        if st.session_state.selected_product in product_options
        else 0,
        help="Choose the product you need help with.",
    )
    st.session_state.selected_product = selected_product

    # User profile
    profile_options = ["", "Salaried", "Self-Employed", "Student"]
    user_profile = st.selectbox(
        "👤 Your Profile",
        options=profile_options,
        index=profile_options.index(st.session_state.user_profile)
        if st.session_state.user_profile in profile_options
        else 0,
        help="Helps tailor answers to your situation.",
    )
    st.session_state.user_profile = user_profile

    st.divider()

    # Reset button
    if st.button("🔄 Reset Conversation", use_container_width=True):
        st.session_state.chat_history = []
        st.rerun()

    st.divider()
    st.caption("Built with FAISS · LangChain · Llama 3")

# ---------------------------------------------------------------------------
# Main Panel — Header
# ---------------------------------------------------------------------------
st.markdown('<p class="main-title">🏦 FinPath AI</p>', unsafe_allow_html=True)
st.markdown(
    '<p class="subtitle">Navigate Finance with Clarity</p>',
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Chat History Display
# ---------------------------------------------------------------------------
for msg in st.session_state.chat_history:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# ---------------------------------------------------------------------------
# Suggested Action Buttons (shown when there is chat history)
# ---------------------------------------------------------------------------
def handle_suggestion(suggestion_text: str):
    """Inject a suggested question into the chat flow."""
    product = st.session_state.selected_product
    if not product:
        st.warning("Please select a financial product from the sidebar first.")
        return
    full_query = f"{suggestion_text} for {product}"
    process_query(full_query)


def process_query(query: str):
    """Core query processing: retrieve context → call LLM → display response."""
    product = st.session_state.selected_product

    # Enrich query with product context
    enriched_query = f"{product}: {query}" if product else query

    # Retrieve context from FAISS
    context = retrieve_context(enriched_query, st.session_state.vector_store, k=4)

    # Prepare LLM chat history (exclude current turn)
    llm_history = [
        {"role": m["role"], "content": m["content"]}
        for m in st.session_state.chat_history
    ]

    # Add user message to chat history
    st.session_state.chat_history.append({"role": "user", "content": query})
    with st.chat_message("user"):
        st.markdown(query)

    # Generate and stream assistant response
    with st.chat_message("assistant"):
        response = st.write_stream(
            generate_response_stream(
                user_query=query,
                retrieved_context=context,
                chat_history=llm_history,
                user_profile=st.session_state.user_profile,
                selected_product=product,
            )
        )

    # Persist assistant response
    st.session_state.chat_history.append({"role": "assistant", "content": response})


# Suggestion buttons — show after at least one exchange
if st.session_state.chat_history and st.session_state.selected_product:
    cols = st.columns(3)
    suggestions = [
        ("✅ Check Eligibility", "Check Eligibility"),
        ("📄 View Required Documents", "View Required Documents"),
        ("📋 Explain Process Step-by-Step", "Explain the complete process step-by-step"),
    ]
    for col, (label, text) in zip(cols, suggestions):
        with col:
            if st.button(label, key=f"sug_{label}", use_container_width=True):
                handle_suggestion(text)

# ---------------------------------------------------------------------------
# Chat Input
# ---------------------------------------------------------------------------
user_input = st.chat_input("Ask about a financial product or process …")

if user_input:
    if not st.session_state.selected_product:
        st.warning(
            "⚠️ Please select a financial product from the sidebar before asking a question."
        )
    else:
        process_query(user_input)
