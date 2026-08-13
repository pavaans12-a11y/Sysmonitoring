"""Tests for authentication behaviour."""

from app.extensions import db
from app.models.user import User


def test_login_page_loads(client):
    response = client.get("/login")
    assert response.status_code == 200


def test_default_admin_account_exists(app):
    with app.app_context():
        user = db.session.query(User).filter(User.username == "admin").first()
        assert user is not None
        assert user.password_hash != "admin123"  # never plaintext
        assert user.check_password("admin123")


def test_login_success_creates_session(client):
    response = client.post(
        "/login",
        data={"username": "admin", "password": "admin123"},
        follow_redirects=False,
    )
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/dashboard")
    with client.session_transaction() as sess:
        assert sess.get("user_id") is not None


def test_login_wrong_password_rejected(client):
    response = client.post(
        "/login",
        data={"username": "admin", "password": "wrong-password"},
    )
    assert response.status_code == 200
    assert b"Invalid username or password" in response.data


def test_logout_clears_session(client):
    client.post("/login", data={"username": "admin", "password": "admin123"})
    response = client.get("/logout", follow_redirects=False)
    assert response.status_code == 302
    with client.session_transaction() as sess:
        assert "user_id" not in sess

    # After logout the dashboard is protected again.
    response = client.get("/dashboard")
    assert response.status_code == 302


def test_login_redirects_authenticated_user(client):
    client.post("/login", data={"username": "admin", "password": "admin123"})
    response = client.get("/login", follow_redirects=False)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/dashboard")
