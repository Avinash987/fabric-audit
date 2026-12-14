# FA-5 · The audit engine: plan vs wires

**Sprint:** Offer Sprint · Day 4 · ⏱️ ~90 min
**Type:** Story · **Priority:** High

---

## 📖 The story

> 💬 **Your lead:**
> "We have the plan, and since yesterday we have what the wires say. Now tell me where
> they disagree, in words a technician can act on. 'Two cables missing, two unexpected'
> sends someone hunting for four problems. 'spine1 eth1 and eth2 are swapped' is one
> fix that takes 30 seconds."

**As an** on-call engineer
**I want** `audit(expected, observed)` to name each cabling fault
**So that** the person on the floor fixes the right thing, once

---

## 🏗️ What you're building

![Day 4 architecture](img/day-04-architecture.png)

- **One pure function:** two lists of `Link` in, a list of `Finding` out. No lab and no I/O, just like `parse_neighbors`.
- **Four kinds of finding.** Each real fault must give **exactly one** finding:

  | kind | what happened on the floor | example |
  |---|---|---|
  | `missing` | a planned cable isn't there | host1 unplugged |
  | `unexpected` | a cable that's not in the plan | leaf1:eth4 patched to leaf2:eth4 |
  | `wrong_port` | right devices, but one end in the wrong port | host1 in leaf1:**eth4**, plan says **eth3** |
  | `swapped_pair` | two cables in each other's ports | spine1 eth1 ↔ eth2 swapped |

- **The hard part is that the kinds overlap.** A wrong-port cable is also "a planned cable missing" *and* "an unexpected cable". A swapped pair also looks like two wrong ports. Your job is to report the **most specific** explanation.

**How this feeds fabric-audit:** FA 04 gave us `observed`. Today turns plan + observed into findings. **FA 07** plugs a real swap into the lab and expects this function to catch it, and **FA 08** serves the findings at `GET /findings`.

---

## 🎓 Learning goals

By the end I can explain:
- **set difference** on canonical keys: the 80% solution, and why it isn't enough
- why the **order of checks** matters when categories overlap (most specific first)
- why a finding should carry **evidence** (`expected` and `observed` Links), not just a message
- how to design a test from a **real failure story** ("someone plugged host1 into eth4")

---

## ✅ Acceptance criteria

- [ ] `audit(expected, observed)` in `src/fabric_audit/audit.py` returns `list[Finding]`
- [ ] A perfect fabric gives `[]`, even when LLDP reports cables in the other direction
- [ ] `missing`, `unexpected`, `wrong_port` and `swapped_pair` each have a passing test
- [ ] A swapped pair gives **one** finding, not two wrong ports
- [ ] One edge-case test that I designed myself
- [ ] Committed and pushed, CI green

---

## 🧩 Tasks

**Already done for you (plumbing: read it, don't rebuild it):**
- [x] `Finding` model in `models.py`: `kind`, `expected: list[Link]`, `observed: list[Link]`
- [x] `load_plan()` in `audit.py`: the 6 planned cables from `fabric.clab.yml`
- [x] `tests/test_audit.py`: one test per finding kind, each breaking the **real plan** the way a technician would. **These are your finish line.**

**Your part (⏱️ ~70 min). Search for `TODO(learn)`:**
- [ ] 1. **Read the tests (10 min).** For each one, say in one sentence what happened on the floor and what the finding should be. Write the swapped-pair one in "My notes".
- [ ] 2. **`missing` + `unexpected` (15 min).** Plain set difference on `key()`. Watch 3 tests go green.
- [ ] 3. **`wrong_port` (20 min).** Pair up one missing and one unexpected cable that share an end.
- [ ] 4. **`swapped_pair` (20 min).** Watch what happens to the swap test if you check wrong ports first. Then fix the order.
- [ ] 5. **Your edge case (5 min).** Replace the `pytest.skip` at the bottom of `test_audit.py`.
- [ ] 6. Run ruff and pytest, update the notes, then commit and push.

**Commands:**
```bash
uv run pytest -v tests/test_audit.py      # your loop
uv run ruff check . && uv run ruff format --check .
```

---

## 🤔 Think about it

**Comparing**
- The collector reports `leaf1:eth3 → host1:eth1`, and the plan says `host1:eth1 → leaf1:eth3`. Are they equal as `Link`s? As keys? Which one should the audit compare?
- After the set difference, what's left over in a wrong-port case? Draw the two cables.

**Overlap**
- In the swap test, look at `spine1:eth1–leaf1:eth1` (planned) and `spine1:eth1–leaf2:eth1` (seen). Same end? Same device on the other end? So what would a wrong-port check say about it?
- When two rules can match the same evidence, which one should win: the general one or the specific one? Where else have you seen this? (Hint: firewall rules, routing tables.)

**Design**
- Why does a `Finding` carry the actual `Link`s instead of a string like `"host1 is in the wrong port"`? Who reads it in FA 08?
- Should `audit()` trust that `expected` has no duplicates? What does `load_plan()` guarantee?

---

## 🆘 Stuck? (open only after 15 honest minutes)

<details>
<summary>Where do I even start?</summary>

Build two dicts, `{link.key(): link}`, one for each side. A key in one but not the other is planned-not-seen or seen-not-planned. Return those as `missing` and `unexpected` first, and get 3 tests green before doing anything clever.
</details>

<details>
<summary>How do I tell that two cables "share an end"?</summary>

`key()` is a pair of `(device, port)` tuples. Turn each cable's key into a `set` of its two ends. The `&` of two such sets is the ends they have in common.
</details>

<details>
<summary>Once I've matched a missing and an unexpected cable, how do I stop them showing up again?</summary>

Remove them from your missing/unexpected lists as you claim them. Whatever is left at the end really is missing or unexpected. Careful: don't remove items from a list while looping over that same list. Loop over a copy (`list(missing)`).
</details>

<details>
<summary>How do I spot a swapped pair?</summary>

Take two missing cables. Together they have 4 ends. A swap means exactly 2 of the unexpected cables use only those 4 ends.
</details>

---

## 📚 Resources

- Python sets (`-`, `&`, `|`): https://docs.python.org/3/library/stdtypes.html#set-types-set-frozenset
- Pydantic `Literal` fields: https://docs.pydantic.dev/latest/concepts/types/#literal-types

---

## 📝 My notes

### ⚡ TL;DR: 5 things to remember
1.
2.
3.
4.
5.

---

### 🔍 What each test breaks (task 1)
- **missing:**
- **unexpected:**
- **wrong_port:**
- **swapped_pair:**

---

### 🪤 Mistakes I made (and what they taught me)

| Mistake | Why it's wrong | Lesson |
|---|---|---|
| | | |

---

### 🧱 Design decisions (and why)
- **Order of checks:**
- **My edge case, and why I picked it:**

---

### 🎤 Interview angle
-

---

## 🏁 Done when

4 finding types, each with a passing test, and a swapped pair is reported as **one** finding. 🎉

**Next up → FA 06:** store observations and findings in Postgres (docker compose).
