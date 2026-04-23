import os
import pytest
import requests

BASE_URL = os.environ.get('EXPO_PUBLIC_BACKEND_URL', 'https://full-life-journey.preview.emergentagent.com').rstrip('/')
API = f"{BASE_URL}/api"

@pytest.fixture(scope="module")
def client():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


@pytest.fixture(scope="module")
def created_life(client):
    r = client.post(f"{API}/life/create", json={}, timeout=60)
    assert r.status_code == 200, r.text
    data = r.json()
    yield data
    client.delete(f"{API}/life/{data['id']}", timeout=20)


class TestRoot:
    def test_root(self, client):
        r = client.get(f"{API}/", timeout=20)
        assert r.status_code == 200
        assert "message" in r.json()


class TestLifeCreate:
    def test_create_has_fields(self, created_life):
        keys = ["id", "nombre", "pais", "ciudad", "clase_social", "padre", "madre",
                "personalidad", "stats", "nacimiento_narrativa", "year_born", "events"]
        for k in keys:
            assert k in created_life, f"missing {k}"
        # stats contains 7 expected keys
        for s in ["salud", "felicidad", "inteligencia", "apariencia", "salud_mental", "dinero", "talento"]:
            assert s in created_life["stats"]
        # narrative present & non-empty
        assert isinstance(created_life["nacimiento_narrativa"], str)
        assert len(created_life["nacimiento_narrativa"]) > 20
        # initial chapter event
        assert len(created_life["events"]) >= 1
        assert created_life["events"][0].get("is_chapter") is True
        assert created_life["alive"] is True

    def test_get_persisted(self, client, created_life):
        r = client.get(f"{API}/life/{created_life['id']}", timeout=20)
        assert r.status_code == 200
        assert r.json()["id"] == created_life["id"]


class TestAgeUp:
    def test_age_up_increments(self, client, created_life):
        life_id = created_life["id"]
        r = client.post(f"{API}/life/{life_id}/age-up", json={}, timeout=60)
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["age"] == 1
        assert data["current_year"] == created_life["year_born"] + 1
        assert len(data["events"]) >= len(created_life["events"])

    def test_age_up_many_and_decisions(self, client, created_life):
        life_id = created_life["id"]
        decision_seen = False
        chapter_transitions = 0
        death_seen = False
        for _ in range(100):
            life = client.get(f"{API}/life/{life_id}", timeout=20).json()
            if not life.get("alive"):
                death_seen = True
                assert life.get("obituario")
                assert len(life["obituario"]) > 20
                break
            if life.get("pending_decision"):
                decision_seen = True
                # resolve decision with option 0
                dr = client.post(f"{API}/life/{life_id}/decision", json={"option_index": 0}, timeout=30)
                assert dr.status_code == 200
                after = dr.json()
                assert after.get("pending_decision") is None
                continue
            r = client.post(f"{API}/life/{life_id}/age-up", json={}, timeout=60)
            assert r.status_code == 200, r.text
            data = r.json()
            chapter_transitions += sum(1 for e in data["events"] if e.get("is_chapter"))
        # after 100 iterations we should have seen at least one chapter transition
        assert chapter_transitions >= 2, f"only {chapter_transitions} chapter events"
        # decision should appear at some point during adolescencia/juventud
        assert decision_seen, "no decision appeared in 100 iterations"
        # record final
        pytest.final_alive = not death_seen


class TestListShareDelete:
    def test_list(self, client, created_life):
        r = client.get(f"{API}/lives", timeout=20)
        assert r.status_code == 200
        assert any(l["id"] == created_life["id"] for l in r.json())

    def test_share(self, client, created_life):
        r = client.get(f"{API}/life/{created_life['id']}/share", timeout=20)
        assert r.status_code == 200
        assert "text" in r.json()
        assert created_life["nombre"] in r.json()["text"]

    def test_get_404(self, client):
        r = client.get(f"{API}/life/nonexistent-id", timeout=20)
        assert r.status_code == 404

    def test_decision_no_pending_400(self, client, created_life):
        # ensure no pending decision; attempt decision -> 400
        life = client.get(f"{API}/life/{created_life['id']}", timeout=20).json()
        if not life.get("pending_decision"):
            r = client.post(f"{API}/life/{created_life['id']}/decision", json={"option_index": 0}, timeout=20)
            assert r.status_code == 400
