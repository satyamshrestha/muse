from uuid import uuid4
from unittest.mock import Mock
import pytest

from app.models.user import User
from app.services.user_interest_service import (
    UserInterestService,
    UserInterestValidationError,
)


def create_user(db) -> User:
    user = User(
        email=f"{uuid4().hex}@example.com",
        password_hash="test-hash",
        display_name="Interest Service Test",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def test_replace_normalizes_and_deduplicates_interests(db):
    user = create_user(db)
    service = UserInterestService(db)

    records = service.replace_for_user(
        user.id,
        [" Programming ", "Music", "programming", "Travel"],
    )

    assert [record.interest for record in records] == [
        "Programming", "Music", "Travel"
    ]


@pytest.mark.parametrize(
    "interests",
    [
        [""],
        ["   "],
        ["x" * 101],
        ["Programming"] * 51,
    ],
)
def test_replace_rejects_invalid_interests(db, interests):
    user = create_user(db)
    service = UserInterestService(db)

    with pytest.raises(UserInterestValidationError):
        service.replace_for_user(user.id, interests)


def test_replace_with_empty_list_clears_interests(db):
    user = create_user(db)
    service = UserInterestService(db)

    service.replace_for_user(user.id, ["Programming", "Music"])
    result = service.replace_for_user(user.id, [])

    assert result == []
    assert service.get_for_user(user.id) == []


def test_get_interests_is_user_scoped(db):
    user = create_user(db)
    other_user = create_user(db)
    service = UserInterestService(db)

    service.replace_for_user(user.id, ["Programming"])
    service.replace_for_user(other_user.id, ["Cooking"])

    assert [
        record.interest for record in service.get_for_user(user.id)
    ] == ["Programming"]

    assert [
        record.interest
        for record in service.get_for_user(other_user.id)
    ] == ["Cooking"]


def test_invalid_replacement_preserves_existing_interests(db):
    user = create_user(db)
    service = UserInterestService(db)

    service.replace_for_user(user.id, ["Programming"])

    with pytest.raises(UserInterestValidationError):
        service.replace_for_user(user.id, ["", "Music"])

    assert [
        record.interest for record in service.get_for_user(user.id)
    ] == ["Programming"]


def test_replace_rolls_back_when_repository_fails(db, monkeypatch):
    user = create_user(db)
    service = UserInterestService(db)

    rollback_mock = Mock()
    commit_mock = Mock()

    def fail_replace(**kwargs):
        raise RuntimeError("Database write failed")

    monkeypatch.setattr(
        service.repository,
        "replace_for_user",
        fail_replace,
    )
    monkeypatch.setattr(db, "rollback", rollback_mock)
    monkeypatch.setattr(db, "commit", commit_mock)

    with pytest.raises(RuntimeError, match="Database write failed"):
        service.replace_for_user(user.id, ["Programming"])

    rollback_mock.assert_called_once()
    commit_mock.assert_not_called()