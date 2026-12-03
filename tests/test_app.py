from copy import deepcopy
from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient

from src.app import activities, app

BASE_ACTIVITIES = deepcopy(activities)


@pytest.fixture(autouse=True)
def reset_activities():
    activities.clear()
    activities.update(deepcopy(BASE_ACTIVITIES))
    yield
    activities.clear()
    activities.update(deepcopy(BASE_ACTIVITIES))


@pytest.fixture
def client():
    return TestClient(app)


def test_list_activities_returns_data_without_cache(client):
    response = client.get("/activities")

    assert response.status_code == 200
    assert response.json() == BASE_ACTIVITIES
    assert response.headers["cache-control"] == "no-store"


def test_signup_adds_participant_and_returns_success(client):
    email = "new.student@mergington.edu"

    response = client.post(
        f"/activities/{quote('Basketball Club', safe='')}/signup",
        params={"email": email},
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": f"Signed up {email} for Basketball Club"
    }
    assert email in client.get("/activities").json()["Basketball Club"]["participants"]


@pytest.mark.parametrize(
    ("activity", "email", "status_code", "detail"),
    [
        ("Unknown Club", "student@mergington.edu", 404, "Activity not found"),
        (
            "Chess Club",
            "michael@mergington.edu",
            400,
            "Student is already signed up for this activity",
        ),
    ],
)
def test_signup_rejects_unknown_activity_and_duplicate(
    client, activity, email, status_code, detail
):
    response = client.post(
        f"/activities/{quote(activity, safe='')}/signup",
        params={"email": email},
    )

    assert response.status_code == status_code
    assert response.json()["detail"] == detail


def test_unregister_removes_participant_and_returns_success(client):
    activity = "Chess Club"
    email = "michael@mergington.edu"

    response = client.delete(
        f"/activities/{quote(activity, safe='')}/participants/{quote(email, safe='')}"
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": f"Unregistered {email} from {activity}"
    }
    assert email not in client.get("/activities").json()[activity]["participants"]


@pytest.mark.parametrize(
    ("activity", "email", "detail"),
    [
        ("Unknown Club", "student@mergington.edu", "Activity not found"),
        ("Chess Club", "not-signed-up@mergington.edu", "Participant not found"),
    ],
)
def test_unregister_rejects_unknown_activity_or_participant(
    client, activity, email, detail
):
    response = client.delete(
        f"/activities/{quote(activity, safe='')}/participants/{quote(email, safe='')}"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == detail


def test_root_redirects_to_static_index(client):
    response = client.get("/", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "/static/index.html"
