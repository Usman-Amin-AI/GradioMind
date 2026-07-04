import tempfile
from pathlib import Path

from persistence import ChatPersistence


def test_persistence_append_and_retrieve_messages():
    with tempfile.TemporaryDirectory() as tempdir:
        db_path = Path(tempdir) / "test_chat.db"
        persistence = ChatPersistence(db_path=str(db_path))
        session_id = "session-1"

        persistence.create_session(session_id)
        persistence.append_message(session_id, "user", "Hello")
        persistence.append_message(session_id, "assistant", "Hi there.")

        messages = persistence.get_messages(session_id)

        assert messages == [
            {"role": "user", "content": "Hello"},
            {"role": "assistant", "content": "Hi there."},
        ]


def test_delete_last_assistant_response_removes_only_assistant_message():
    with tempfile.TemporaryDirectory() as tempdir:
        db_path = Path(tempdir) / "test_chat.db"
        persistence = ChatPersistence(db_path=str(db_path))
        session_id = "session-2"

        persistence.create_session(session_id)
        persistence.append_message(session_id, "user", "What is your name?")
        persistence.append_message(session_id, "assistant", "I am GradioMind.")

        assert persistence.delete_last_assistant_response(session_id) is True
        assert persistence.get_messages(session_id) == [
            {"role": "user", "content": "What is your name?"},
        ]


def test_delete_session_removes_all_messages():
    with tempfile.TemporaryDirectory() as tempdir:
        db_path = Path(tempdir) / "test_chat.db"
        persistence = ChatPersistence(db_path=str(db_path))
        session_id = "session-3"

        persistence.create_session(session_id)
        persistence.append_message(session_id, "user", "One")
        persistence.append_message(session_id, "assistant", "Two")

        persistence.delete_session(session_id)

        assert persistence.session_exists(session_id) is False
