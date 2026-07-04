import gradio as gr
import threading
from typing import Dict, Iterator, List, Optional, Tuple
from uuid import uuid4
from moderation import MODERATION_WARNING, log_flagged_interaction, scan_output, scan_user_input
from providers.factory import get_provider
from persistence import ChatPersistence

Message = Dict[str, str]

stop_events: dict[str, threading.Event] = {}
stop_lock = threading.Lock()


def start_generation(session_id: str) -> threading.Event:
    with stop_lock:
        event = stop_events.get(session_id)
        if event is None:
            event = threading.Event()
            stop_events[session_id] = event
        else:
            event.clear()
    return event


def request_stop(session_id: str) -> str:
    with stop_lock:
        event = stop_events.get(session_id)
        if event:
            event.set()
    return "Generation stopped."


class ChatHistory:
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.persistence = ChatPersistence()
        self.persistence.create_session(session_id)

    def get_history(self) -> List[Message]:
        return self.persistence.get_messages(self.session_id)

    def add_message(self, role: str, content: str) -> None:
        self.persistence.append_message(self.session_id, role, content)

    def delete_history(self) -> None:
        self.persistence.delete_session(self.session_id)

    def delete_last_assistant_response(self) -> bool:
        return self.persistence.delete_last_assistant_response(self.session_id)

    def get_pairs(self) -> List[Tuple[str, str]]:
        messages = self.get_history()
        pairs: List[Tuple[str, str]] = []
        last_user: Optional[str] = None
        for message in messages:
            if message["role"] == "user":
                last_user = message["content"]
            elif message["role"] == "assistant" and last_user is not None:
                pairs.append((last_user, message["content"]))
                last_user = None
        return pairs

provider = get_provider()


def get_or_create_session_id(session_id: Optional[str]) -> str:
    return session_id if session_id else str(uuid4())


def stream_response(messages: List[Message]) -> Iterator[str]:
    for chunk in provider.generate(messages):
        yield chunk


def chatbot_response(user_input: str, session_id: str) -> Iterator[Tuple[List[Tuple[str, str]], str, str, str]]:
    session_id = get_or_create_session_id(session_id)
    history_store = ChatHistory(session_id)
    generate_event = start_generation(session_id)

    history_store.add_message("user", user_input)
    flagged_input, input_reason = scan_user_input(user_input)
    if flagged_input:
        assistant_text = MODERATION_WARNING
        history_store.add_message("assistant", assistant_text)
        log_flagged_interaction(session_id, user_input, assistant_text, input_reason)
        yield history_store.get_pairs(), session_id, session_id, "Input blocked by safety moderation."
        return

    messages = history_store.get_history()
    pairs = history_store.get_pairs()
    last_user = messages[-1]["content"] if messages and messages[-1]["role"] == "user" else ""
    assistant_text = ""

    yield pairs + [(last_user, assistant_text)], session_id, session_id, "Generating..."

    for chunk in stream_response(messages):
        if generate_event.is_set():
            yield pairs + [(last_user, assistant_text)], session_id, session_id, "Generation stopped."
            return

        next_text = assistant_text + chunk
        flagged_output, output_reason = scan_output(next_text)
        if flagged_output:
            assistant_text = MODERATION_WARNING
            history_store.add_message("assistant", assistant_text)
            log_flagged_interaction(session_id, user_input, assistant_text, output_reason)
            yield pairs + [(last_user, assistant_text)], session_id, session_id, "Response blocked by safety moderation."
            return

        assistant_text = next_text
        yield pairs + [(last_user, assistant_text)], session_id, session_id, "Generating..."

    history_store.add_message("assistant", assistant_text)
    yield history_store.get_pairs(), session_id, session_id, "Done."


