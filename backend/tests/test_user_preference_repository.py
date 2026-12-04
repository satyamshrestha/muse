from uuid import uuid4

from app.models.user import User
from app.repositories.user_preference_repository import (
    UserPreferenceRepository,
)


def create_user(db) -> User:
    user = User(
        email=f"{uuid4().hex}@example.com",
        password_hash="test-hash",
        display_name="Preference Repository Test",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def test_different_users_can_have_the_same_preference_key(db):
    user = create_user(db)
    other_user = create_user(db)
    repository = UserPreferenceRepository(db)

    repository.replace_for_user(
        user.id,
        {"theme": "dark"},
    )
    repository.replace_for_user(
        other_user.id,
        {"theme": "light"},
    )
    db.commit()

    user_preferences = repository.get_by_user_id(user.id)
    other_user_preferences = repository.get_by_user_id(other_user.id)

    assert [(item.key, item.value) for item in user_preferences] == [
        ("theme", "dark")
    ]
    assert [(item.key, item.value) for item in other_user_preferences] == [
        ("theme", "light")
    ]