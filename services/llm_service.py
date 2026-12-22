
import os

from langchain_google_genai import ChatGoogleGenerativeAI


class LLMConfigurationError(Exception):
    """Raised when the language model is not configured correctly."""


def create_gemini_model(model_name: str):
    """
    Create a Gemini chat model using a securely stored API key.

    Supports environment variables and Streamlit secrets.
    """

    api_key = os.getenv("GOOGLE_API_KEY")

    if not api_key:
        try:
            import streamlit as st
            api_key = st.secrets.get("GOOGLE_API_KEY")
        except Exception:
            api_key = None

    if not api_key:
        raise LLMConfigurationError(
            "GOOGLE_API_KEY is not configured. "
            "Please configure it before starting the AI service."
        )

    if not model_name:
        raise LLMConfigurationError(
            "A model name must be provided."
        )

    return ChatGoogleGenerativeAI(
        model=model_name,
        api_key=api_key,
        temperature=0.3,
        max_retries=2,
    )
