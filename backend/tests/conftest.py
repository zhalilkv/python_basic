import pytest

from app import create_app

HEADERS = {"X-Requested-With": "PythonBasics"}


@pytest.fixture
def app(tmp_path):
    return create_app({"TESTING": True, "DATABASE": str(tmp_path / "test.sqlite")})


@pytest.fixture
def client(app):
    return app.test_client()


class Api:
    def __init__(self, client):
        self.client = client

    def get(self, url):
        return self.client.get(url)

    def post(self, url, json=None):
        return self.client.post(url, json=json or {}, headers=HEADERS)

    def register(self, username="student", password="secret123"):
        return self.post("/api/auth/register", {"username": username, "password": password})


@pytest.fixture
def api(client):
    return Api(client)
