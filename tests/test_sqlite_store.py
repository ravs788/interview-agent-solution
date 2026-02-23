from backend.sqlite_store import SqliteConfig, SqliteSessionStore


def test_sqlite_store_persists_session_and_turns(tmp_path):
    db_path = tmp_path / "test.db"
    store = SqliteSessionStore(SqliteConfig(db_path=str(db_path)))

    session = store.create(track="principal_engineer")
    assert session.session_id

    store.append_turn(
        session.session_id,
        bucket="fundamentals",
        question="q1",
        answer="a1",
        score=4,
        feedback="fb",
    )

    loaded = store.get(session.session_id)
    assert loaded.session_id == session.session_id
    assert loaded.track == "principal_engineer"
    assert len(loaded.history) == 1
    assert loaded.history[0].question == "q1"
    assert loaded.history[0].score == 4


def test_sqlite_store_delete_marks_ended(tmp_path):
    db_path = tmp_path / "test.db"
    store = SqliteSessionStore(SqliteConfig(db_path=str(db_path)))

    session = store.create(track="qa_manager")
    store.delete(session.session_id)

    # Should still be retrievable after "delete" (logical end)
    loaded = store.get(session.session_id)
    assert loaded.session_id == session.session_id
