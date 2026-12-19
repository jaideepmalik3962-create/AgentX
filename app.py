from services.conversation_memory import ConversationMemory
import hashlib
import os

import streamlit as st

from core.agent import create_configured_agent, run_agent
from tools.document_search import (
    DocumentSearchEngine,
    DocumentProcessingError,
)


# ==========================================
# APPLICATION CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="AgentX | Intelligent Workspace",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ==========================================
# SESSION STATE
# ==========================================

if "messages" not in st.session_state:
    st.session_state.messages = []

if "conversation_memory" not in st.session_state:
    st.session_state.conversation_memory = ConversationMemory(
        max_messages=20
    )

if "document_engine" not in st.session_state:
    st.session_state.document_engine = DocumentSearchEngine()

if "document_hashes" not in st.session_state:
    st.session_state.document_hashes = set()

if "document_names" not in st.session_state:
    st.session_state.document_names = []
# ==========================================
# CUSTOM STYLING
# ==========================================

st.markdown(
    """
    <style>

    .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
    }

    [data-testid="stSidebar"] {
        border-right: 1px solid rgba(128,128,128,0.2);
    }

    .agentx-subtitle {
        color: #9CA3AF;
        font-size: 14px;
    }

    </style>
    """,
    unsafe_allow_html=True,
)


# ==========================================
# SIDEBAR
# ==========================================

with st.sidebar:

    st.title("🤖 AgentX")

    st.caption("INTELLIGENT WORKSPACE")

    st.divider()

    page = st.radio(
        "Navigation",
        [
            "AI Assistant",
            "Study Assistant",
            "Document Intelligence",
            "Task Planner",
        ],
        label_visibility="collapsed",
    )

    st.divider()

    st.caption("SYSTEM STATUS")

    st.success("Application Online")

    st.caption("AgentX v0.2.0")


# ==========================================
# MAIN HEADER
# ==========================================

st.title("AgentX")

st.markdown(
    '<p class="agentx-subtitle">'
    'Your Intelligent Student Workflow Assistant'
    '</p>',
    unsafe_allow_html=True,
)

st.divider()


# ==========================================
# AI ASSISTANT
# ==========================================

if page == "AI Assistant":

    st.header("AI Assistant")

    st.write(
        "Your central workspace for intelligent assistance."
    )

    # Display previous conversation
    for message in st.session_state.messages:

        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    prompt = st.chat_input("Ask AgentX anything...")

    if prompt:

        activities = []

        # Save user message
        st.session_state.messages.append(
            {
                "role": "user",
                "content": prompt,
            }
        )

        # Save user message in conversation memory
        st.session_state.conversation_memory.add_message(
            role="user",
            content=prompt,
        )

        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):

            api_key = os.getenv("GOOGLE_API_KEY")
            model_name = os.getenv("AGENTX_MODEL")

            if not api_key:

                response = (
                    "The AI engine is not configured yet. "
                    "The AgentX interface and tools are ready, "
                    "but a permitted AI provider connection "
                    "is still required."
                )

                st.info(response)

            elif not model_name:

                response = (
                    "The AI model name has not been configured."
                )

                st.warning(response)

            else:

                try:

                    with st.spinner("AgentX is thinking..."):

                        agent = create_configured_agent(
                            document_engine=(
                                st.session_state.document_engine
                            ),
                            model_name=model_name,
                        )

                        conversation = (
                            st.session_state.conversation_memory.get_messages()
                        )

                        result, activities = run_agent(
                            agent=agent,
                            conversation=conversation,
                        )

                        final_message = result["messages"][-1]

                        response = final_message.content

                        if isinstance(response, list):

                            response = "\n".join(
                                block["text"]
                                for block in response
                                if isinstance(block, dict)
                                and "text" in block
                            )

                except Exception as error:

                    response = (
                        "AgentX encountered an error: "
                        f"{type(error).__name__}"
                    )

                    st.error(response)

            # Display response
            st.markdown(response)

            # Agent Activity Panel
            if activities:

                with st.expander(
                    "🔍 Agent Activity",
                    expanded=True,
                ):

                    for activity in activities:

                        tool_name = activity["tool"]
                        status = activity["status"]
                        details = activity["details"]

                        if status == "completed":
                            st.success(
                                f"✅ {tool_name} — Completed"
                            )

                        elif status == "failed":
                            st.error(
                                f"❌ {tool_name} — Failed"
                            )

                        st.caption(details)

                        st.caption(
                            f"Time: {activity['timestamp']}"
                        )

            else:

                st.caption(
                    "No tool activity recorded for this request."
                )

        # Save assistant response
        st.session_state.messages.append(
            {
                "role": "assistant",
                "content": response,
            }
        )

        # Save assistant response in conversation memory
        st.session_state.conversation_memory.add_message(
            role="assistant",
            content=response,
        )