def regenerate_last_response(session_id: str) -> Iterator[Tuple[List[Tuple[str, str]], str, str, str]]:
    session_id = get_or_create_session_id(session_id)
    history_store = ChatHistory(session_id)
    if not history_store.delete_last_assistant_response():
        yield history_store.get_pairs(), session_id, session_id, "Nothing to regenerate."
        return

    messages = history_store.get_history()
    if not messages or messages[-1]["role"] != "user":
        yield history_store.get_pairs(), session_id, session_id, "No user prompt to regenerate."
        return

    pairs = history_store.get_pairs()
    last_user = messages[-1]["content"]
    assistant_text = ""
    generate_event = start_generation(session_id)

    yield pairs + [(last_user, assistant_text)], session_id, session_id, "Regenerating..."

    for chunk in stream_response(messages):
        if generate_event.is_set():
            yield pairs + [(last_user, assistant_text)], session_id, session_id, "Generation stopped."
            return

        next_text = assistant_text + chunk
        flagged_output, output_reason = scan_output(next_text)
        if flagged_output:
            assistant_text = MODERATION_WARNING
            history_store.add_message("assistant", assistant_text)
            log_flagged_interaction(session_id, "<regeneration>", assistant_text, output_reason)
            yield pairs + [(last_user, assistant_text)], session_id, session_id, "Response blocked by safety moderation."
            return

        assistant_text = next_text
        yield pairs + [(last_user, assistant_text)], session_id, session_id, "Regenerating..."

    history_store.add_message("assistant", assistant_text)
    yield history_store.get_pairs(), session_id, session_id, "Done."


def new_conversation(session_id: str) -> Tuple[List[Tuple[str, str]], str, str]:
    session_id = get_or_create_session_id(session_id)
    history_store = ChatHistory(session_id)
    history_store.delete_history()
    history_store = ChatHistory(session_id)
    return [], session_id, session_id


def download_chat(session_id: str) -> str:
    session_id = get_or_create_session_id(session_id)
    history_store = ChatHistory(session_id)
    pairs = history_store.get_pairs()
    chat_text = "\n\n".join([f"User: {user}\nBot: {bot}" for user, bot in pairs])
    safe_session = session_id.replace("/", "_").replace("..", "")
    file_name = f"chat_history_{safe_session}.txt"
    with open(file_name, "w", encoding="utf-8") as file:
        file.write(chat_text)
    return file_name


