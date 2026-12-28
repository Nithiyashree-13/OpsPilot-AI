from collections import Counter

import httpx
import streamlit as st

from app.agent.agent import Agent
from app.agent.answering import build_answer_fn
from app.tickets import service
from app.tickets.models import Base, SessionLocal, engine

st.set_page_config(page_title="OpsPilot AI", layout="wide")
Base.metadata.create_all(engine)


@st.cache_resource(show_spinner="Loading the search index...")
def get_answer_fn():
    return build_answer_fn()


user = st.sidebar.text_input("User name", "alice").strip().lower() or "alice"
st.sidebar.warning("Demo only: there is no real login. 'support' can see all tickets.")

# A new user gets a new conversation, so one user never sees another's chat
if st.session_state.get("user") != user:
    st.session_state.user = user
    st.session_state.messages = []
    st.session_state.agent = None

st.title("OpsPilot AI")
chat_tab, ticket_tab, activity_tab = st.tabs(["Chat", "Tickets", "Agent activity"])

with SessionLocal() as db:
    with chat_tab:
        history = st.container()
        message = st.chat_input("Describe your IT problem")
        with history:
            for role, text in st.session_state.messages:
                st.chat_message(role).markdown(text.replace("\n", "  \n"))
            if message:
                st.chat_message("user").markdown(message)
                if st.session_state.agent is None:
                    st.session_state.agent = Agent(user, db, get_answer_fn())
                agent = st.session_state.agent
                agent.db = db
                try:
                    with st.spinner("Working..."):
                        reply = agent.handle(message)
                except httpx.HTTPError:
                    reply = "I couldn't reach the language model. Check that Ollama is running."
                st.chat_message("assistant").markdown(reply.replace("\n", "  \n"))
                st.session_state.messages += [("user", message), ("assistant", reply)]

    with ticket_tab:
        tickets = service.list_tickets(db, None if user == "support" else user)
        total, open_count, escalated = st.columns(3)
        total.metric("Tickets", len(tickets))
        open_count.metric("Open", sum(t.status == "open" for t in tickets))
        escalated.metric("Escalated", sum(t.status == "escalated" for t in tickets))
        if tickets:
            st.dataframe(
                [{"ID": t.id, "Owner": t.owner, "Title": t.title, "Category": t.category,
                  "Priority": t.priority, "Status": t.status} for t in tickets],
                hide_index=True,
            )
            st.subheader("By category")
            st.bar_chart(Counter(t.category for t in tickets))
        else:
            st.info("No tickets yet.")

    with activity_tab:
        st.caption("Model decisions in this session. Rule-based security escalations are not listed.")
        agent = st.session_state.agent
        if agent and agent.log:
            st.dataframe(agent.log, hide_index=True)
        else:
            st.info("Nothing yet.")
