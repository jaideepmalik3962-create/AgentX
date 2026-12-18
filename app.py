import streamlit as st

# Page configuration
st.set_page_config(
    page_title="AgentX | Student Workflow Assistant",
    page_icon="🤖",
    layout="wide"
)

# Application header
st.title("🤖 AgentX")
st.caption("Your Intelligent Student Workflow Assistant")

st.divider()

# Sidebar
with st.sidebar:
    st.title("AgentX")
    st.caption("AI Workspace")

    st.divider()

    st.subheader("Workspace")

    page = st.radio(
        "Navigation",
        [
            "AI Assistant",
            "Study Assistant",
            "Document Intelligence",
            "Task Planner"
        ],
        label_visibility="collapsed"
    )

    st.divider()
    st.caption("AgentX v0.1.0")
    st.caption("Development Environment")

# Main interface
if page == "AI Assistant":

    st.header("AI Assistant")
    st.write("How can I help you today?")

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    prompt = st.chat_input("Ask AgentX anything...")

    if prompt:
        st.session_state.messages.append(
            {"role": "user", "content": prompt}
        )

        with st.chat_message("user"):
            st.markdown(prompt)

        response = (
            "Hello! I'm AgentX. My AI engine is currently "
            "under development. Soon, I'll be able to use "
            "specialised tools to help you."
        )

        st.session_state.messages.append(
            {"role": "assistant", "content": response}
        )

        with st.chat_message("assistant"):
            st.markdown(response)

elif page == "Study Assistant":
    st.header("Study Assistant")
    st.write("Your academic learning workspace is coming soon.")

elif page == "Document Intelligence":
    st.header("Document Intelligence")
    st.write("Document analysis capabilities are coming soon.")

elif page == "Task Planner":
    st.header("Task Planner")
    st.write("Your intelligent task planner is coming soon.")