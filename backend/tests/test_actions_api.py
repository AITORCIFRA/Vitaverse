"""Tests for BitLife-style Actions system: /actions, /action, prison flow, countries expansion."""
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


def _create(client):
    r = client.post(f"{API}/life/create", json={}, timeout=60)
    assert r.status_code == 200, r.text
    return r.json()


def _resolve_pending(client, life_id):
    """Resolve any pending decision so we can age up / do actions."""
    life = client.get(f"{API}/life/{life_id}", timeout=20).json()
    if life.get("pending_decision"):
        client.post(f"{API}/life/{life_id}/decision", json={"option_index": 0}, timeout=30)


def _age_to(client, life_id, target_age, max_iter=40):
    """Advance the character to at least target_age; returns latest life dict."""
    life = client.get(f"{API}/life/{life_id}", timeout=20).json()
    iters = 0
    while life.get("alive") and life["age"] < target_age and iters < max_iter:
        _resolve_pending(client, life_id)
        r = client.post(f"{API}/life/{life_id}/age-up", json={}, timeout=60)
        assert r.status_code == 200, r.text
        life = r.json()
        iters += 1
    _resolve_pending(client, life_id)
    return client.get(f"{API}/life/{life_id}", timeout=20).json()


# ==================== /actions endpoint ====================
class TestActionsList:
    def test_actions_available_at_age_0(self, client):
        life = _create(client)
        try:
            r = client.get(f"{API}/life/{life['id']}/actions", timeout=20)
            assert r.status_code == 200
            data = r.json()
            assert "actions" in data
            assert isinstance(data["actions"], list)
            # At age 0 almost nothing should be available (most min_age >= 3)
            # hablar_padres min_age=3 so filtered out
            for a in data["actions"]:
                assert "id" in a and "categoria" in a and "label" in a and "emoji" in a
        finally:
            client.delete(f"{API}/life/{life['id']}", timeout=20)

    def test_actions_filter_by_age(self, client):
        life = _create(client)
        try:
            updated = _age_to(client, life["id"], 16)
            if not updated.get("alive"):
                pytest.skip("Character died before age 16")
            r = client.get(f"{API}/life/{life['id']}/actions", timeout=20)
            assert r.status_code == 200
            ids = [a["id"] for a in r.json()["actions"]]
            # By age 16 these basic teen actions should be present
            for expected in ["hablar_padres", "hacer_amigo", "ligar", "estudiar_mas", "meditar"]:
                assert expected in ids, f"Expected '{expected}' in actions at age {updated['age']}, got {ids}"
            # coche_lujo requires age 25 — should NOT be present
            assert "comprar_coche_lujo" not in ids
        finally:
            client.delete(f"{API}/life/{life['id']}", timeout=20)

    def test_actions_404_for_missing(self, client):
        r = client.get(f"{API}/life/NOPE/actions", timeout=20)
        assert r.status_code == 404


