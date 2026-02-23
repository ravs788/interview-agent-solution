from backend.interviewer_logic import Interviewer
from backend.question_bank import QuestionBank
from backend.session_state import SessionState


def test_bucket_progression_stays_on_low_score(tmp_path):
    bank_path = tmp_path / "bank.json"
    bank_path.write_text(
        """
        {
          "t": {
            "b1": {"questions": ["q1"], "follow_ups": ["fu1"]},
            "b2": {"questions": ["q2"], "follow_ups": []}
          }
        }
        """,
        encoding="utf-8",
    )
    bank = QuestionBank.load(bank_path)
    interviewer = Interviewer(bank=bank, bucket_order=["b1", "b2"])

    session = SessionState(session_id="s", track="t")
    session.current_bucket = "b1"
    session.asked_in_bucket = 2

    nxt = interviewer.choose_next_question(session=session, track="t", last_score=2)
    assert nxt.bucket == "b1"


def test_bucket_progression_moves_on_high_score_after_two_questions(tmp_path):
    bank_path = tmp_path / "bank.json"
    bank_path.write_text(
        """
        {
          "t": {
            "b1": {"questions": ["q1"], "follow_ups": []},
            "b2": {"questions": ["q2"], "follow_ups": []}
          }
        }
        """,
        encoding="utf-8",
    )
    bank = QuestionBank.load(bank_path)
    interviewer = Interviewer(bank=bank, bucket_order=["b1", "b2"])

    session = SessionState(session_id="s", track="t")
    session.current_bucket = "b1"
    session.asked_in_bucket = 2

    nxt = interviewer.choose_next_question(session=session, track="t", last_score=4)
    assert nxt.bucket == "b2"


def test_avoids_repeating_questions_when_possible(tmp_path):
    bank_path = tmp_path / "bank.json"
    bank_path.write_text(
        """
        {
          "t": {
            "b1": {"questions": ["q1", "q2"], "follow_ups": []}
          }
        }
        """,
        encoding="utf-8",
    )
    bank = QuestionBank.load(bank_path)
    interviewer = Interviewer(bank=bank, bucket_order=["b1"])

    session = SessionState(session_id="s", track="t")
    session.current_bucket = "b1"
    session.asked_questions.add("q1")

    nxt = interviewer.choose_next_question(session=session, track="t", last_score=None)
    assert nxt.question in {"q1", "q2"}
    assert nxt.question != "q1"
