"""
Collect what is actually cabled: ask every node who it hears over LLDP.

Three layers, kept apart on purpose:
  1. Run:   get lldpcli's JSON text out of a node     (lab_runner)       given
  2. Parse: JSON in, Links out. Pure, no I/O           (parse_neighbors)  TODO
  3. Glue:  every node -> parse -> one Link per cable  (collect)          given
"""

import json
import os
import shlex
import subprocess
from collections.abc import Callable, Iterable
from pathlib import Path

import yaml

from fabric_audit.models import Link

# TODO(learn): the exact lldpcli command, as a list of arguments.
#   Start from the ticket's `lldpcli show neighbors -f json`. Run it in a node
#   first (orb -m clab sudo docker exec clab-fabric-leaf1 ...). Does it work?
LLDP_COMMAND: list[str] = ["lldpcli", "-f", "json0", "show", "neighbors"]

# Where the lab topology lives, and how to run a command inside a node.
# On the Mac the lab runs in the OrbStack VM, so start the API with:
#   FABRIC_AUDIT_EXEC="orb -m clab sudo docker exec" uv run uvicorn fabric_audit.main:app
TOPOLOGY = os.environ.get("FABRIC_AUDIT_TOPOLOGY", "lab/fabric.clab.yml")
EXEC = os.environ.get("FABRIC_AUDIT_EXEC", "docker exec")

# Takes a node name and returns that node's lldpcli JSON as text.
Runner = Callable[[str], str]


class CollectorError(RuntimeError):
    """A node could not be asked, or its answer could not be read."""


# ---------------------------------------------------------------------------
# 2. Parse  (the learning part)
# ---------------------------------------------------------------------------
def parse_neighbors(device: str, data: dict) -> list[Link]:
    """Turn ONE node's `lldpcli` JSON (already json.loads-ed) into Links.

    Each Link is: interface_a = this device and its local port,
                  interface_b = the neighbor device and the neighbor's port.

    TODO(learn): open tests/fixtures/lldp/*.json and answer these first:
      - The fixtures are `lldpcli -f json0` output: nearly every value is a list.
        Where is the local port name? The neighbor's name? The neighbor's port NAME?
        (Decided: the port name comes from descr, not id. id is a MAC.)
      - Which of those lists can hold more than one item, and which always hold one?
      - empty.json is {"lldp": [{}]}. Which key is missing, and how do you avoid a KeyError?
      - Decided: guard against eth0 here too, even though lldpd -I already stops it.
        Don't trust the lab you're auditing.
    Then make tests/test_collector.py pass.
    """
    # A. The neighbor list. empty.json has no "interface" key: no neighbors, not an error.
    neighbors = data["lldp"][0].get("interface", [])

    links = []
    for neighbor in neighbors:
        local_port = neighbor["name"]

        # C. Management port: never a fabric cable, even if the lab forgets lldpd -I.
        if local_port == "eth0":
            continue

        # B. One Link per neighbor: this end, then the far end.
        links.append(
            Link(
                interface_a={"device": device, "port": local_port},
                interface_b={
                    "device": neighbor["chassis"][0]["name"][0]["value"],
                    "port": neighbor["port"][0]["descr"][0]["value"],
                },
            )
        )
    return links


def dedupe(links: Iterable[Link]) -> list[Link]:
    """Return one Link per physical cable.

    TODO(learn): LLDP sees each cable from BOTH ends, so leaf1:eth1->spine1:eth1
    and spine1:eth1->leaf1:eth1 both arrive. Which method on Link already solves this?
    """
    seen = set()
    result = []
    for link in links:
        if link.key() not in seen:
            seen.add(link.key())
            result.append(link)

    return result


# ---------------------------------------------------------------------------
# 3. Glue
# ---------------------------------------------------------------------------
def collect(nodes: Iterable[str], run: Runner) -> list[Link]:
    """Ask every node for its neighbors and return one Link per cable, sorted."""
    links: list[Link] = []
    for node in nodes:
        try:
            data = json.loads(run(node))
        except json.JSONDecodeError as e:
            raise CollectorError(f"{node}: lldpcli did not return JSON: {e}") from e
        links.extend(parse_neighbors(node, data))
    return sorted(dedupe(links), key=Link.key)


# ---------------------------------------------------------------------------
# 1. Run: talking to the real lab
# ---------------------------------------------------------------------------
def load_topology(path: str | Path = TOPOLOGY) -> tuple[str, list[str]]:
    """Return the lab name and its node names, read from the containerlab file.

    The node list is already written in fabric.clab.yml, so don't repeat it here.
    """
    topo = yaml.safe_load(Path(path).read_text())
    return topo["name"], list(topo["topology"]["nodes"])


def lab_runner(lab_name: str, exec_prefix: str = EXEC, timeout: float = 10) -> Runner:
    """Build a Runner that runs LLDP_COMMAND inside container clab-<lab>-<node>."""

    def run(node: str) -> str:
        cmd = [*shlex.split(exec_prefix), f"clab-{lab_name}-{node}", *LLDP_COMMAND]
        try:
            result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=timeout, check=True
            )
        except subprocess.CalledProcessError as e:
            raise CollectorError(f"{node}: {e.stderr.strip() or e}") from e
        except (subprocess.TimeoutExpired, FileNotFoundError) as e:
            raise CollectorError(f"{node}: {e}") from e
        return result.stdout

    return run


def collect_from_lab(topology: str | Path = TOPOLOGY) -> list[Link]:
    """Collect from the running lab described by the topology file."""
    lab_name, nodes = load_topology(topology)
    return collect(nodes, lab_runner(lab_name))