def create_interface() -> gr.Blocks:
    sidebar_css = """
    body {
        background: #030712;
        color: #e2e8f0;
    }
    .gradio-container {
        padding: 18px;
        background: transparent;
    }
    .rail-panel {
        background: #02060f;
        border-radius: 24px;
        padding: 20px;
        border: 1px solid rgba(148, 163, 184, 0.12);
        box-shadow: 0 24px 50px rgba(0, 0, 0, 0.35);
    }
    .sidebar-card,
    .main-panel {
        background: #111827;
        border-radius: 24px;
        padding: 24px;
        border: 1px solid rgba(148, 163, 184, 0.16);
        box-shadow: 0 24px 50px rgba(15, 23, 42, 0.25);
    }
    .gradio-chatbot {
        border-radius: 20px;
        background: #0f172a;
        border: 1px solid rgba(148, 163, 184, 0.12);
    }
    .gradio-chatbot .message {
        border-radius: 20px;
        padding: 18px 20px;
        margin-bottom: 10px;
        font-size: 15px;
        line-height: 1.7;
    }
    .gradio-chatbot .message.user {
        background: #1f2937;
        color: #e2e8f0;
        align-self: flex-end;
    }
    .gradio-chatbot .message.assistant {
        background: linear-gradient(135deg, #172554, #0f172a);
        color: #e2e8f0;
        align-self: flex-start;
    }
    .gr-button {
        border-radius: 16px;
        min-height: 50px;
    }
    .gr-button.primary {
        background: linear-gradient(135deg, #6366f1, #22c55e);
        color: white;
        border: none;
    }
    .gr-button.secondary {
        background: #111827;
        color: #cbd5e1;
        border: 1px solid rgba(148, 163, 184, 0.18);
    }
    .prompt-row .gr-textbox {
        border-radius: 18px;
        background: #0f172a;
        color: #e2e8f0;
        border: 1px solid rgba(148, 163, 184, 0.18);
    }
    .status-box .gr-textbox {
        background: #0f172a;
        color: #e2e8f0;
        border: 1px solid rgba(148, 163, 184, 0.18);
    }
    .header-title {
        font-size: 1.65rem;
        font-weight: 700;
        margin-bottom: 8px;
    }
    .header-subtitle {
        color: #94a3b8;
        margin-top: 0;
    }
    .rail-title {
        font-size: 1rem;
        font-weight: 700;
        margin-bottom: 18px;
        color: #f8fafc;
    }
    .conversation-item {
        padding: 14px 16px;
        margin-bottom: 10px;
        border-radius: 16px;
        background: #0f172a;
        color: #e2e8f0;
        border: 1px solid rgba(148, 163, 184, 0.12);
    }
    .conversation-item.active {
        background: linear-gradient(135deg, #334155, #0f172a);
        border-color: rgba(99, 102, 241, 0.45);
    }
    """

    with gr.Blocks(title="GradioMind", theme="default", css=sidebar_css) as demo:
        with gr.Row():
            with gr.Column(scale=0.8, min_width=220, elem_classes="rail-panel"):
                gr.Markdown("<div class='rail-title'>Conversations</div>")
                new_session_button = gr.Button("+ New chat", variant="secondary")
                gr.Markdown(
                    "<div class='conversation-item active'>Current session</div>"
                    "<div class='conversation-item'>Session 2</div>"
                    "<div class='conversation-item'>Session 3</div>"
                )
                gr.Markdown("---")
                gr.Markdown(
                    "<p style='color:#94a3b8'>Start a new chat anytime, or use the current session to continue the conversation.</p>"
                )

            with gr.Column(scale=1.2, min_width=300, elem_classes="sidebar-card"):
                gr.Markdown(
                    "<div class='header-title'>GradioMind</div>\n"
                    "<div class='header-subtitle'>A modern AI assistant with persistence, streaming, and safety.</div>",
                    elem_id="sidebar-header",
                )
                session_id_state = gr.State(str(uuid4()))
                session_display = gr.Textbox(label="Session ID", interactive=False)
                status_text = gr.Textbox(label="Status", interactive=False, value="Ready", elem_classes="status-box")

                with gr.Row():
                    download_button = gr.Button("Export History", variant="secondary")
                    stop_button = gr.Button("Stop Generating", variant="secondary")

                with gr.Row():
                    regenerate_button = gr.Button("Regenerate Response", variant="secondary")
                    gr.HTML("<div style='flex:1'></div>")

                gr.Markdown("---")
                gr.Markdown(
                    "### Quick actions\n- Ask questions in the prompt area.\n- System handles session persistence.\n- Safety moderation logs flagged content."
                )

            with gr.Column(scale=3, elem_classes="main-panel"):
                gr.Markdown(
                    "<div class='header-title'>Chat</div>\n"
                    "<div class='header-subtitle'>Streamed responses, conversation memory, and fast controls.</div>",
                    elem_id="main-header",
                )
                chatbot = gr.Chatbot(label="Conversation", height=640)
                user_input = gr.Textbox(
                    lines=3,
                    placeholder="Type a message...",
                    label="",
                    interactive=True,
                    elem_classes="prompt-row",
                )
                file_output = gr.File(label="Download History", visible=False)

                with gr.Row():
                    send_button = gr.Button("Send", variant="primary")
                    gr.HTML("<div style='width: 1rem'></div>")
                    gr.HTML("<div style='color:#94a3b8;padding-top:0.9rem'>Press Enter to send</div>")

        send_button.click(
            fn=chatbot_response,
            inputs=[user_input, session_id_state],
            outputs=[chatbot, session_id_state, session_display, status_text],
        )

        stop_button.click(
            fn=request_stop,
            inputs=[session_id_state],
            outputs=[status_text],
        )

        regenerate_button.click(
            fn=regenerate_last_response,
            inputs=[session_id_state],
            outputs=[chatbot, session_id_state, session_display, status_text],
        )

        new_session_button.click(
            fn=new_conversation,
            inputs=[session_id_state],
            outputs=[chatbot, session_id_state, session_display, status_text],
        )

        download_button.click(
            fn=download_chat,
            inputs=[session_id_state],
            outputs=[file_output],
        )

        user_input.submit(
            fn=chatbot_response,
            inputs=[user_input, session_id_state],
            outputs=[chatbot, session_id_state, session_display, status_text],
        )

    return demo


if __name__ == "__main__":
    create_interface().launch(share=True)