# ==========================================
# STUDY ASSISTANT
# ==========================================

elif page == "Study Assistant":

    st.header("Study Assistant")

    st.info(
        "The academic learning assistant is under development."
    )


# ==========================================
# DOCUMENT INTELLIGENCE
# ==========================================

elif page == "Document Intelligence":

    st.header("Document Intelligence")

    st.write(
        "Upload your study material and retrieve relevant "
        "information directly from your documents."
    )

    st.divider()

    # --------------------------------------
    # DOCUMENT UPLOAD
    # --------------------------------------

    st.subheader("1. Upload Documents")

    uploaded_file = st.file_uploader(
        "Choose a PDF document",
        type=["pdf"],
        max_upload_size=15,
        help="Maximum file size: 15 MB.",
    )

    if uploaded_file is not None:

        st.caption(
            f"Selected: {uploaded_file.name} "
            f"({uploaded_file.size / 1024:.1f} KB)"
        )

        if st.button(
            "Process Document",
            type="primary",
            use_container_width=True,
        ):

            file_bytes = uploaded_file.getvalue()

            file_hash = hashlib.sha256(
                file_bytes
            ).hexdigest()

            if file_hash in st.session_state.document_hashes:

                st.warning(
                    "This document has already been indexed."
                )

            else:

                with st.spinner("Processing document..."):

                    try:

                        result = (
                            st.session_state.document_engine.add_pdf(
                                file_bytes,
                                uploaded_file.name,
                            )
                        )

                        st.session_state.document_hashes.add(
                            file_hash
                        )

                        st.session_state.document_names.append(
                            uploaded_file.name
                        )

                        st.success(
                            f"Successfully processed "
                            f"{uploaded_file.name}"
                        )

                        st.write(
                            f"New sections indexed: "
                            f"{result['chunks_added']}"
                        )

                    except DocumentProcessingError as error:

                        st.error(str(error))

    # --------------------------------------
    # KNOWLEDGE BASE STATUS
    # --------------------------------------

    engine = st.session_state.document_engine

    st.divider()

    st.subheader("2. Knowledge Base")

    col1, col2 = st.columns(2)

    with col1:

        st.metric(
            "Indexed Documents",
            len(st.session_state.document_names),
        )

    with col2:

        st.metric(
            "Searchable Sections",
            len(engine.chunks),
        )

    if st.session_state.document_names:

        with st.expander("View indexed documents"):

            for name in st.session_state.document_names:

                st.write(f"📄 {name}")

        if st.button("Clear Knowledge Base"):

            st.session_state.document_engine = (
                DocumentSearchEngine()
            )

            st.session_state.document_hashes = set()

            st.session_state.document_names = []

            st.rerun()

    # --------------------------------------
    # DOCUMENT SEARCH
    # --------------------------------------

    st.divider()

    st.subheader("3. Search Your Documents")

    with st.form("document_search_form"):

        query = st.text_input(
            "Enter your search query",
            placeholder="Example: Explain logic gates...",
        )

        submitted = st.form_submit_button(
            "Search Documents",
            use_container_width=True,
        )

    if submitted:

        if not engine.chunks:

            st.warning(
                "Please upload and process a PDF first."
            )

        elif not query.strip():

            st.warning(
                "Please enter a search query."
            )

        else:

            results = engine.search(
                query=query,
                top_k=5,
            )

            if results:

                st.success(
                    f"Found {len(results)} relevant sections."
                )

                for index, result in enumerate(results, 1):

                    with st.expander(
                        f"Result {index} | "
                        f"{result['source']} | "
                        f"Page {result['page']}"
                    ):

                        st.write(result["text"])

                        st.caption(
                            f"BM25 relevance score: "
                            f"{result['score']}"
                        )

            else:

                st.info(
                    "No matching sections found. "
                    "Try different keywords."
                )

    st.caption(
        "Search currently uses BM25 lexical retrieval. "
        "AI-generated answers and semantic search "
        "will be added in a later development stage."
    )


# ==========================================
# TASK PLANNER
# ==========================================

elif page == "Task Planner":

    st.header("Task Planner")

    st.info(
        "The intelligent task planner is under development."
    )