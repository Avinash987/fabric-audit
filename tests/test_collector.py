import json
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from fabric_audit.collector import collect, load_topology, parse_neighbors
from fabric_audit.main import app, observed_links
from fabric_audit.models import Link

FIXTURES = Path(__file__).parent / "fixtures" / "lldp"
TOPOLOGY = Path(__file__).parent.parent / "lab" / "fabric.clab.yml"


def load(name: str) -> dict:
    """Real `lldpcli` JSON, saved from the running lab."""
    return json.loads((FIXTURES / f"{name}.json").read_text())


def fixture_runner(node: str) -> str:
    """Stands in for docker exec: returns the saved output for that node."""
    return (FIXTURES / f"{node}.json").read_text()


# ---------------------------------------------------------------------------
# Parser tests: TODO(learn). Replace each pytest.skip with real asserts.
# Write the assert FIRST, watch it fail, then make it pass.
# ---------------------------------------------------------------------------
def test_leaf_reports_its_cables():
    links = parse_neighbors("leaf1", load("leaf1"))  # noqa: F841
    # TODO: which cables should leaf1 report? Check lab/fabric.clab.yml.
    #       Compare link.key() values, not whole objects.
    pytest.skip("TODO")


def test_single_neighbor():
    # TODO: host1.json has ONE neighbor. With json0 its shape matches leaf1.json
    #       (a list with one item). What Link should it give?
    pytest.skip("TODO")


def test_management_port_is_not_a_cable():
    # TODO: the saved samples have no eth0 (lldpd -I stops it at the source).
    #       If you decided the parser should also guard against eth0, build a tiny
    #       input dict by hand that has an eth0 neighbor and prove it is dropped.
    #       If you decided to trust the lab, delete this test and say why in your notes.
    pytest.skip("TODO")


def test_no_neighbors_gives_no_links():
    # TODO: empty.json is `{"lldp": [{}]}`. Which key is missing?
    pytest.skip("TODO")


# ---------------------------------------------------------------------------
# Whole-fabric tests: given. They go green once the parser and dedupe work.
# ---------------------------------------------------------------------------
def expected_keys() -> set:
    """The cabling plan from fabric.clab.yml, as Link keys."""
    topo = yaml.safe_load(TOPOLOGY.read_text())
    keys = set()
    for cable in topo["topology"]["links"]:
        a, b = (end.split(":") for end in cable["endpoints"])
        link = Link(
            interface_a={"device": a[0], "port": a[1]},
            interface_b={"device": b[0], "port": b[1]},
        )
        keys.add(link.key())
    return keys


def test_saved_lab_matches_the_plan():
    _, nodes = load_topology(TOPOLOGY)
    links = collect(nodes, fixture_runner)
    assert {link.key() for link in links} == expected_keys()
    assert len(links) == len(expected_keys())  # one Link per cable, no duplicates


def test_observed_endpoint_returns_links():
    _, nodes = load_topology(TOPOLOGY)
    app.dependency_overrides[observed_links] = lambda: collect(nodes, fixture_runner)
    try:
        response = TestClient(app).get("/observed")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    body = response.json()
    assert len(body) == len(expected_keys())
    assert set(body[0]) == {"interface_a", "interface_b"}
