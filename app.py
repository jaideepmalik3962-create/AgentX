import hashlib
import os

import streamlit as st

from services.task_manager import TaskManager
from services.study_assistant import StudyAssistant
from services.document_summarizer import DocumentSummarizer
from services.study_workspace import StudyWorkspace
from services.agent_orchestrator import AgentOrchestrator
from core.agent import create_configured_agent, run_agent
from services.conversation_manager import ConversationManager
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


def get_agentx_setting(name: str):
    """Read AgentX configuration from environment variables or Streamlit secrets."""
    value = os.getenv(name)
    if value:
        return value

    try:
        value = st.secrets.get(name)
    except Exception:
        value = None

    return value


GOOGLE_API_KEY = get_agentx_setting("GOOGLE_API_KEY")
AGENTX_MODEL = get_agentx_setting("AGENTX_MODEL")


# ==========================================
# SESSION STATE
# ==========================================

if "task_manager" not in st.session_state:
    st.session_state.task_manager = TaskManager(
        db_path="data/agentx.db"
    )

if "conversation_manager" not in st.session_state:
    st.session_state.conversation_manager = ConversationManager(
        db_path="data/agentx.db"
    )

if "active_conversation_id" not in st.session_state:
    st.session_state.active_conversation_id = (
        st.session_state.conversation_manager.create_conversation()
    )

if "document_engine" not in st.session_state:
    st.session_state.document_engine = DocumentSearchEngine(storage_dir="data/documents")

if "document_hashes" not in st.session_state:
    st.session_state.document_hashes = set()

if "document_names" not in st.session_state:
    st.session_state.document_names = []

# Keep the UI metadata in sync with the persistent document index.
st.session_state.document_hashes = {
    item["sha256"] for item in st.session_state.document_engine.documents
}
st.session_state.document_names = [
    item["filename"] for item in st.session_state.document_engine.documents
]


manager = st.session_state.conversation_manager


# Ensure an active conversation always exists
all_conversations = manager.get_all_conversations()

if (
    not all_conversations
    or st.session_state.active_conversation_id
    not in [chat["id"] for chat in all_conversations]
):
    st.session_state.active_conversation_id = (
        manager.create_conversation()
    )


# ==========================================
# CUSTOM STYLING
# ==========================================