# ==================== /action POST endpoint ====================
class TestDoAction:
    def test_action_applies_and_increments_counter(self, client):
        life = _create(client)
        try:
            updated = _age_to(client, life["id"], 14)
            if not updated.get("alive"):
                pytest.skip("died early")
            before_events = len(updated["events"])
            before_counter = updated["flags"].get("acciones_este_anio", 0)
            r = client.post(f"{API}/life/{life['id']}/action",
                            json={"action_id": "meditar"}, timeout=30)
            assert r.status_code == 200, r.text
            after = r.json()
            assert len(after["events"]) == before_events + 1
            assert after["flags"]["acciones_este_anio"] == before_counter + 1
            # GET to verify persistence
            g = client.get(f"{API}/life/{life['id']}", timeout=20).json()
            assert g["flags"]["acciones_este_anio"] == after["flags"]["acciones_este_anio"]
        finally:
            client.delete(f"{API}/life/{life['id']}", timeout=20)

    def test_action_invalid_id_404(self, client):
        life = _create(client)
        try:
            r = client.post(f"{API}/life/{life['id']}/action",
                            json={"action_id": "no_such_action"}, timeout=20)
            assert r.status_code == 404
        finally:
            client.delete(f"{API}/life/{life['id']}", timeout=20)

    def test_max_4_actions_per_year(self, client):
        life = _create(client)
        try:
            updated = _age_to(client, life["id"], 14)
            if not updated.get("alive"):
                pytest.skip("died early")
            # Execute 4 meditar actions (no cost, no min-stat, min_age=10)
            for i in range(4):
                r = client.post(f"{API}/life/{life['id']}/action",
                                json={"action_id": "meditar"}, timeout=30)
                assert r.status_code == 200, f"action {i+1}: {r.text}"
            # 5th must 400
            r5 = client.post(f"{API}/life/{life['id']}/action",
                             json={"action_id": "meditar"}, timeout=30)
            assert r5.status_code == 400, r5.text
            assert "suficiente" in r5.text.lower() or "año" in r5.text.lower()
        finally:
            client.delete(f"{API}/life/{life['id']}", timeout=20)

    def test_age_up_resets_counter_and_pays_salary(self, client):
        life = _create(client)
        try:
            updated = _age_to(client, life["id"], 14)
            if not updated.get("alive"):
                pytest.skip("died early")
            # Do one action to bump counter
            client.post(f"{API}/life/{life['id']}/action",
                        json={"action_id": "meditar"}, timeout=30)
            g = client.get(f"{API}/life/{life['id']}", timeout=20).json()
            assert g["flags"]["acciones_este_anio"] >= 1
            _resolve_pending(client, life["id"])
            r = client.post(f"{API}/life/{life['id']}/age-up", json={}, timeout=60)
            assert r.status_code == 200, r.text
            after = r.json()
            assert after["flags"]["acciones_este_anio"] == 0
        finally:
            client.delete(f"{API}/life/{life['id']}", timeout=20)


# ==================== Prison flow ====================
class TestPrison:
    def test_prison_blocks_non_legal_actions(self, client):
        """Force prison via repeated robar_coche (w=5/10 for prison outcome)."""
        life = _create(client)
        try:
            updated = _age_to(client, life["id"], 17)
            if not updated.get("alive"):
                pytest.skip("died early")
            jailed = False
            # Try up to many attempts & age-ups to hit prison outcome
            for _ in range(25):
                g = client.get(f"{API}/life/{life['id']}", timeout=20).json()
                if not g.get("alive"):
                    break
                if g["flags"].get("en_prision"):
                    jailed = True
                    break
                if g["flags"].get("acciones_este_anio", 0) >= 4:
                    _resolve_pending(client, life["id"])
                    client.post(f"{API}/life/{life['id']}/age-up", json={}, timeout=60)
                    continue
                _resolve_pending(client, life["id"])
                r = client.post(f"{API}/life/{life['id']}/action",
                                json={"action_id": "robar_coche"}, timeout=30)
                # 200 or 400 (if not available); we keep trying
            if not jailed:
                pytest.skip("RNG didn't land in prison in 25 tries (probabilistic)")
            # While in prison, non-legal actions must be filtered out of /actions
            r = client.get(f"{API}/life/{life['id']}/actions", timeout=20)
            assert r.status_code == 200
            cats = {a["categoria"] for a in r.json()["actions"]}
            assert cats.issubset({"Legal"}), f"In prison should only see Legal, got {cats}"
            # And attempting a non-legal action directly should 400
            rr = client.post(f"{API}/life/{life['id']}/action",
                             json={"action_id": "meditar"}, timeout=30)
            assert rr.status_code == 400
            # age-up should decrement anios_prision_restantes
            g = client.get(f"{API}/life/{life['id']}", timeout=20).json()
            years_before = g["flags"]["anios_prision_restantes"]
            _resolve_pending(client, life["id"])
            after = client.post(f"{API}/life/{life['id']}/age-up", json={}, timeout=60).json()
            assert after["flags"]["anios_prision_restantes"] == max(0, years_before - 1)
        finally:
            client.delete(f"{API}/life/{life['id']}", timeout=20)


# ==================== Countries expansion ====================
class TestCountries:
    def test_variety_of_countries(self, client):
        countries = set()
        ids = []
        try:
            for _ in range(20):
                l = _create(client)
                ids.append(l["id"])
                countries.add(l["pais"])
            # Expect at least 8 distinct countries out of 20 random picks (from ~130)
            assert len(countries) >= 8, f"Only {len(countries)} distinct countries: {countries}"
        finally:
            for i in ids:
                client.delete(f"{API}/life/{i}", timeout=20)
