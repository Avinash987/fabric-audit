import copy
import json
from pathlib import Path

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
# Parser tests: one node's real lldpcli output in, Links out.
# ---------------------------------------------------------------------------
def cable(a: str, b: str) -> tuple:
    """The key() of a cable written like the plan: cable("leaf1:eth1", "spine1:eth1")."""
    (dev_a, port_a), (dev_b, port_b) = a.split(":"), b.split(":")
    link = Link(
        interface_a={"device": dev_a, "port": port_a},
        interface_b={"device": dev_b, "port": port_b},
    )
    return link.key()


def keys(links: list[Link]) -> set:
    return {link.key() for link in links}


def test_leaf_reports_its_cables():
    links = parse_neighbors("leaf1", load("leaf1"))

    # leaf1's three cables from lab/fabric.clab.yml.
    expected = {
        # cable("leaf1:eth?", "spine?:eth?"),
        cable("leaf1:eth1", "spine1:eth1"),
        cable("leaf1:eth2", "spine2:eth1"),
        cable("leaf1:eth3", "host1:eth1"),
    }
    assert keys(links) == expected
    # interface_a is always the reporting node.
    assert all(link.interface_a.device == "leaf1" for link in links)


def test_single_neighbor():
    links = parse_neighbors("host1", load("host1"))

    # One neighbor in, exactly one Link out.
    expected = set({cable("host1:eth1", "leaf1:eth3")})
    assert keys(links) == expected


def with_eth0_neighbor() -> dict:
    """host1's real output, plus a fake neighbor heard on the management port."""
    data = copy.deepcopy(load("host1"))
    # Append a copy, so the real eth1 neighbor survives: a filter test needs a survivor.

    neighbors = data["lldp"][0]["interface"]
    fake = copy.deepcopy(neighbors[0])
    fake["name"] = "eth0"
    neighbors.append(fake)
    return data


def test_management_port_is_not_a_cable():
    links = parse_neighbors("host1", with_eth0_neighbor())

    # Only host1's real cable is left, and no Link has eth0 on either end.
    expected = set({cable("host1:eth1", "leaf1:eth3")})
    assert keys(links) == expected
    assert all(
        link.interface_a.port != "eth0" and link.interface_b.port != "eth0"
        for link in links
    )


def test_no_neighbors_gives_no_links():
    # {"lldp": [{}]}: no "interface" key means no neighbors, not an error.
    assert parse_neighbors("empty", load("empty")) == []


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