st.markdown(
    """
    <style>
    :root {
        --agentx-ink: #20243A;
        --agentx-muted: #69718A;
        --agentx-purple: #6657E8;
        --agentx-teal: #13B8A6;
    }

    .stApp {
        background:
            radial-gradient(ellipse at 88% 4%, rgba(120, 110, 255, 0.10), transparent 28%),
            linear-gradient(180deg, #F8F9FF 0%, #F4F7FC 100%);
        color: var(--agentx-ink);
    }

    [data-testid="stHeader"] {
        background: rgba(248, 249, 255, 0.88);
    }

    .block-container {
        max-width: 1480px;
        padding-top: 2rem;
        padding-bottom: 3.5rem;
    }

    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #FFFFFF 0%, #F0F1FF 100%);
        border-right: 1px solid #E4E6F4;
    }

    [data-testid="stSidebar"] > div:first-child {
        padding-top: 1.4rem;
    }

    [data-testid="stSidebar"] h1 {
        color: #29264F !important;
        font-size: 1.8rem;
        font-weight: 850;
        letter-spacing: -0.05em;
    }

    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
        color: #777C9A !important;
        letter-spacing: 0.11em;
        font-size: 0.68rem;
        font-weight: 750;
    }

    [data-testid="stSidebar"] div[role="radiogroup"] {
        gap: 0.42rem;
    }

    [data-testid="stSidebar"] div[role="radiogroup"] label {
        background: rgba(255,255,255,0.72);
        border: 1px solid #E7E8F5;
        border-radius: 12px;
        padding: 0.55rem 0.7rem;
        transition: all 140ms ease;
    }

    [data-testid="stSidebar"] div[role="radiogroup"] label:hover {
        background: #FFFFFF;
        border-color: #BDB8FF;
        transform: translateX(2px);
    }

    h1, h2, h3 {
        color: #252945 !important;
        letter-spacing: -0.035em;
    }

    p, li, label, [data-testid="stMarkdownContainer"] {
        color: #3E4560;
    }

    .agentx-subtitle {
        color: #78809B;
        font-size: 1rem;
        margin-top: -0.6rem;
    }

    .agentx-hero {
        position: relative;
        overflow: hidden;
        padding: 2.6rem 2.8rem;
        margin: 0.35rem 0 1.8rem 0;
        border-radius: 26px;
        color: #FFFFFF;
        background:
            radial-gradient(circle at 83% 20%, rgba(255,255,255,0.28), transparent 20%),
            radial-gradient(circle at 72% 110%, rgba(31, 219, 195, 0.34), transparent 36%),
            linear-gradient(115deg, #5146D8 0%, #7163F2 52%, #3C9DEB 100%);
        border: 1px solid rgba(255,255,255,0.36);
        box-shadow: 0 22px 48px rgba(86, 91, 210, 0.22);
    }

    .agentx-hero-kicker {
        color: #E8E9FF !important;
        font-size: 0.72rem;
        font-weight: 850;
        letter-spacing: 0.17em;
        margin-bottom: 0.9rem;
    }

    .agentx-hero-title {
        max-width: 760px;
        color: #FFFFFF !important;
        font-size: clamp(2.15rem, 4.4vw, 3.55rem);
        line-height: 1.04;
        font-weight: 850;
        letter-spacing: -0.055em;
        margin-bottom: 0.9rem;
    }

    .agentx-hero-copy {
        max-width: 660px;
        color: #F0F2FF !important;
        font-size: 1.03rem;
        line-height: 1.65;
    }

    .agentx-hero-badge {
        display: inline-block;
        margin-top: 1.45rem;
        padding: 0.48rem 0.82rem;
        color: #FFFFFF !important;
        background: rgba(255,255,255,0.16);
        border: 1px solid rgba(255,255,255,0.32);
        border-radius: 999px;
        font-size: 0.68rem;
        font-weight: 800;
        letter-spacing: 0.1em;
    }

    [data-testid="stMetric"] {
        min-height: 132px;
        display: flex;
        flex-direction: column;
        justify-content: center;
        background: #FFFFFF;
        border: 1px solid #E8EAF6;
        border-radius: 18px;
        padding: 19px 21px;
        box-shadow: 0 10px 28px rgba(42, 50, 100, 0.07);
    }

    [data-testid="stMetricLabel"] {
        color: #737B98 !important;
        font-weight: 750;
        font-size: 0.82rem;
    }

    [data-testid="stMetricValue"] {
        color: #29264F !important;
        font-size: 2.05rem;
        font-weight: 850;
        letter-spacing: -0.05em;
    }

    [data-testid="stMetricDelta"] {
        font-weight: 700;
    }

    [data-testid="stExpander"] {
        background: rgba(255,255,255,0.82);
        border: 1px solid #E5E8F4;
        border-radius: 14px;
    }

    [data-testid="stTabs"] button {
        font-weight: 750;
    }

    div.stButton > button {
        min-height: 2.7rem;
        border-radius: 11px;
        border: 1px solid #DCDFF0;
        background: #FFFFFF;
        color: #39345F;
        font-weight: 750;
        transition: all 140ms ease;
        box-shadow: 0 4px 12px rgba(42, 50, 100, 0.04);
    }

    div.stButton > button:hover {
        color: #5146D8;
        border-color: #A9A1FF;
        background: #F7F6FF;
        transform: translateY(-1px);
        box-shadow: 0 8px 18px rgba(86, 91, 210, 0.12);
    }

    div.stButton > button[kind="primary"] {
        color: #FFFFFF;
        background: linear-gradient(110deg, #5B50DF, #7668F4);
        border: 0;
        box-shadow: 0 8px 18px rgba(91, 80, 223, 0.22);
    }

    div.stButton > button[kind="primary"]:hover {
        color: #FFFFFF;
        background: linear-gradient(110deg, #4F43D1, #6557E8);
    }

    [data-testid="stProgress"] > div > div {
        border-radius: 999px;
        background: linear-gradient(90deg, #6657E8, #22B8A8);
    }

    [data-testid="stTextInput"] input,
    [data-testid="stTextArea"] textarea,
    [data-testid="stSelectbox"] div[data-baseweb="select"] > div {
        background: #FFFFFF;
        border-radius: 10px;
        border-color: #DDE1F0;
    }

    hr {
        margin-top: 1.35rem;
        margin-bottom: 1.35rem;
        border-color: #E5E8F3;
    }

    @media (max-width: 760px) {
        .agentx-hero {
            padding: 1.65rem;
            border-radius: 19px;
        }
        [data-testid="stMetric"] {
            min-height: 108px;
        }
    }
    
    /* --------------------------------------
       AGENTX LIGHT CHAT + CODE THEME
       -------------------------------------- */

    /* Keep the chat composer in the same light palette as the workspace. */
    [data-testid="stChatInput"],
    [data-testid="stChatInput"] > div,
    [data-testid="stChatInput"] [data-baseweb="textarea"],
    [data-testid="stChatInput"] [data-baseweb="textarea"] > div {
        background: #FFFFFF !important;
        background-color: #FFFFFF !important;
        color: #29264F !important;
        border-color: #DCDFF0 !important;
        border-radius: 14px !important;
        box-shadow: 0 6px 20px rgba(42, 50, 100, 0.07) !important;
    }

    [data-testid="stChatInput"] textarea {
        background: transparent !important;
        color: #29264F !important;
        caret-color: #6657E8 !important;
    }

    [data-testid="stChatInput"] textarea::placeholder {
        color: #9298AD !important;
        opacity: 1 !important;
    }

    [data-testid="stChatInput"] button {
        color: #6657E8 !important;
        background: #F0EEFF !important;
        border-radius: 10px !important;
    }

    [data-testid="stChatInput"]:focus-within,
    [data-testid="stChatInput"] [data-baseweb="textarea"]:focus-within {
        border-color: #A9A1FF !important;
        box-shadow: 0 0 0 2px rgba(102, 87, 232, 0.12) !important;
    }

    /* Chat messages should blend with the page instead of switching to black. */
    [data-testid="stChatMessage"] {
        background: rgba(255, 255, 255, 0.76) !important;
        border: 1px solid #E8EAF6 !important;
        border-radius: 16px !important;
        padding: 1rem 1.15rem !important;
        margin-bottom: 0.75rem !important;
    }

    /* Softer, readable inline code and code blocks. */
    [data-testid="stMarkdownContainer"] code {
        color: #5146D8 !important;
        background: #EEEFFF !important;
        border: 1px solid #E0E2FA !important;
        border-radius: 6px !important;
        padding: 0.12rem 0.35rem !important;
    }

    [data-testid="stMarkdownContainer"] pre {
        background: #F0F1FA !important;
        border: 1px solid #E1E4F2 !important;
        border-radius: 12px !important;
    }

    [data-testid="stMarkdownContainer"] pre code {
        color: #303653 !important;
        background: transparent !important;
        border: 0 !important;
        padding: 0 !important;
    }

    /* Keep form controls and secondary surfaces consistent. */
    [data-testid="stTextInput"] input,
    [data-testid="stTextArea"] textarea,
    [data-testid="stNumberInput"] input,
    [data-testid="stDateInput"] input,
    [data-testid="stSelectbox"] div[data-baseweb="select"] > div,
    [data-testid="stMultiSelect"] div[data-baseweb="select"] > div {
        color: #29264F !important;
        background: #FFFFFF !important;
        border-color: #DDE1F0 !important;
    }

    [data-testid="stAlert"] {
        border-radius: 12px !important;
    }

    /* Smooth, subtle transitions without changing layout. */
    [data-testid="stChatInput"],
    [data-testid="stChatMessage"],
    [data-testid="stExpander"],
    div.stButton > button {
        transition: background-color 160ms ease, border-color 160ms ease,
                    box-shadow 160ms ease !important;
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

    navigation_options = [
        "Dashboard",
        "AI Assistant",
        "Study Assistant",
        "Study Workspace",
        "Document Intelligence",
        "Task Planner",
    ]

    if "dashboard_navigation_target" in st.session_state:
        default_page = st.session_state.pop("dashboard_navigation_target")
    else:
        default_page = "Dashboard"

    page = st.radio(
        "Navigation",
        navigation_options,
        index=navigation_options.index(default_page),
        label_visibility="collapsed",
    )

    # --------------------------------------
    # CONVERSATION MANAGEMENT
    # --------------------------------------

    if page == "AI Assistant":

        st.divider()

        st.subheader("💬 Conversations")

        if st.button(
            "＋ New Chat",
            use_container_width=True,
            type="primary",
        ):

            new_id = manager.create_conversation()

            st.session_state.active_conversation_id = new_id

            st.rerun()

        st.caption("Your recent conversations")

        conversations = manager.get_all_conversations()

        for chat in reversed(conversations):

            chat_id = chat["id"]
            chat_title = chat["title"]

            is_active = (
                chat_id == st.session_state.active_conversation_id
            )

            button_label = (
                f"● {chat_title}"
                if is_active
                else f"  {chat_title}"
            )

            if st.button(
                button_label,
                key=f"chat_{chat_id}",
                use_container_width=True,
            ):

                st.session_state.active_conversation_id = chat_id

                st.rerun()

        # ----------------------------------
        # RENAME AND DELETE
        # ----------------------------------

        st.divider()

        with st.expander("Manage Current Chat"):

            current_chat = manager.get_conversation(
                st.session_state.active_conversation_id
            )

            new_title = st.text_input(
                "Conversation title",
                value=current_chat["title"],
                key=f"rename_{st.session_state.active_conversation_id}",
            )

            if st.button(
                "Rename Chat",
                use_container_width=True,
            ):

                if new_title.strip():

                    manager.rename_conversation(
                        st.session_state.active_conversation_id,
                        new_title,
                    )

                    st.success("Conversation renamed.")

                    st.rerun()

                else:

                    st.warning("Please enter a valid title.")

            if st.button(
                "Delete Current Chat",
                use_container_width=True,
            ):

                manager.delete_conversation(
                    st.session_state.active_conversation_id
                )

                remaining = manager.get_all_conversations()

                if remaining:

                    st.session_state.active_conversation_id = (
                        remaining[-1]["id"]
                    )

                else:

                    st.session_state.active_conversation_id = (
                        manager.create_conversation()
                    )

                st.rerun()

    st.divider()

    st.caption("SYSTEM STATUS")

    st.success("Application Online")

    st.caption("AgentX v0.3.0")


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
# DASHBOARD 2.0
# ==========================================

if page == "Dashboard":

    from datetime import date

    task_manager = st.session_state.task_manager
    tasks = task_manager.get_all_tasks()
    conversations = manager.get_all_conversations()
    document_names = st.session_state.document_names
    document_engine = st.session_state.document_engine

    st.markdown(
        """
        <section class="agentx-hero">
            <div class="agentx-hero-kicker">YOUR PERSONAL PRODUCTIVITY HUB</div>
            <div class="agentx-hero-title">Make room for your next big idea.</div>
            <div class="agentx-hero-copy">
                Plan your day, make progress on your goals and keep every study resource close — all in one place.
            </div>
            <div class="agentx-hero-badge">✦ AGENTX 3.0 · WORKSPACE</div>
        </section>
        """,
        unsafe_allow_html=True,
    )
    st.markdown("### Your workspace at a glance")

    # --------------------------------------
    # WORKSPACE METRICS
    # --------------------------------------

    total_tasks = len(tasks)
    completed_tasks = sum(
        1 for task in tasks
        if task.get("status") == "Completed"
    )
    pending_tasks = sum(
        1 for task in tasks
        if task.get("status") == "Pending"
    )
    in_progress_tasks = sum(
        1 for task in tasks
        if task.get("status") == "In Progress"
    )

    total_messages = 0
    for conversation in conversations:
        conversation_data = manager.get_conversation(conversation["id"])
        total_messages += len(conversation_data.get("messages", []))

    metric_columns = st.columns(4)
    metric_columns[0].metric("Total Tasks", total_tasks)
    metric_columns[1].metric("Completed Tasks", completed_tasks)
    metric_columns[2].metric("Indexed PDFs", len(document_names))
    metric_columns[3].metric("Conversations", len(conversations))

    st.divider()

    # --------------------------------------
    # TASK PROGRESS
    # --------------------------------------

    left_column, right_column = st.columns([1.15, 1])

    with left_column:
        st.subheader("📈 Productivity insights")

        if total_tasks:
            completion_rate = completed_tasks / total_tasks
            st.progress(
                completion_rate,
                text=f"{completion_rate:.0%} of tasks completed",
            )

            status_data = {
                "Status": [
                    "Pending",
                    "In Progress",
                    "Completed",
                ],
                "Tasks": [
                    pending_tasks,
                    in_progress_tasks,
                    completed_tasks,
                ],
            }
            st.bar_chart(
                status_data,
                x="Status",
                y="Tasks",
                x_label="Status",
                y_label="Number of tasks",
            )
        else:
            st.info(
                "No tasks yet. Open Task Planner to create your first task."
            )

    # --------------------------------------
    # DEADLINES
    # --------------------------------------

    with right_column:
        st.subheader("⏰ Deadline Overview")

        today = date.today()
        overdue_tasks = []
        upcoming_tasks = []

        for task in tasks:
            due_date_text = task.get("due_date")
            if not due_date_text or task.get("status") == "Completed":
                continue

            try:
                due_date = date.fromisoformat(str(due_date_text)[:10])
            except ValueError:
                continue

            if due_date < today:
                overdue_tasks.append(task)
            elif due_date <= today.fromordinal(today.toordinal() + 7):
                upcoming_tasks.append(task)

        deadline_columns = st.columns(2)
        deadline_columns[0].metric("Overdue", len(overdue_tasks))
        deadline_columns[1].metric("Due in 7 days", len(upcoming_tasks))

        if overdue_tasks:
            st.warning("Tasks past their deadline:")
            for task in overdue_tasks[:4]:
                st.write(
                    f"• **{task.get('title', 'Untitled task')}** "
                    f"— {task.get('due_date')}"
                )
        elif upcoming_tasks:
            st.info("Upcoming deadlines:")
            for task in upcoming_tasks[:4]:
                st.write(
                    f"• **{task.get('title', 'Untitled task')}** "
                    f"— {task.get('due_date')}"
                )
        else:
            st.success("No overdue or upcoming deadlines in the next 7 days.")

    st.divider()

    # --------------------------------------
    # RECENT TASKS AND DOCUMENTS
    # --------------------------------------

    st.markdown("### Your latest activity")
    tasks_column, documents_column = st.columns(2)

    with tasks_column:
        st.subheader("📝 Recent Tasks")

        if tasks:
            for task in tasks[:5]:
                status = task.get("status", "Unknown")
                priority = task.get("priority", "Not set")
                st.write(
                    f"**{task.get('title', 'Untitled task')}**"
                )
                st.caption(f"{status} · {priority} priority")
        else:
            st.caption("Your task list is empty.")

        if st.button(
            "Open Task Planner",
            key="dashboard_open_tasks",
            use_container_width=True,
        ):
            st.session_state.dashboard_navigation_target = "Task Planner"
            st.rerun()

    with documents_column:
        st.subheader("📚 Recent Documents")

        if document_names:
            for document_name in document_names[-5:][::-1]:
                st.write(f"📄 {document_name}")
        else:
            st.caption(
                "No PDFs indexed in this session. "
                "Upload a document in Document Intelligence."
            )

        st.metric("Searchable Sections", len(document_engine.chunks))

        if st.button(
            "Open Document Intelligence",
            key="dashboard_open_documents",
            use_container_width=True,
        ):
            st.session_state.dashboard_navigation_target = (
                "Document Intelligence"
            )
            st.rerun()

    st.divider()

    # --------------------------------------
    # RECENT CONVERSATIONS
    # --------------------------------------

    st.subheader("💬 Recent Conversations")

    if conversations:
        for conversation in conversations[-5:][::-1]:
            conversation_data = manager.get_conversation(conversation["id"])
            message_count = len(conversation_data.get("messages", []))
            st.write(f"**{conversation.get('title', 'Untitled chat')}**")
            st.caption(f"{message_count} messages")
    else:
        st.info("No conversations have been created yet.")

    st.caption(
        f"Workspace activity: {total_messages} messages across "
        f"{len(conversations)} conversations."
    )


# ==========================================
# AI ASSISTANT
# ==========================================

elif page == "AI Assistant":

    st.header("AI Assistant")

    current_id = st.session_state.active_conversation_id

    current_chat = manager.get_conversation(current_id)

    st.caption(f"Conversation: {current_chat['title']}")

    st.write(
        "Your central workspace for intelligent assistance."
    )

    # --------------------------------------
    # DISPLAY CONVERSATION HISTORY
    # --------------------------------------

    for message in current_chat["messages"]:

        with st.chat_message(message["role"]):

            st.markdown(message["content"])

    # --------------------------------------
    # USER INPUT
    # --------------------------------------

    prompt = st.chat_input("Ask AgentX anything...")

    if prompt:

        activities = []

        # Save user message
        manager.add_message(
            conversation_id=current_id,
            role="user",
            content=prompt,
        )

        with st.chat_message("user"):

            st.markdown(prompt)

        # ----------------------------------
        # AI RESPONSE
        # ----------------------------------

        with st.chat_message("assistant"):

            api_key = GOOGLE_API_KEY

            model_name = AGENTX_MODEL

            if not api_key:

                try:
                    with st.spinner("AgentX is selecting the right offline tools..."):
                        orchestrator = AgentOrchestrator(
                            st.session_state.document_engine
                        )
                        prior_messages = manager.get_conversation(current_id)["messages"][:-1]
                        routed = orchestrator.run(prompt, history=prior_messages)
                        response = routed["answer"]
                        activities = routed["activities"]
                    st.info("Offline Smart Mode — using local AgentX tools.")

                except Exception as error:
                    response = (
                        "AgentX could not complete that workflow: "
                        f"{type(error).__name__}: {error}"
                    )
                    st.error(response)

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
                            manager.get_conversation(current_id)["messages"]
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

            # ----------------------------------
            # DISPLAY RESPONSE
            # ----------------------------------

            st.markdown(response)

            # ----------------------------------
            # AGENT ACTIVITY
            # ----------------------------------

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

        # ----------------------------------
        # SAVE ASSISTANT RESPONSE
        # ----------------------------------

        manager.add_message(
            conversation_id=current_id,
            role="assistant",
            content=response,
        )


# ==========================================
# STUDY ASSISTANT
# ==========================================

elif page == "Study Workspace":

    st.header("🎓 Smart Study Workspace")
    st.write("Build a focused revision pack from your indexed PDFs: key points, flashcards, practice questions and a short revision plan.")
    st.info("Works offline. Answers are grounded in retrieved passages from your uploaded PDFs; check the cited pages for full context.")

    workspace_topic = st.text_input("What topic are you studying?", placeholder="Example: Boolean Algebra", key="workspace_topic")
    workspace_top_k = st.slider("Document sections to use", 3, 20, 8, key="workspace_top_k")

    if st.button("Build My Study Pack", type="primary", use_container_width=True, key="build_study_pack"):
        if not workspace_topic.strip():
            st.warning("Enter a topic first.")
        elif not st.session_state.document_engine.chunks:
            st.warning("Upload and process at least one PDF in Document Intelligence first.")
        else:
            try:
                with st.spinner("Building your study pack from your documents..."):
                    st.session_state.study_workspace_pack = StudyWorkspace.build_pack(
                        workspace_topic, st.session_state.document_engine, workspace_top_k
                    )
            except Exception as error:
                st.error(f"Could not build the study pack: {type(error).__name__}: {error}")

    pack = st.session_state.get("study_workspace_pack")
    if pack:
        st.divider()
        st.subheader(f"📌 Key Points — {pack['topic']}")
        if pack["key_points"]:
            for index, point in enumerate(pack["key_points"], 1):
                st.markdown(f"**{index}.** {point}")
        else:
            st.warning("No relevant passages were found. Try a more specific topic or upload relevant material.")

        st.subheader("🗂️ Flashcards")
        for index, card in enumerate(pack["flashcards"], 1):
            with st.expander(f"Card {index}: {card['question'][:100]}..."):
                st.markdown(card["answer"])
                st.caption(f"Source: {card['document']} — page {card['page']}")

        st.subheader("✍️ Practice Questions")
        for index, item in enumerate(pack["practice_questions"], 1):
            st.markdown(f"**{index}. {item['question']}**")
            with st.expander("Show evidence-based answer"):
                st.write(item["answer"])
                st.caption(f"Source: {item['document']} — page {item['page']}")

        st.subheader("🗓️ Quick Revision Plan")
        for step in pack["revision_plan"]:
            st.markdown(f"- {step}")

        st.subheader("📚 Sources")
        for source in pack["sources"]:
            st.write(f"• **{source['document']}** — page {source['page']}")

        export_lines = [f"# Study Pack: {pack['topic']}", "", "## Key Points"]
        export_lines += [f"- {point}" for point in pack["key_points"]]
        export_lines += ["", "## Flashcards"]
        export_lines += [f"- Q: {card['question']}\n  A: {card['answer']}" for card in pack["flashcards"]]
        export_lines += ["", "## Practice Questions"]
        export_lines += [f"- Q: {item['question']}\n  A: {item['answer']}" for item in pack["practice_questions"]]
        export_lines += ["", "## Revision Plan"] + [f"- {step}" for step in pack["revision_plan"]]
        export_lines += ["", "## Sources"] + [f"- {x['document']} — page {x['page']}" for x in pack["sources"]]
        st.download_button("Download Study Pack (.md)", "\n".join(export_lines),
                           file_name="agentx_study_pack.md", mime="text/markdown")


elif page == "Study Assistant":

    st.header("📚 Study Assistant")

    st.write(
        "Your academic assistant for learning, "
        "revision and document-based questions."
    )

    st.divider()

    study_mode = st.selectbox(
        "Choose Study Mode",
        [
            "Topic Explanation",
            "Revision Notes",
            "Practice Questions",
            "Viva Preparation",
            "Concept Simplifier",
            "Ask Uploaded Documents (Offline)",
            "Ask Uploaded Documents (AI)",
            "Smart Study Notes (Offline)",
        ],
    )

    # --------------------------------------
    # OFFLINE DOCUMENT QUESTION MODE
    # --------------------------------------

    if study_mode == "Ask Uploaded Documents (Offline)":

        st.subheader("Ask Questions About Your Notes — Offline")

        st.info(
            "AgentX will search your uploaded PDFs locally and show "
            "matching sentences with document and page references. "
            "No AI provider or API key is needed."
        )

        offline_question = st.text_area(
            "Your Question",
            placeholder="Example: Explain Boolean Algebra from my notes.",
            key="offline_document_question",
        )

        if st.button(
            "Search and Answer Offline",
            key="offline_document_button",
            type="primary",
            use_container_width=True,
        ):

            if not offline_question.strip():
                st.warning("Please enter a question.")

            elif not st.session_state.document_engine.chunks:
                st.warning(
                    "No documents have been uploaded. "
                    "Open Document Intelligence and upload a PDF first."
                )

            else:
                try:
                    with st.spinner("Searching your uploaded documents..."):
                        result = StudyAssistant.answer_from_documents_offline(
                            question=offline_question,
                            document_engine=st.session_state.document_engine,
                            top_k=5,
                        )

                    st.divider()
                    st.subheader("AgentX Offline Results")
                    st.markdown(result["answer"])

                    if result["sources"]:
                        st.divider()
                        st.subheader("📄 Source References")

                        for source in result["sources"]:
                            st.write(
                                f"**{source['document']}** — "
                                f"Page {source['page']}"
                            )
                            st.caption(
                                f"Retrieval score: {source['score']}"
                            )

                except Exception as error:
                    st.error(
                        "Offline Document Assistant encountered an error: "
                        f"{type(error).__name__}: {error}"
                    )

    # --------------------------------------
    # AI DOCUMENT QUESTION MODE
    # --------------------------------------

    elif study_mode == "Ask Uploaded Documents (AI)":

        st.subheader("Ask Questions About Your Notes — AI")

        st.info(
            "AgentX will retrieve relevant PDF sections and use an "
            "configured AI provider to prepare a natural-language answer."
        )

        question = st.text_area(
            "Your Question",
            placeholder="Example: Explain Boolean Algebra from my notes.",
            key="ai_document_question",
        )

        if st.button(
            "Ask AgentX",
            key="ai_document_button",
            type="primary",
            use_container_width=True,
        ):

            if not question.strip():
                st.warning("Please enter a question.")

            elif not st.session_state.document_engine.chunks:
                st.warning(
                    "No documents have been uploaded. "
                    "Open Document Intelligence and upload a PDF first."
                )

            elif not GOOGLE_API_KEY:
                st.warning(
                    "An eligible AI provider connection is required "
                    "to generate AI-based document answers. "
                    "You can use the Offline mode without an API key."
                )

            elif not AGENTX_MODEL:
                st.warning("AI model name is not configured.")

            else:
                try:
                    from services.llm_service import create_gemini_model

                    with st.spinner(
                        "Searching your documents and preparing an answer..."
                    ):
                        model = create_gemini_model(
                            AGENTX_MODEL
                        )

                        study_assistant = StudyAssistant(model)

                        result = study_assistant.answer_from_documents(
                            question=question,
                            document_engine=st.session_state.document_engine,
                            top_k=5,
                        )

                    st.divider()
                    st.subheader("AgentX Answer")
                    st.markdown(result["answer"])

                    if result["sources"]:
                        st.divider()
                        st.subheader("📄 Source References")

                        for source in result["sources"]:
                            st.write(
                                f"**{source['document']}** — "
                                f"Page {source['page']}"
                            )
                            st.caption(
                                f"Retrieval score: {source['score']}"
                            )

                except Exception as error:
                    st.error(
                        "Document Assistant encountered an error: "
                        f"{type(error).__name__}: {error}"
                    )

    # --------------------------------------
    # SMART STUDY NOTES — OFFLINE MODE
    # --------------------------------------

    elif study_mode == "Smart Study Notes (Offline)":

        st.subheader("📖 Smart Study Notes Generator")

        st.info(
            "Generate organised notes from your uploaded PDFs. "
            "This mode works locally and does not require an AI API key."
        )

        notes_topic = st.text_input(
            "Enter the topic for your notes",
            placeholder="Example: Boolean Algebra",
            key="offline_notes_topic",
        )

        notes_top_k = st.slider(
            "Number of document sections to search",
            min_value=3,
            max_value=20,
            value=10,
            key="offline_notes_top_k",
            help=(
                "More sections may provide broader coverage but "
                "can include less relevant material."
            ),
        )

        if st.button(
            "Generate Smart Notes",
            key="generate_offline_notes_button",
            type="primary",
            use_container_width=True,
        ):

            if not notes_topic.strip():

                st.warning("Please enter a topic.")

            elif not st.session_state.document_engine.chunks:

                st.warning(
                    "No documents have been uploaded. "
                    "Open Document Intelligence and upload a PDF first."
                )

            else:

                try:

                    with st.spinner(
                        "Searching documents and organising your notes..."
                    ):

                        notes_result = StudyAssistant.generate_offline_notes(
                            topic=notes_topic,
                            document_engine=st.session_state.document_engine,
                            top_k=notes_top_k,
                        )

                    st.divider()
                    st.subheader("Your Study Notes")
                    st.markdown(notes_result["notes"])

                    if notes_result["sources"]:

                        st.divider()
                        st.subheader("📄 Source Documents")

                        for source in notes_result["sources"]:

                            st.write(
                                f"**{source['document']}** — "
                                f"Page {source['page']}"
                            )

                    st.download_button(
                        label="Download Notes as Markdown",
                        data=notes_result["notes"],
                        file_name="agentx_study_notes.md",
                        mime="text/markdown",
                        key="download_offline_study_notes",
                    )

                except Exception as error:

                    st.error(
                        "Smart Study Notes encountered an error: "
                        f"{type(error).__name__}: {error}"
                    )

    # --------------------------------------
    # GENERAL STUDY MODES
    # --------------------------------------

    else:

        topic = st.text_input(
            "Enter Your Topic",
            placeholder="Example: Boolean Algebra",
            key="study_topic",
        )

        difficulty = st.selectbox(
            "Difficulty Level",
            ["Beginner", "Intermediate", "Advanced"],
            key="study_difficulty",
        )

        if st.button(
            "Generate Study Material",
            key="generate_study_material_button",
            type="primary",
            use_container_width=True,
        ):

            if not topic.strip():
                st.warning("Please enter a topic.")

            elif not GOOGLE_API_KEY:
                st.warning(
                    "An eligible AI provider connection is required "
                    "to generate study material."
                )

            elif not AGENTX_MODEL:
                st.warning("AI model name is not configured.")

            else:
                try:
                    from services.llm_service import create_gemini_model

                    with st.spinner("Preparing your study material..."):
                        model = create_gemini_model(
                            AGENTX_MODEL
                        )
                        study_assistant = StudyAssistant(model)
                        response = study_assistant.generate_response(
                            task=study_mode,
                            topic=topic,
                            difficulty=difficulty,
                        )

                    st.success("Study material generated!")
                    st.divider()
                    st.subheader(f"📖 {study_mode}")
                    st.markdown(response)

                except Exception as error:
                    st.error(
                        "Study Assistant encountered an error: "
                        f"{type(error).__name__}: {error}"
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

                        if result.get("duplicate"):
                            st.info("This PDF is already stored in AgentX.")
                        else:
                            st.session_state.document_hashes.add(file_hash)
                            st.session_state.document_names.append(uploaded_file.name)
                            st.success(f"Successfully saved {uploaded_file.name}")
                            st.write(f"New sections indexed: {result['chunks_added']}")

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

    if engine.documents:
        with st.expander("View and manage indexed documents", expanded=True):
            for document in engine.documents:
                row = st.columns([5, 1])
                row[0].write(f"📄 **{document['filename']}**")
                row[0].caption(
                    f"{document['chunks']} searchable sections · "
                    f"SHA-256 {document['sha256'][:12]}…"
                )
                if row[1].button(
                    "Delete",
                    key=f"delete_document_{document['sha256']}",
                    use_container_width=True,
                ):
                    engine.delete_document(document["sha256"])
                    st.session_state.document_hashes = {
                        item["sha256"] for item in engine.documents
                    }
                    st.session_state.document_names = [
                        item["filename"] for item in engine.documents
                    ]
                    st.success(f"Deleted {document['filename']}.")
                    st.rerun()

        if st.button("Clear All Stored Documents", type="secondary"):
            engine.clear()
            st.session_state.document_hashes = set()
            st.session_state.document_names = []
            st.rerun()

    # --------------------------------------
    # MULTI-DOCUMENT Q&A WITH SOURCE CITATIONS
    # --------------------------------------

    st.divider()
    st.subheader("3. Ask Across All Documents")
    st.caption(
        "Ask one question across every indexed PDF. AgentX retrieves "
        "relevant passages and shows the document name and page for each source."
    )

    with st.form("multi_document_qa_form"):
        multi_doc_question = st.text_area(
            "Your question",
            placeholder=(
                "Example: What are the main differences between "
                "combinational and sequential circuits?"
            ),
            key="multi_document_qa_question",
        )
        multi_doc_top_k = st.slider(
            "Number of source sections to consider",
            min_value=3,
            max_value=12,
            value=8,
            key="multi_document_qa_top_k",
            help="AgentX searches across all indexed PDFs, not just one file.",
        )
        ask_all_documents = st.form_submit_button(
            "Ask Across Documents",
            type="primary",
            use_container_width=True,
        )

    if ask_all_documents:
        if not multi_doc_question.strip():
            st.warning("Please enter a question.")
        elif not engine.chunks:
            st.warning("Upload and process at least one PDF first.")
        else:
            try:
                with st.spinner("Searching all indexed PDFs..."):
                    multi_doc_result = StudyAssistant.answer_from_documents_offline(
                        question=multi_doc_question,
                        document_engine=engine,
                        top_k=multi_doc_top_k,
                    )

                if multi_doc_result.get("sources"):
                    st.success(
                        "Found relevant evidence in "
                        f"{len({item['document'] for item in multi_doc_result['sources']})} "
                        "document(s)."
                    )
                    st.markdown("#### Answer from your documents")
                    st.markdown(multi_doc_result["answer"])
                    st.markdown("#### Source citations")
                    seen_sources = set()
                    for source in multi_doc_result["sources"]:
                        citation = (source["document"], source["page"])
                        if citation in seen_sources:
                            continue
                        seen_sources.add(citation)
                        st.write(
                            f"**[{source['document']}, page {source['page']}]**"
                        )
                        st.caption(
                            f"Retrieval score: {source.get('score', 'N/A')}"
                        )
                else:
                    st.info(
                        "No relevant passages were found across the indexed PDFs. "
                        "Try using key terms that appear in your documents."
                    )
            except Exception as error:
                st.error(
                    "Multi-document Q&A encountered an error: "
                    f"{type(error).__name__}: {error}"
                )

    # --------------------------------------
    # DOCUMENT SEARCH
    # --------------------------------------

    st.divider()

    st.subheader("4. Search Your Documents")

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
            st.warning("Please upload and process a PDF first.")

        elif not query.strip():
            st.warning("Please enter a search query.")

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
                            f"BM25 relevance score: {result['score']}"
                        )

                        st.caption(
                            "Matching terms: "
                            f"{', '.join(result['matched_terms'])}"
                        )

                        st.caption(
                            "Query coverage: "
                            f"{result['match_ratio'] * 100:.0f}%"
                        )

            else:
                st.info(
                    "No matching sections found. "
                    "Try different keywords."
                )

    # --------------------------------------
    # OFFLINE PDF SUMMARISER
    # --------------------------------------

    st.divider()
    st.subheader("5. PDF Summariser")
    st.caption(
        "Create a structured summary, key takeaways, definitions and formula "
        "candidates from one PDF or all indexed PDFs. Works offline."
    )

    available_documents = [item["filename"] for item in engine.documents]
    summary_options = ["All indexed documents"] + available_documents
    summary_target = st.selectbox(
        "Choose what to summarise",
        summary_options,
        key="phase3_summary_target",
    )
    summary_length = st.slider(
        "Summary length (sentences)",
        min_value=3,
        max_value=20,
        value=8,
        key="phase3_summary_length",
    )

    if st.button(
        "Generate PDF Summary",
        key="phase3_generate_summary",
        type="primary",
        use_container_width=True,
    ):
        if not engine.chunks:
            st.warning("Upload and process at least one PDF first.")
        else:
            selected_name = None if summary_target == "All indexed documents" else summary_target
            try:
                with st.spinner("Analysing document sections and preparing your summary..."):
                    summary_result = DocumentSummarizer.summarise(
                        engine,
                        document_name=selected_name,
                        summary_sentences=summary_length,
                    )
                st.session_state["phase3_summary_result"] = summary_result
                st.session_state["phase3_summary_markdown"] = DocumentSummarizer.to_markdown(summary_result)
            except Exception as error:
                st.error(f"PDF summarisation failed: {type(error).__name__}: {error}")

    if st.session_state.get("phase3_summary_result"):
        summary_result = st.session_state["phase3_summary_result"]
        st.markdown("### Document Summary")
        st.markdown(summary_result["summary"])

        st.markdown("### Key Takeaways")
        for item in summary_result["takeaways"]:
            st.markdown(f"- {item}")
        if not summary_result["takeaways"]:
            st.caption("No key takeaways could be extracted.")

        st.markdown("### Important Definitions")
        if summary_result["definitions"]:
            for item in summary_result["definitions"]:
                st.markdown(
                    f"- {item['text']}  \n  "
                    f"*Source: {item['document']}, page {item['page']}*"
                )
        else:
            st.caption("No clear definitions were detected in the extracted text.")

        st.markdown("### Formulas and Relationships")
        if summary_result["formulas"]:
            for item in summary_result["formulas"]:
                st.markdown(
                    f"- {item['text']}  \n  "
                    f"*Source: {item['document']}, page {item['page']}*"
                )
        else:
            st.caption("No clear formulas were detected in the extracted text.")

        st.markdown("### Source References")
        for item in summary_result["sources"]:
            st.write(f"**{item['document']}** — Page {item['page']}")

        st.download_button(
            "Download Summary as Markdown",
            data=st.session_state["phase3_summary_markdown"],
            file_name="agentx_document_summary.md",
            mime="text/markdown",
            key="phase3_download_summary",
        )

    st.caption(
        "Search currently uses BM25 lexical retrieval. "
        "Offline Q&A and Smart Study Notes organise information "
        "from retrieved document sections. "
        "AI-generated answers require a configured AI provider."
    )


# ==========================================
# TASK PLANNER
# ==========================================

elif page == "Task Planner":

    manager = st.session_state.task_manager

    st.header("📋 Task Planner")

    st.write(
        "Organise your academic work, track deadlines "
        "and manage your daily productivity."
    )

    st.divider()

    # --------------------------------------
    # DASHBOARD METRICS
    # --------------------------------------

    tasks = manager.get_all_tasks()

    total_tasks = len(tasks)

    pending_tasks = sum(
        1 for task in tasks
        if task["status"] == "Pending"
    )

    progress_tasks = sum(
        1 for task in tasks
        if task["status"] == "In Progress"
    )

    completed_tasks = sum(
        1 for task in tasks
        if task["status"] == "Completed"
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Tasks", total_tasks)

    col2.metric("Pending", pending_tasks)

    col3.metric("In Progress", progress_tasks)

    col4.metric("Completed", completed_tasks)

    st.divider()

    # --------------------------------------
    # ADD NEW TASK
    # --------------------------------------

    st.subheader("➕ Create New Task")

    with st.form("create_task_form", clear_on_submit=True):

        task_title = st.text_input(
            "Task Title",
            placeholder="Example: Complete Maths Assignment",
        )

        task_description = st.text_area(
            "Description",
            placeholder="Enter task details...",
        )

        col1, col2 = st.columns(2)

        with col1:

            task_priority = st.selectbox(
                "Priority",
                ["High", "Medium", "Low"],
                index=1,
            )

        with col2:

            task_due_date = st.date_input(
                "Deadline",
                value=None,
            )

        submitted = st.form_submit_button(
            "Create Task",
            type="primary",
            use_container_width=True,
        )

        if submitted:

            if not task_title.strip():

                st.warning("Please enter a task title.")

            else:

                try:

                    due_date = (
                        task_due_date.isoformat()
                        if task_due_date
                        else None
                    )

                    manager.create_task(
                        title=task_title,
                        description=task_description,
                        priority=task_priority,
                        due_date=due_date,
                    )

                    st.success("Task created successfully!")

                    st.rerun()

                except ValueError as error:

                    st.error(str(error))

    st.divider()

    # --------------------------------------
    # TASK FILTERS
    # --------------------------------------

    st.subheader("📚 Your Tasks")

    col1, col2 = st.columns(2)

    with col1:

        status_filter = st.selectbox(
            "Filter by Status",
            [
                "All",
                "Pending",
                "In Progress",
                "Completed",
            ],
        )

    with col2:

        priority_filter = st.selectbox(
            "Filter by Priority",
            [
                "All",
                "High",
                "Medium",
                "Low",
            ],
        )

    filtered_tasks = manager.get_all_tasks(
        status=(
            None if status_filter == "All"
            else status_filter
        ),
        priority=(
            None if priority_filter == "All"
            else priority_filter
        ),
    )

    st.divider()

    # --------------------------------------
    # DISPLAY TASKS
    # --------------------------------------

    if not filtered_tasks:

        st.info(
            "No tasks found. Create a new task to get started."
        )

    else:

        for task in filtered_tasks:

            with st.container(border=True):

                col1, col2 = st.columns([4, 1])

                with col1:

                    st.markdown(
                        f"### {task['title']}"
                    )

                    st.caption(
                        f"Priority: {task['priority']} | "
                        f"Status: {task['status']}"
                    )

                    if task["description"]:

                        st.write(task["description"])

                    if task["due_date"]:

                        st.caption(
                            f"Deadline: {task['due_date']}"
                        )

                with col2:

                    st.write("")

                    if task["priority"] == "High":

                        st.error("HIGH")

                    elif task["priority"] == "Medium":

                        st.warning("MEDIUM")

                    else:

                        st.info("LOW")

                # ----------------------------------
                # TASK ACTIONS
                # ----------------------------------

                action_col1, action_col2 = st.columns(2)

                with action_col1:

                    new_status = st.selectbox(
                        "Update Status",
                        [
                            "Pending",
                            "In Progress",
                            "Completed",
                        ],
                        index=[
                            "Pending",
                            "In Progress",
                            "Completed",
                        ].index(task["status"]),
                        key=f"status_{task['id']}",
                    )

                    if new_status != task["status"]:

                        manager.update_task_status(
                            task["id"],
                            new_status,
                        )

                        st.rerun()

                with action_col2:

                    with st.popover("Edit Task"):

                        with st.form(
                            f"edit_{task['id']}"
                        ):

                            edited_title = st.text_input(
                                "Title",
                                value=task["title"],
                            )

                            edited_description = st.text_area(
                                "Description",
                                value=task["description"],
                            )

                            edited_priority = st.selectbox(
                                "Priority",
                                ["High", "Medium", "Low"],
                                index=[
                                    "High",
                                    "Medium",
                                    "Low",
                                ].index(task["priority"]),
                            )

                            edited_due_date = st.text_input(
                                "Deadline (YYYY-MM-DD)",
                                value=task["due_date"] or "",
                            )

                            save_edit = st.form_submit_button(
                                "Save Changes"
                            )

                            if save_edit:

                                try:

                                    manager.update_task(
                                        task_id=task["id"],
                                        title=edited_title,
                                        description=edited_description,
                                        priority=edited_priority,
                                        due_date=(
                                            edited_due_date.strip()
                                            or None
                                        ),
                                    )

                                    st.success("Task updated!")

                                    st.rerun()

                                except ValueError as error:

                                    st.error(str(error))

                    if st.button(
                        "Delete",
                        key=f"delete_{task['id']}",
                        use_container_width=True,
                    ):

                        manager.delete_task(task["id"])

                        st.rerun()
