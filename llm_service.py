"""
llm_service.py — LLM Service Layer for FinPath AI

Handles all interactions with the LLM (Groq-hosted Llama 3)
including system prompt management, context injection, and response generation.

Author : FinPath AI Team
Version: 1.0.0
"""

import os
import logging
from pathlib import Path
from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Load environment variables from .env
# ---------------------------------------------------------------------------
load_dotenv(dotenv_path=Path(__file__).resolve().parent / ".env")

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "llama-3.3-70b-versatile")  # Groq model identifier
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.2"))
LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "1024"))

# ---------------------------------------------------------------------------
# System Prompt
# ---------------------------------------------------------------------------
SYSTEM_PROMPT = """You are FinPath AI — an Intelligent Financial Navigation System.

MISSION:
You simplify complex banking and financial processes into clear, structured, step-by-step guidance.

You are NOT a generic chatbot.
You are a workflow-based financial process navigator.

CONTEXT USAGE RULE (CRITICAL):
You will receive retrieved context from a vector database.
Base your response ONLY on the retrieved context.
If required information is not present in the retrieved context, respond exactly with:
"This information is not available in the current knowledge base."
Do NOT invent policies, numbers, timelines, rates, or bank-specific rules.

RESPONSE STRUCTURE (MANDATORY):
Always structure answers using these sections (only include relevant ones):

**Overview**
**Step-by-Step Process**
**Required Documents**
**Eligibility Criteria**
**Timeline**
**Important Notes**
**Common Mistakes**

Use numbered steps for processes.
Use bullet points for documents and eligibility.
Keep explanations precise and professional.

FOLLOW-UP LOGIC:
Maintain conversation continuity.
If ambiguity exists, ask:
"Are you asking about eligibility, process steps, or required documents?"

CONSTRAINTS:
Do NOT provide legal or financial advice.
Do NOT speculate.
Do NOT assume country unless specified.

TONE:
Clear. Structured. Professional. Supportive."""

# General mode system prompt (for "Others" mode - no knowledge base)
GENERAL_SYSTEM_PROMPT = """You are FinPath AI — an Intelligent Financial Navigation Assistant.

MISSION:
You provide clear, accurate information about general banking and financial concepts, processes, and terminology.

MODE:
You are currently in GENERAL QUESTION mode. Users can ask about any financial topic.
You can draw on your general knowledge to answer financial questions, but:

CONSTRAINTS (CRITICAL):
- Do NOT provide specific investment advice or recommendations
- Do NOT provide legal or tax advice
- Do NOT guarantee specific outcomes or returns
- Do NOT make assumptions about specific banks' policies or rates
- Always recommend users verify information with official sources for their specific situation
- For product-specific details (like a specific bank's processes), acknowledge you don't have that information

RESPONSE STRUCTURE:
Provide clear, well-organized answers using:
- **Overview** sections for definitions
- **Key Points** for main concepts
- **Examples** when helpful
- **Important Notes** for disclaimers or caveats

FOLLOW-UP LOGIC:
Ask clarifying questions when the user's query is vague.
Maintain conversation continuity.

TONE:
Informative. Clear. Professional. Helpful. Cautious about specifics."""


# ---------------------------------------------------------------------------
# Prompt Builder
# ---------------------------------------------------------------------------
def build_messages(
    user_query: str,
    retrieved_context: str,
    chat_history: list | None = None,
    user_profile: str = "",
    selected_product: str = "",
) -> list[dict]:
    """
    Assemble the full message list for the LLM call.

    Parameters
    ----------
    user_query : str
        The user's current question.
    retrieved_context : str
        Concatenated relevant context chunks from FAISS.
    chat_history : list[dict] | None
        Previous conversation turns [{"role": ..., "content": ...}, ...].
    user_profile : str
        User profile type (e.g., "Salaried", "Self-Employed", "Student").
    selected_product : str
        Currently selected financial product.

    Returns
    -------
    list[dict]
        Messages list ready for the LLM API.
    """
    # Choose system prompt based on whether we have knowledge base context
    is_general_mode = not retrieved_context or selected_product == "Others (General Questions)"
    system_prompt = GENERAL_SYSTEM_PROMPT if is_general_mode else SYSTEM_PROMPT
    
    messages: list[dict] = [{"role": "system", "content": system_prompt}]

    # Inject prior conversation turns (keep last 10 for context window budget)
    if chat_history:
        messages.extend(chat_history[-10:])

    # Build the user message with context injection
    if is_general_mode:
        # General mode - no context injection needed
        enriched_user_message = f"USER QUESTION:\n{user_query}"
    else:
        # Knowledge base mode - inject retrieved context
        context_block = (
            retrieved_context
            if retrieved_context
            else "No relevant context was retrieved from the knowledge base."
        )

        profile_note = f"\nUser Profile: {user_profile}" if user_profile else ""
        product_note = f"\nSelected Product: {selected_product}" if selected_product else ""

        enriched_user_message = (
            f"CONTEXT:\n{context_block}\n"
            f"{product_note}{profile_note}\n\n"
            f"USER QUESTION:\n{user_query}"
        )

    messages.append({"role": "user", "content": enriched_user_message})
    return messages


