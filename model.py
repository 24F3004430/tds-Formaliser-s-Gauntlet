# Instance FG-3ACC9AAA11 : night-shift scheduler, OR-Tools CP-SAT solver
# Setup: pip install ortools     Run: python model.py
import json
from ortools.sat.python import cp_model

INSTANCE = "FG-3ACC9AAA11"
MODEL_URL = "https://raw.githubusercontent.com/YOU/REPO/main/model.py"
LINES = ["M1", "M2", "M3", "M4", "M5", "M6"]   # tier 1 (highest) ... tier 6
JOBS = [f"J{i}" for i in range(1, 19)]          # J1 ... J18

# Running cost of each job on M1..M6 (from the brief)
ROWS = """11 7 7 11 7 2
13 8 9 3 8 10
1 11 2 12 7 10
1 12 9 7 7 9
8 9 10 2 9 13
7 1 8 7 9 12
10 11 9 9 1 12
12 11 7 11 12 1
1 9 9 13 10 10
8 1 13 12 10 13
8 12 10 7 1 8
9 7 13 9 2 7
11 11 12 11 9 1
1 13 10 11 9 8
10 11 1 7 11 12
1 8 9 10 11 11
13 1 11 10 11 13
10 12 3 12 8 10""".split("\n")
COST = {j: dict(zip(LINES, map(int, r.split()))) for j, r in zip(JOBS, ROWS)}

# Section B (clearances). Sections F + G: the J9 ban on M1 is WAIVED.
ALLOWED = {
    "J1": "M1 M2 M4 M6", "J2": "M3 M4 M6", "J3": "M1 M3 M5 M6",
    "J4": "M1 M2 M3 M5", "J5": "M1 M4 M5", "J6": "M2 M6",
    "J7": "M1 M5", "J8": "M4 M6", "J9": "M1 M4 M6",
    "J10": "M2 M5 M6", "J11": "M2 M3 M4 M5", "J12": "M2 M5 M6",
    "J13": "M5 M6", "J14": "M1 M3 M4", "J15": "M1 M3 M5 M6",
    "J16": "M1 M2", "J17": "M1 M2 M3", "J18": "M2 M3",
}
ALLOWED = {j: s.split() for j, s in ALLOWED.items()}
SEPARATE = [("J6", "J7"), ("J11", "J4"), ("J4", "J7"),
            ("J10", "J12"), ("J15", "J8")]                      # Section C
HIGHER = [("J16", "J11"), ("J9", "J2"),
          ("J17", "J13"), ("J7", "J8")]                         # Section D

model = cp_model.CpModel()
x = {(j, m): model.new_bool_var(f"{j}_{m}") for j in JOBS for m in LINES}
tier = {j: sum((i + 1) * x[j, m] for i, m in enumerate(LINES)) for j in JOBS}

for j in JOBS:
    model.add_exactly_one(x[j, m] for m in LINES)
    for m in LINES:
        if m not in ALLOWED[j]:
            model.add(x[j, m] == 0)
for m in LINES:
    model.add(sum(x[j, m] for j in JOBS) <= 4)                  # Section A
model.add(sum(x[j, "M2"] for j in JOBS) == 3)                   # Section E2
for a, b in SEPARATE:
    for m in LINES:
        model.add(x[a, m] + x[b, m] <= 1)
for a, b in HIGHER:
    model.add(tier[a] < tier[b])                                # strictly higher
# Section E ("use at least four lines") is guidance only: not encoded.
model.minimize(sum(COST[j][m] * x[j, m] for j in JOBS for m in LINES))

solver = cp_model.CpSolver()
status = solver.solve(model)
if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
    raise SystemExit("No solution found")
plan = {j: next(m for m in LINES if solver.value(x[j, m])) for j in JOBS}
total = sum(COST[j][plan[j]] for j in JOBS)

# Independent re-check in plain Python
used = list(plan.values())
assert all(plan[j] in ALLOWED[j] for j in JOBS)
assert all(used.count(m) <= 4 for m in LINES) and used.count("M2") == 3
assert all(plan[a] != plan[b] for a, b in SEPARATE)
assert all(LINES.index(plan[a]) < LINES.index(plan[b]) for a, b in HIGHER)

print(solver.status_name(status), "cost", total, {m: used.count(m) for m in LINES})
print(json.dumps({"assignment": plan, "objective": total, "model_url": MODEL_URL}))
