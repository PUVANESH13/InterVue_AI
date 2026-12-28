"""Unit tests for interview session state machine transitions."""

import pytest

from backend.schemas.interview import InterviewStatus
from backend.services.interview_service import InterviewServiceError, validate_transition


def test_valid_happy_path_transitions():
    validate_transition(InterviewStatus.CREATED.value, InterviewStatus.PREPARING.value)
    validate_transition(InterviewStatus.PREPARING.value, InterviewStatus.READY.value)
    validate_transition(InterviewStatus.READY.value, InterviewStatus.IN_PROGRESS.value)
    validate_transition(InterviewStatus.IN_PROGRESS.value, InterviewStatus.COMPLETED.value)


def test_invalid_skip_to_completed_rejected():
    with pytest.raises(InterviewServiceError) as exc:
        validate_transition(InterviewStatus.CREATED.value, InterviewStatus.COMPLETED.value)
    assert exc.value.status_code == 409


def test_cannot_reopen_completed_interview():
    with pytest.raises(InterviewServiceError):
        validate_transition(InterviewStatus.COMPLETED.value, InterviewStatus.IN_PROGRESS.value)


def test_failed_interview_can_retry_preparing():
    validate_transition(InterviewStatus.FAILED.value, InterviewStatus.PREPARING.value)
