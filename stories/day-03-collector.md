# FA-3 · Collect what is actually cabled

**Sprint:** Offer Sprint · Day 3 · ⏱️ ~90 min
**Type:** Story · **Priority:** High

---

## 📖 The story

> 💬 **Your lead:**
> "The lab is up and every switch knows who it's plugged into. But that knowledge is
> stuck inside six containers. Pull it out, clean it up, and give me one endpoint
> that says what's *really* cabled. Don't trust the plan. Trust what the wires say."

**As an** audit engineer
**I want** fabric-audit to read LLDP from every node and turn it into `Link`s
**So that** Day 4 can compare *observed* against *expected*

---

## 🏗️ What you're building

![Day 3 architecture](img/day-03-architecture.png)

- **The API runs on the Mac. The lab runs in the VM.** The bridge is one shell command per node: `orb -m clab sudo docker exec clab-fabric-<node> lldpcli ...`. That Mac-only prefix lives in the env var `FABRIC_AUDIT_EXEC`, not in the code, so the same code runs on Linux or in CI.
- **Three layers, kept apart on purpose:**
  1. **Run** (④): get JSON text out of a node. Slow, needs the lab, and can fail.
  2. **Parse** (⑤⑥): JSON in, `Link`s out. A **pure function**: fast and testable with saved data.
  3. **Serve** (①②⑦): the FastAPI route. The data comes in through a dependency, so a test can swap in saved data.
- **Tests never need the lab.** The saved real output (the *fixtures*) goes through the **same** parser as production. CI stays green with no containers.

**How this feeds fabric-audit:** Day 2 gave us the plan (`links:`) and a lab that reports itself. Today turns that report into `Link`s. **Day 4** compares the two sets.

---

## 🎓 Learning goals

By the end I can explain:
- why the parser should be a **pure function**, and how that makes it testable without a lab
- what a **fixture** (saved real output) is, and why it beats a hand-written fake
- how FastAPI **dependency injection** lets a test swap the real lab for saved data
- why an audit tool should **fail loudly** instead of returning a partial answer
- how to handle input whose **shape changes** (one item vs many vs none), and how picking a stable format (`json0`) avoids the problem

---

## ✅ Acceptance criteria

- [ ] `src/fabric_audit/collector.py` runs the LLDP command on **every node** in the topology
- [ ] Its output is normalized into `Link` records (device, port, neighbor device, neighbor port)
- [ ] `GET /observed` returns those links
- [ ] Tests parse **saved JSON samples** from the real lab (no lab needed, so CI stays green)
- [ ] With the lab running, `curl localhost:8000/observed` returns the real links: **6 cables, the same as `fabric.clab.yml`**
- [ ] Committed and pushed, CI green

---

## 🧩 Tasks