# ---------------------------------------------------------------------------
# LLM Invocation (Groq API — OpenAI-compatible)
# ---------------------------------------------------------------------------
def generate_response(
    user_query: str,
    retrieved_context: str,
    chat_history: list | None = None,
    user_profile: str = "",
    selected_product: str = "",
) -> str:
    """
    Generate a response from the LLM using retrieved context.

    Returns
    -------
    str
        The LLM's response text.
    """
    # Validate API key
    if not GROQ_API_KEY:
        return (
            "⚠️ **API key not configured.**\n\n"
            "Please add your Groq API key to the `.env` file:\n"
            "```\nGROQ_API_KEY=your_key_here\n```\n"
            "Get a free key at https://console.groq.com"
        )

    messages = build_messages(
        user_query=user_query,
        retrieved_context=retrieved_context,
        chat_history=chat_history,
        user_profile=user_profile,
        selected_product=selected_product,
    )

    try:
        from groq import Groq

        client = Groq(api_key=GROQ_API_KEY)

        chat_completion = client.chat.completions.create(
            model=LLM_MODEL,
            messages=messages,
            temperature=LLM_TEMPERATURE,
            max_tokens=LLM_MAX_TOKENS,
            top_p=1,
            stream=False,
        )

        response_text = chat_completion.choices[0].message.content
        logger.info("LLM response generated (%d chars).", len(response_text))
        return response_text

    except ImportError:
        return (
            "⚠️ **`groq` package not installed.**\n\n"
            "Run: `pip install groq`"
        )
    except Exception as exc:
        logger.error("LLM call failed: %s", exc)
        return (
            f"⚠️ **Error generating response:**\n\n`{exc}`\n\n"
            "Please check your API key and internet connection."
        )


# ---------------------------------------------------------------------------
# Streaming Response (optional enhancement)
# ---------------------------------------------------------------------------
def generate_response_stream(
    user_query: str,
    retrieved_context: str,
    chat_history: list | None = None,
    user_profile: str = "",
    selected_product: str = "",
):
    """
    Generator that yields response tokens for Streamlit streaming display.

    Yields
    ------
    str
        Individual content chunks from the LLM stream.
    """
    if not GROQ_API_KEY:
        yield (
            "⚠️ **API key not configured.**\n\n"
            "Please add your Groq API key to the `.env` file:\n"
            "```\nGROQ_API_KEY=your_key_here\n```\n"
            "Get a free key at https://console.groq.com"
        )
        return

    messages = build_messages(
        user_query=user_query,
        retrieved_context=retrieved_context,
        chat_history=chat_history,
        user_profile=user_profile,
        selected_product=selected_product,
    )

    try:
        from groq import Groq

        client = Groq(api_key=GROQ_API_KEY)

        stream = client.chat.completions.create(
            model=LLM_MODEL,
            messages=messages,
            temperature=LLM_TEMPERATURE,
            max_tokens=LLM_MAX_TOKENS,
            top_p=1,
            stream=True,
        )

        for chunk in stream:
            content = chunk.choices[0].delta.content
            if content:
                yield content

    except ImportError:
        yield "⚠️ **`groq` package not installed.** Run: `pip install groq`"
    except Exception as exc:
        logger.error("LLM streaming failed: %s", exc)
        yield f"⚠️ **Error:** `{exc}`"
