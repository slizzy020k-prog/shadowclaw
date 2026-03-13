import pytest
import os
import sqlite3
from shadowclaw.memory.sqlite_store import SQLiteStore

@pytest.fixture
def temp_db(tmp_path):
    db_path = tmp_path / "test_shadowclaw.db"
    return str(db_path)

def test_sqlite_store_session_management(temp_db):
    store = SQLiteStore(temp_db)
    
    # Create session
    store.create_session("sess-1")
    sessions = store.get_all_sessions()
    assert len(sessions) == 1
    assert sessions[0]["id"] == "sess-1"
    
    # Check session existence
    assert store.session_exists("sess-1") is True
    assert store.session_exists("sess-none") is False

def test_sqlite_store_message_persistence(temp_db):
    store = SQLiteStore(temp_db)
    store.create_session("sess-2")
    
    # Save messages
    store.save_message("sess-2", "user", "Hello")
    store.save_message("sess-2", "assistant", "Hi there")
    
    messages = store.get_session_messages("sess-2")
    assert len(messages) == 2
    assert messages[0]["role"] == "user"
    assert messages[0]["content"] == "Hello"
    assert messages[1]["role"] == "assistant"
    assert messages[1]["content"] == "Hi there"

def test_sqlite_store_session_deletion(temp_db):
    store = SQLiteStore(temp_db)
    store.create_session("sess-3")
    store.delete_session("sess-3")
    assert store.session_exists("sess-3") is False