**Already done for you (plumbing: read it, don't rebuild it):**
- [x] Day 2 decision applied: `lldpd -I 'eth*,!eth0'` in `fabric.clab.yml`, so `eth0` noise is stopped at the source
- [x] Real samples saved in `tests/fixtures/lldp/`: all 6 nodes (after the `eth0` fix), plus `empty.json`. **Re-saved with `-f json0` on 2026-12-10** (see Design decisions)
- [x] `collector.py` runner (`subprocess` + `docker exec`, failures become `CollectorError`) and `load_topology` (node list read from `fabric.clab.yml`, PyYAML added)
- [x] `collect()` glue, and `GET /observed` wired through a FastAPI dependency
- [x] Whole-fabric tests: saved lab == plan, and the endpoint returns 6 links. **These are your finish line.**

**Your part (⏱️ ~70 min). Search for `TODO(learn)`:**
- [ ] 1. **Look before you code (10 min).** Read `leaf1.json`, `host1.json` and `empty.json`. Fill in "What the raw JSON actually looked like" below *before* coding.
- [ ] 2. **`LLDP_COMMAND` (5 min).** Run the ticket's command in a node, read the error, fix it.
- [ ] 3. **Parser tests first (15 min).** Replace the 4 `pytest.skip("TODO")` in `tests/test_collector.py` with real asserts. Watch them fail.
- [ ] 4. **`parse_neighbors` (25 min).** Make them pass.
- [ ] 5. **`dedupe` (5 min).** Make the whole-fabric tests pass. `uv run pytest -v` should be all green, with no skips.
- [ ] 6. **Live run (5 min).** See the commands below. Expect 6 cables.
- [ ] 7. **Answer the 502 TODO in `main.py`** in your notes, run ruff, then commit and push.

**Commands (from the repo folder):**
```bash
orb -m clab sudo containerlab deploy -t lab/fabric.clab.yml --reconfigure  # (re)build the lab
orb -m clab sudo docker exec clab-fabric-leaf1 <command>                    # peek inside a node

uv run pytest -v tests/test_collector.py                                    # your loop

FABRIC_AUDIT_EXEC="orb -m clab sudo docker exec" uv run uvicorn fabric_audit.main:app
curl -s localhost:8000/observed | python3 -m json.tool                      # live check
```

---

## 🤔 Think about it

Try to answer each one by **looking at real output**, not by guessing.

**The command**
- The ticket says `lldpcli show neighbors -f json`. Run it exactly like that. Does it work? What does the error tell you?

**The data**
- Your Day 2 open question: is the neighbor's port **name** (`eth1`) in `PortID` or `PortDescr`? Would a real Arista or Cisco switch send it the same way?
- lldpcli has two JSON formats, `json` and `json0`. Run both on one node. Which one keeps the same shape for 0, 1 and 3 neighbors? What would a parser for the other one have to do?
- Right after a deploy, one node may report no neighbors at all. Is that a bug or timing? (Hint: how often does lldpd send?)

**Normalizing**
- Every cable is reported twice, once from each end. Should `/observed` return 12 links or 6? What does `Link.key()` give you here?
- `eth0` is now silenced in the lab. Should the parser *also* drop it, or trust the lab? What if someone forgets `-I` next time?
- If one node's `docker exec` fails, should you return the other five? What would Day 4's audit then wrongly report?

**Design**
- The node list comes from `fabric.clab.yml`, not a Python list. Why does that matter on the day someone adds `leaf3`?
- Why is the `orb -m clab sudo` part an env var instead of being in the code?

---

## 🆘 Stuck? (open only after 15 honest minutes)

<details>
<summary>The command errors</summary>

`lldpcli` takes its options **before** the command: `lldpcli -f <format> show neighbors`. The fixtures use `json0`.
</details>

<details>
<summary>Port names look like MAC addresses</summary>

Check `port.id.type`. lldpd on Linux sends a MAC as the id and the name in `port.descr`. Many real switches send `type: ifname` with the name as the id. Handle both.
</details>

<details>
<summary>json0: lists everywhere</summary>

In `json0` almost every value is a **list**, even when it can only ever hold one item, so expect `[0]` a lot. Ask of each list: "can this have more than one item?" One case is still special: compare `empty.json` with `host1.json`. Which key is missing?
</details>

<details>
<summary>Where is the neighbor's name?</summary>

In `json` it's a **key** (`"chassis": {"spine1": {...}}`). In `json0` it's a value, under a `name` field. Look inside `chassis`.
</details>

---

## 📚 Resources

- lldpcli usage: https://lldpd.github.io/usage.html
- Python `subprocess.run`: https://docs.python.org/3/library/subprocess.html#subprocess.run
- FastAPI testing dependencies: https://fastapi.tiangolo.com/advanced/testing-dependencies/
- pytest fixtures: https://docs.pytest.org/en/stable/how-to/fixtures.html

---

## 📝 My notes

### ⚡ TL;DR: 5 things to remember
1.
2.
3.
4.
5.

---

### 🔍 What the raw JSON actually looked like
- Path to the data: `lldp.interface.<local port>.chassis.<neighbor name>`, and the neighbor's port is at `...port.descr`.
- `port.id` is a **MAC address**, so it's useless for matching the plan. `port.descr` holds the port name (`eth1`).
- **`lldp.interface` has three shapes:**
  - leaf1 (3 neighbors): a **list** of one-key dicts
  - host1 (1 neighbor): a single **dict**, not a list of one
  - empty.json: `"lldp": {}`, so the `interface` key **doesn't exist** and `["interface"]` raises KeyError
- So the parser must normalize: missing → `[]`, dict → `[dict]`, list → as is.
- **Then I found `-f json0`** (lldpd's stable format), which has **one shape** for every count: `lldp` is a list, `interface` is always a list, and names are `name` fields, not keys. With no neighbors it's `{"lldp": [{}]}`: the `interface` key is still missing.
- json0 paths (write them from `host1.json`):
  - local port: `lldp[0].interface[i].name` → `eth1` (a plain string, not wrapped)
  - neighbor name: `lldp[0].interface[i].chassis[0].name[0].value` → `leaf1`
  - neighbor port name: `lldp[0].interface[i].port[0].descr[0].value` → `eth3`
  - `interface` is the only list that really holds many items (one per neighbor), so **that's the loop**. Every other `[0]` always holds exactly one.
  - Most values are wrapped as `[{"value": ...}]`, but not all (the local `name` isn't). Check each path against the file instead of guessing from a pattern.

---

### 🪤 Mistakes I made (and what they taught me)

| Mistake | Why it's wrong | Lesson |
|---|---|---|
| Ran the ticket's `lldpcli show neighbors -f json` | lldpcli reads options **before** the subcommand: `unknown command from argument 3: -f` | Run the command by hand before writing it into code |
| Tried `-f json0` without noticing it's a different format from the saved fixtures | Tests on `json` fixtures + live `json0` = green CI, broken `/observed` | Fixtures and live code must use the **same command**. Changing the command means re-saving the fixtures |
| `set(cable(...))` for a one-cable set | `set()` iterates its argument, so it splits the key tuple into its two ends | One-item set literal: `{cable(...)}` |
| `assert parse_neighbors(empty)` to check "no links" | Asserts the result is **non-empty**; a correct `[]` is falsy and fails | `assert x` checks truthiness, not correctness. Compare with `== []` |
| Eth0 test **renamed** the real neighbor instead of adding a copy | A parser that drops everything would still pass | A filter test needs a survivor: one kept, one dropped |
| Wrote `assert all(a != "eth0" or b != "eth0" ...)` | `or` passes when only ONE end isn't eth0, so `host1:eth0 ↔ leaf1:eth3` slips through | "Neither end is X" = `a != X and b != X` (De Morgan) |
| Put `orb ... docker exec` in front of `uv run uvicorn` instead of in `FABRIC_AUDIT_EXEC` | Docker looked for a container named `uv` | The exec prefix is config the collector puts before each **node**; the server runs on the Mac |
| Assumed "containers Up" = lab working | After a VM restart Docker restarts containers, but containerlab's `exec:` (which starts lldpd) only runs at deploy | Lab looks Up but lldpd is dead → redeploy with `--reconfigure` |
| Indexed json0 like json: `data["lldp"]["interface"]`, `tmp.name` | `lldp` is a list in json0, and dicts use `["name"]`, not attributes | Write the path from the real file; dot access is for objects like Pydantic models |

---

### 🧠 Quiz takeaways (the plumbing I didn't write, explained back)

**Q1 · Why does `collect(nodes, run)` take `run` as a parameter?**
- Two runners, same output (JSON text for a node): `lab_runner` gets it live via `docker exec`; `fixture_runner` just **reads a saved file**. It doesn't validate; the `assert`s do that.
- If `collect()` called `subprocess` itself, CI (no containers, no containerlab) would fail on the subprocess call. The test would be red for reasons unrelated to my code.
- `parse_neighbors` only needs **JSON text**. Where the text comes from is a separate concern.
- 💡 **Dependency injection:** don't reach out for what you need; let the caller hand it in. Keep I/O at the edges.
- 🎤 "The collector takes a runner, so the parser runs on saved real LLDP output in CI with no lab, and the same code runs against live containers."

**Side question · What does CI actually test?**
- CI = a fresh, empty Ubuntu machine each run: `uv sync`, ruff, pytest. **No lab.** The lab only lives on my Mac (the `clab` VM).
- The fixtures = real lab output, **captured once, saved in the repo**.
- These are **unit tests on real data** (golden-file tests), *not* integration tests.
  - Integration test = my code **plus the real systems** (Docker, lldpd, live containers). Today that's only my manual `curl /observed` run.
  - So the live path (the real command, `docker exec`) is not tested automatically. Saved fixtures can't catch a wrong `LLDP_COMMAND`.
- Later: GitHub runners have Docker, so CI *could* deploy containerlab for a real integration test. It's slower, so usually it runs less often than the fast tests.

**Q2 · Why does `lab_runner()` return a function?**
- The inner `run` **remembers** `lab_name`, `exec_prefix` and `timeout` from the outer call. That's a **closure**.
- `collect()` always calls `run(node)` with **one** argument, so every runner must have the same shape: `Runner = Callable[[str], str]`.
- The closure fills in the lab settings ahead of time, so the real runner has the same shape as `fixture_runner`. `collect()` never needs to know lab details.
- If `run` took `(node, lab_name, prefix, timeout)`, lab details would leak into `collect()`, and the fake runner would need unused arguments.
- Same idea in the standard library: `functools.partial`.

**Q3 · Why is `orb -m clab sudo` an environment variable?**
- `orb -m clab` only exists on **my Mac**. On Linux, GitHub or a remote box, `orb` doesn't exist, so every node would fail.
- It's a fact about **my machine**, not the project, so it stays out of the code. `EXEC = os.environ.get("FABRIC_AUDIT_EXEC", "docker exec")`.
- **The default fits the common case:** a Linux teammate sets nothing (or `sudo docker exec` if they're not in the `docker` group). Only my unusual setup (Mac + VM) configures it.
- Same as Day 2: *"Which tool provides the VM doesn't matter for the project."* The env var is how the code respects that.
- 💡 **Config in the environment:** code says *what*, the environment says *where*. Comes back with Docker `-e`, k8s ConfigMaps, Terraform variables.

**Q4 · Why build the command as a list, not a string with `shell=True`?**
- `node` comes from `fabric.clab.yml`. Data, not code.
- `shell=True` + node `leaf1; rm -rf ~` → the shell reads `;` as "next command" and runs `rm -rf ~`. That's **command injection**.
- With a **list there is no shell.** Each item goes to the OS as one word, and `;` is just a character. Docker says "No such container: clab-fabric-leaf1; rm -rf ~", which becomes a `CollectorError`. Nothing extra runs.
- "I wrote the file" is true today, but inputs drift: a teammate's PR, and a plan from an API or DB on Day 4+. Spaces or `$` in a name would break a shell string even with no attacker.
- 💡 Rule: **pass a list; never `shell=True` with values from data.** `shlex.split` is only for *my* configured prefix.

**Q5 · What does `check=True` do?**
- Exit code `0` = success, anything else = failure. `subprocess.run` **ignores** a failure unless `check=True`.
- Without it, a down container gives empty stdout (the error goes to **stderr**), `json.loads("")` fails, and I get "did not return JSON". **True, but misleading:** the real cause is hidden in stderr.
- With it, a non-zero exit **raises `CalledProcessError`** before stdout is used. The runner reads `e.stderr`: "leaf2: No such container…". The error names the real cause.
- ⚠️ The dangerous case: a command prints valid empty JSON (`{"lldp": [{}]}`) and then fails. Without `check=True` that's 0 links and **200 OK**. Once neighbors' LLDP entries age out (TTL 120 s), Day 4 says "leaf2: 3 cables missing" and someone gets sent to the floor. **The cables were fine; the collector was broken.**
- 💡 An audit tool must never let "I couldn't look" pass as "there's nothing there". Fail loudly.

**Q6 · `FileNotFoundError` and `TimeoutExpired`**
- `FileNotFoundError` = the OS couldn't find the **program** (cmd[0], e.g. `orb` on Linux/CI), so **nothing started**. Means "this machine is set up wrong".
- `CalledProcessError` = the program **started**, ran, and exited non-zero. Means "the machine is fine, the lab or node has a problem".
- No timeout means `subprocess.run` **waits forever** (frozen VM or hung container) and `curl` hangs.
  - FastAPI runs sync routes on a **limited thread pool** (~40). Each hung request holds a thread, so after enough requests **the whole API stops answering, even `/healthz`**.
  - `timeout=10` gives a clear error, and the thread is released.
- Nodes are asked one after another: worst case 6 × 10 s = 60 s. Parallel would be ~10 s (later improvement).

**Q7 · What does `-> list[Link]` do on a route?**
- Three jobs: **serialize** (objects → JSON), **validate** (the output really is `list[Link]`), **document** (the shape shows up in `/docs` / OpenAPI).
- Returning bad data (e.g. `[{"device": "leaf1"}]`) → **HTTP 500** + `ResponseValidationError` in the log. It's 500 not 4xx because the **server** made the mistake.
- Day 1's "bad input is rejected, never silently fixed", now applied to **output**.
- It's a **contract** for Day 4's audit engine: every item has `interface_a` / `interface_b` with `device` + `port`, so consumers don't need to re-check.

**Q8 · `app.dependency_overrides` and why `clear()` is in `finally`**
- It's **Q1's runner swap at the API level**: the route gets fixture links instead of the real lab.
- Without `try/finally`, if `.get()` raises, Python jumps out and **`clear()` never runs**. `finally` runs on success **and** on a crash.
- A leftover override **leaks**: pytest runs all tests in **one process** and `app` is **one shared object**, so later tests silently get the fake links.
  - The failing test isn't the buggy one, and it may pass alone but fail in the full suite. That's an **order-dependent, flaky test**.
- 💡 **Test pollution / leaked state.** Rule: every test cleans up what it changed, even when it crashes. Pytest way: a fixture with `yield`.

**Q9 · Why check `len` as well as the set?**
- A set keeps one copy of each value. `key()` sorts the ends, so `leaf1→spine1` and `spine1→leaf1` have the **same key**.
- A 12-link bug (both ends kept) → 6 unique keys → **the set check passes**. Only `len` sees 12 ≠ 6.
- That bug would tell Day 4 and any dashboard there are 12 cables.
- The set checks **which** cables; `len` checks **how many**.
- 💡 Same as Day 1's test 2b: **a test only protects you from the bugs it can fail on.** Ask "what wrong code would still pass this?"

**Q10 · Fixtures go stale**
- Fixtures = a **snapshot**. If lldpd's JSON changes, **CI stays green**, because it only sees the old saved data.
- I'd first notice on a **live run**, the most expensive place to find out.
- 💡 Green tests mean "handles *the data I saved*", not "handles *what the lab produces today*".
- Ways to catch drift sooner:
  - **Pin what produces the data.** Images are pinned, but `apk add lldpd` is **not**. Switches are Alpine 3.22 and hosts 3.20, so the lab may already run two lldpd versions. **Checked: it does. Switches run lldpd 1.0.19, hosts run 1.0.18.**
  - **A re-capture command** (`make fixtures`): re-save all samples after any lab change; `git diff` shows what changed in review.
  - **Integration test in CI:** deploy containerlab on the runner. Slow, so nightly or on lab changes.

---

### 🧱 Design decisions (and why)
- **`-f json0`, not `-f json`:** `json` collapses one-item lists, so `interface` comes back as a list, a dict or missing depending on the neighbor count. `json0` is lldpd's stable format: always lists, so the parser handles one shape and won't break when a node gains or loses a neighbor. Cost: more `[0]` indexing, and the fixtures had to be re-saved.
- **PortID vs PortDescr:** `port.descr`. PortID is the neighbor's MAC, while descr is the port name the plan uses. (Closes the Day 2 open question.)
- **eth0, parser guard or trust the lab:** guard in the parser too, as a second layer of protection. `lldpd -I` is the first filter, but an audit tool shouldn't depend on the lab being set up right: if a lab ever runs without `-I`, management-port "cables" must not get into `/observed`.
- **One node fails, so 502 instead of a partial answer:**
  - **Why 502, not 500:** our API is the gateway between the client and the nodes. Our code didn't crash; an upstream it needs (lldpd in a node) didn't answer. 500 = "my code broke", 502 = "what's behind me broke". The code tells on-call where to look.
  - **Why no partial list:** the audit compares `/observed` with the plan. If leaf2 silently drops out, the audit reports its 3 cables as missing and someone checks cabling that's fine. The real problem is a config/daemon issue. A missing cable must mean "not cabled", never "couldn't look".
  - **Seen for real on 2026-12-11:** after a VM restart, `/observed` gave 502 `spine1: unable to connect to socket /run/lldpd/lldpd.socket`. A skip-the-broken-node collector would have returned 200 with 0 links.

---

### 🎤 Interview angle
-

---

## 🏁 Done when

`GET /observed` returns the real links from the running lab: 6 cables, matching the plan. 🎉

**Next up → FA-4:** the audit engine, which compares expected `links:` against observed and reports missing, unexpected and wrong-port cables.
