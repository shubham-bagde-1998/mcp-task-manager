"""Sticky-note task board.  Run: uv run streamlit run src/mcp_server/app.py"""
import asyncio
from datetime import date

import altair as alt
import streamlit as st
from dotenv import load_dotenv
from fastmcp import Client

load_dotenv()

SERVER_URL = "http://127.0.0.1:8000/mcp"
COLUMNS = {"todo": "📝 To do", "in progress": "🚀 In progress", "done": "🎉 Done"}
PRIORITY = {"high": "🔥 High", "medium": "⚡ Medium", "low": "🌱 Low"}
COLORS = ["#ff8080", "#ffd93d", "#8ddf7a"]

STYLE = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Kalam:wght@400;700&display=swap');
h1, h3, [class*="st-key-note_"] p {font-family: 'Kalam', cursive !important;}
[class*="st-key-note_"] {padding: 1rem; border-radius: 4px 4px 22px 4px;
    box-shadow: 4px 6px 14px rgba(0,0,0,.35);}
[class*="st-key-note_"] p {color: #1f2430;}
[class*="st-key-note_"] button {background: rgba(255,255,255,.6); border: 0;}
[class*="st-key-note_high"] {background: #ffadad;}
[class*="st-key-note_medium"] {background: #ffe37a;}
[class*="st-key-note_low"] {background: #b5f2a8;}
</style>
"""


def call_tool(name: str, args: dict | None = None):
    async def run():
        async with Client(SERVER_URL) as client:
            return (await client.call_tool(name, args or {})).data

    return asyncio.run(run())


def ask_agent(history: list[dict]) -> str:
    from langchain.agents import create_agent
    from langchain.mcp import MCPAdapter

    async def run():
        async with MCPAdapter(SERVER_URL) as adapter:
            # Deleting stays manual, so the AI cannot remove tasks by mistake
            tools = [t for t in await adapter.list_tools() if t.name != "delete_task"]
            agent = create_agent(
                model="gpt-6-luna",
                tools=tools,
                system_prompt=f"You manage the user's tasks. Today is {date.today()}.",
            )
            result = await agent.ainvoke({"messages": history})
            return result["messages"][-1].text

    return asyncio.run(run())


def move(task_id: str, status: str):
    call_tool("update_task_status", {"task_id": task_id, "status": status})
    st.session_state.celebrate = status == "done"


def remove(task_id: str):
    call_tool("delete_task", {"task_id": task_id})


def due_label(task: dict) -> str:
    if not task["due_date"] or task["status"] == "done":
        return ""
    days = (date.fromisoformat(task["due_date"]) - date.today()).days
    if days < 0:
        return f"⏰ Overdue by {-days} day(s)"
    return "⏰ Due today" if days == 0 else f"📅 {days} day(s) left"


def edit_form(task: dict):
    task_id = task["task_id"]
    with st.form(f"edit_{task_id}"):
        title = st.text_input("Title", task["title"])
        description = st.text_area("Details", task["description"])
        priority = st.selectbox(
            "Priority", list(PRIORITY),
            index=list(PRIORITY).index(task["priority"]), format_func=PRIORITY.get,
        )
        current = date.fromisoformat(task["due_date"]) if task["due_date"] else None
        due = st.date_input("Due date", current)
        tags = st.text_input("Tags", task["tags"])
        if st.form_submit_button("Save changes") and title.strip():
            call_tool("edit_task", {
                "task_id": task_id, "title": title.strip(),
                "description": description, "priority": priority,
                "due_date": due.isoformat() if due else "", "tags": tags,
            })
            st.rerun()


def note(task: dict):
    task_id, status = task["task_id"], task["status"]
    with st.container(key=f"note_{task['priority']}_{task_id}"):
        st.markdown(f"**{task['title']}**")
        if task["description"]:
            st.markdown(task["description"])
        details = [PRIORITY[task["priority"]], due_label(task)]
        details += [f"#{tag.strip()}" for tag in task["tags"].split(",") if tag.strip()]
        st.markdown("  \n".join(d for d in details if d))
        next_status, label = {
            "todo": ("in progress", "Start ▶"),
            "in progress": ("done", "Done ✔"),
            "done": ("todo", "Reopen ↩"),
        }[status]
        st.button(label, key=f"move_{task_id}", on_click=move, args=(task_id, next_status))
        edit, delete = st.columns(2)
        with edit.popover("✏️"):
            edit_form(task)
        with delete.popover("🗑️"):
            st.write("Delete this task permanently?")
            st.button("Yes, delete", key=f"del_{task_id}", on_click=remove, args=(task_id,))


st.set_page_config(page_title="Task board", page_icon="📌", layout="wide")
st.markdown(STYLE, unsafe_allow_html=True)
st.title("📌 My task wall")
if st.session_state.pop("celebrate", False):
    st.balloons()

with st.sidebar:
    st.header("✏️ New sticky note")
    with st.form("add_task", clear_on_submit=True):
        title = st.text_input("Title")
        description = st.text_area("Details")
        priority = st.radio("Priority", list(PRIORITY), index=1,
                            format_func=PRIORITY.get, horizontal=True)
        due = st.date_input("Due date (optional)", None)
        tags = st.text_input("Tags", placeholder="work, study")
        if st.form_submit_button("Stick it on the wall", type="primary"):
            if not title.strip():
                st.warning("Please enter a title.")
            else:
                try:
                    call_tool("create_task", {
                        "title": title.strip(), "description": description,
                        "priority": priority, "tags": tags,
                        "due_date": due.isoformat() if due else "",
                    })
                    st.toast("Task added", icon="📌")
                except Exception as error:
                    st.error(f"Could not add the task: {error}")

try:
    tasks = call_tool("list_task")
except Exception as error:
    st.error(f"Cannot reach the MCP server. Start server.py first.\n\n{error}")
    st.stop()

for task in tasks:
    task["status"] = task["status"] if task["status"] in COLUMNS else "todo"
    task["priority"] = task["priority"] if task["priority"] in PRIORITY else "medium"

board, insights, chat = st.tabs(["📌 Board", "📊 Insights", "🤖 AI assistant"])

with board:
    all_tags = sorted({t.strip() for task in tasks for t in task["tags"].split(",") if t.strip()})
    search_box, tag_box = st.columns([2, 1])
    search = search_box.text_input("Search")
    picked = tag_box.multiselect("Filter by tag", all_tags)
    for column, (status, label) in zip(st.columns(3, gap="large"), COLUMNS.items()):
        matching = [
            t for t in tasks
            if t["status"] == status
            and search.lower() in f"{t['title']} {t['description']}".lower()
            and (not picked or set(picked) & {x.strip() for x in t["tags"].split(",")})
        ]
        with column:
            st.subheader(f"{label} ({len(matching)})")
            for task in matching:
                note(task)

with insights:
    done = sum(t["status"] == "done" for t in tasks)
    st.progress(done / len(tasks) if tasks else 0.0, text=f"{done} of {len(tasks)} tasks done")
    pending = [t for t in tasks if t["status"] != "done"]
    if pending:
        rows = [{"Priority": name, "Tasks": sum(t["priority"] == key for t in pending)}
                for key, name in PRIORITY.items()]
        chart = alt.Chart(alt.Data(values=rows)).mark_arc(innerRadius=70).encode(
            theta="Tasks:Q",
            color=alt.Color("Priority:N", scale=alt.Scale(domain=list(PRIORITY.values()), range=COLORS)),
            tooltip=["Priority:N", "Tasks:Q"],
        )
        st.subheader("Pending tasks by priority")
        st.altair_chart(chart)
    else:
        st.success("Nothing pending.")

with chat:
    history = st.session_state.setdefault("history", [])
    for message in history:
        st.chat_message(message["role"]).write(message["content"])
    question = st.chat_input("Example: create an urgent task to write README by tomorrow")
    if question:
        history.append({"role": "user", "content": question})
        try:
            with st.spinner("Working on it..."):
                history.append({"role": "assistant", "content": ask_agent(history)})
            st.rerun()
        except Exception as error:
            history.pop()
            st.error(f"AI assistant failed: {error}")