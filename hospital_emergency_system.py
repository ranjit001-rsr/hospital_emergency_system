"""
Dynamic Hospital Emergency Patient Management
---------------------------------------------
Data structures used:
  * Queue (collections.deque)  - incoming patients ordered by arrival time
  * Priority queue (heapq)     - one max-priority heap per specialization
  * Dictionary                 - patients, doctors, waiting list, histories

Priority formula:  P = 10*S + 2*floor(W/5) + A
  S = severity (1-5), W = waiting time in minutes,
  A = 5 if age > 65 or age < 5 else 0

Time is measured in whole minutes from the start of the simulation (t = 0).
"""

import heapq
from collections import deque

RECALC_INTERVAL = 5                      # priorities recalculated every 5 min
TREATMENT_TIME = {5: 30, 4: 25, 3: 20, 2: 15, 1: 10}   # minutes, by severity


# ---------------------------------------------------------------- formula ---
def age_bonus(age):
    return 5 if age > 65 or age < 5 else 0


def calc_priority(severity, waiting, age):
    return 10 * severity + 2 * (waiting // RECALC_INTERVAL) + age_bonus(age)


# ------------------------------------------------------------ input helpers --
def read_int(prompt, low=None, high=None):
    while True:
        try:
            value = int(input(prompt))
            if (low is not None and value < low) or (high is not None and value > high):
                print(f"  Enter a value between {low} and {high}.")
                continue
            return value
        except ValueError:
            print("  Please enter a whole number.")


def read_text(prompt):
    while True:
        value = input(prompt).strip()
        if value:
            return value
        print("  Input cannot be empty.")


def input_doctors():
    doctors = {}
    n = read_int("Number of doctors: ", 1)
    for i in range(n):
        print(f"Doctor {i + 1}")
        did = read_text("  Doctor ID: ")
        while did in doctors:
            did = read_text("  ID already used, enter another: ")
        name = read_text("  Name: ")
        spec = read_text("  Specialization: ").title()
        doctors[did] = {"name": name, "spec": spec, "patient": None, "busy_until": 0}
    return doctors


def input_patients():
    patients = {}
    n = read_int("Number of patients: ", 1)
    for i in range(n):
        print(f"Patient {i + 1}")
        pid = read_text("  Patient ID: ")
        while pid in patients:
            pid = read_text("  ID already used, enter another: ")
        arrival = read_int("  Arrival time (minutes from start): ", 0)
        age = read_int("  Age: ", 0, 120)
        sev = read_int("  Severity (1-5, 5 = most critical): ", 1, 5)
        spec = read_text("  Required specialization: ").title()
        patients[pid] = {"id": pid, "arrival": arrival, "age": age,
                         "severity": sev, "spec": spec,
                         "start": None, "end": None, "doctor": None,
                         "start_priority": None}
    return patients


def input_severity_changes(patients):
    changes = []
    n = read_int("Number of severity changes during the simulation (0 if none): ", 0)
    for i in range(n):
        print(f"Change {i + 1}")
        pid = read_text("  Patient ID: ")
        while pid not in patients:
            pid = read_text("  Unknown ID, enter again: ")
        t = read_int("  Time of change (minutes): ", 0)
        sev = read_int("  New severity (1-5): ", 1, 5)
        changes.append((t, pid, sev))
    return changes


def demo_data():
    doctors = {
        "D1": {"name": "Dr. Sharma", "spec": "Cardiology", "patient": None, "busy_until": 0},
        "D2": {"name": "Dr. Das", "spec": "Orthopedics", "patient": None, "busy_until": 0},
        "D3": {"name": "Dr. Roy", "spec": "General", "patient": None, "busy_until": 0},
    }
    rows = [  # id, arrival, age, severity, specialization
        ("P1", 0, 70, 3, "Cardiology"),
        ("P2", 0, 30, 5, "Cardiology"),
        ("P3", 2, 3, 4, "General"),
        ("P4", 3, 45, 2, "Orthopedics"),
        ("P5", 4, 80, 4, "Orthopedics"),
        ("P6", 6, 25, 3, "General"),
        ("P7", 8, 60, 1, "Cardiology"),
        ("P8", 10, 66, 5, "General"),
        ("P9", 12, 35, 3, "Neurology"),      # no neurologist on duty
        ("P10", 15, 50, 2, "Cardiology"),
    ]
    patients = {r[0]: {"id": r[0], "arrival": r[1], "age": r[2], "severity": r[3],
                       "spec": r[4], "start": None, "end": None, "doctor": None,
                       "start_priority": None} for r in rows}
    changes = [(20, "P7", 5), (25, "P10", 4), (14, "P6", 5)]
    return doctors, patients, changes, 90


# -------------------------------------------------------------- simulation --
def simulate(doctors, patients, severity_changes, end_time):
    # Queue of patients not yet arrived (sorted by arrival time, then ID)
    arrivals = deque(sorted(patients.values(), key=lambda p: (p["arrival"], p["id"])))
    changes = sorted(severity_changes)               # (time, pid, new severity)

    waiting = {}        # pid -> patient   (patients currently waiting)
    priority = {}       # pid -> current priority value
    heaps = {}          # specialization -> heap of (-priority, arrival, pid)

    schedule = []       # chronological treatment schedule
    history = []        # (time, pid, old, new, reason)
    messages = []       # severity-change notes

    def rebuild_heaps():
        heaps.clear()
        for pid, p in waiting.items():
            heaps.setdefault(p["spec"], []).append((-priority[pid], p["arrival"], pid))
        for h in heaps.values():
            heapq.heapify(h)

    def set_priority(t, pid, reason):
        p = waiting[pid]
        new = calc_priority(p["severity"], t - p["arrival"], p["age"])
        old = priority.get(pid)
        if old != new:
            history.append((t, pid, old, new, reason))
        priority[pid] = new

    for t in range(end_time):
        # 1. new arrivals join the waiting list
        while arrivals and arrivals[0]["arrival"] == t:
            p = arrivals.popleft()
            waiting[p["id"]] = p
            set_priority(t, p["id"], "Arrival")
            heapq.heappush(heaps.setdefault(p["spec"], []),
                           (-priority[p["id"]], p["arrival"], p["id"]))

        # 2. severity changes scheduled for this minute
        changed = False
        for (ct, pid, new_sev) in [c for c in changes if c[0] == t]:
            if pid in waiting:
                old_sev = waiting[pid]["severity"]
                waiting[pid]["severity"] = new_sev
                set_priority(t, pid, f"Severity changed {old_sev} -> {new_sev}")
                messages.append(f"t={t}: {pid} severity {old_sev} -> {new_sev}")
                changed = True
            elif patients[pid]["arrival"] > t:
                patients[pid]["severity"] = new_sev          # not arrived yet
                messages.append(f"t={t}: {pid} not arrived yet, severity set to {new_sev}")
            else:
                messages.append(f"t={t}: {pid} already in/after treatment, change ignored")

        # 3. doctors whose treatment finishes now become free
        for d in doctors.values():
            if d["patient"] and d["busy_until"] <= t:
                d["patient"] = None

        # 4. periodic recalculation (every 5 minutes)
        if t % RECALC_INTERVAL == 0:
            for pid in waiting:
                set_priority(t, pid, "Periodic recalculation (5 min)")
            changed = True
        if changed:
            rebuild_heaps()

        # 5. assign highest-priority eligible patient to each free doctor
        for did in sorted(doctors):
            d = doctors[did]
            if d["patient"] is None:
                heap = heaps.get(d["spec"])
                if heap:
                    neg_p, _, pid = heapq.heappop(heap)    # ties -> earlier arrival
                    p = waiting.pop(pid)
                    duration = TREATMENT_TIME[p["severity"]]
                    p.update(start=t, end=t + duration, doctor=did,
                             start_priority=-neg_p)
                    d["patient"] = pid
                    d["busy_until"] = t + duration
                    schedule.append(p)

    return schedule, history, messages, waiting, arrivals, priority


# ----------------------------------------------------------------- report ---
def report(doctors, patients, schedule, history, messages, waiting, not_arrived,
           end_time):
    line = "=" * 78

    print(f"\n{line}\nCHRONOLOGICAL TREATMENT SCHEDULE\n{line}")
    print(f"{'Start':>5} {'End':>5}  {'Patient':<8}{'Doctor':<18}{'Sev':>3}{'Priority':>9}")
    print("-" * 78)
    for p in sorted(schedule, key=lambda x: (x["start"], x["id"])):
        d = doctors[p["doctor"]]
        print(f"{p['start']:>5} {p['end']:>5}  {p['id']:<8}"
              f"{d['name'] + ' (' + d['spec'][:4] + ')':<18}"
              f"{p['severity']:>3}{p['start_priority']:>9}")
    if not schedule:
        print("No patient was treated.")

    print(f"\n{line}\nPATIENT-WISE WAITING TIME\n{line}")
    print(f"{'Patient':<8}{'Arrival':>8}{'Treatment start':>17}{'Waiting (min)':>15}")
    print("-" * 78)
    waits = []
    for p in sorted(schedule, key=lambda x: (x["arrival"], x["id"])):
        w = p["start"] - p["arrival"]
        waits.append(w)
        print(f"{p['id']:<8}{p['arrival']:>8}{p['start']:>17}{w:>15}")

    print(f"\n{line}\nWAITING TIME STATISTICS\n{line}")
    if waits:
        print(f"Treated patients     : {len(waits)}")
        print(f"Average waiting time : {sum(waits) / len(waits):.2f} min")
        print(f"Maximum waiting time : {max(waits)} min")
    else:
        print("No treated patients, so no statistics.")

    print(f"\n{line}\nPATIENTS REMAINING UNTREATED (at t = {end_time})\n{line}")
    untreated = list(waiting.values())
    for p in sorted(untreated, key=lambda x: (x["arrival"], x["id"])):
        w = end_time - p["arrival"]
        pr = calc_priority(p["severity"], w, p["age"])
        print(f"{p['id']:<6} sev={p['severity']} spec={p['spec']:<12} "
              f"waited={w} min  priority={pr}")
    for p in not_arrived:
        print(f"{p['id']:<6} arrives at t={p['arrival']} (after simulation ended)")
    if not untreated and not not_arrived:
        print("None - every patient was treated.")

    print(f"\n{line}\nSEVERITY CHANGE LOG\n{line}")
    print("\n".join(messages) if messages else "No severity changes.")

    print(f"\n{line}\nHISTORY OF CHANGES IN TREATMENT PRIORITY\n{line}")
    print(f"{'Time':>4}  {'Patient':<8}{'Old':>5}{'New':>6}  Reason")
    print("-" * 78)
    for (t, pid, old, new, reason) in sorted(history, key=lambda h: (h[0], h[1])):
        print(f"{t:>4}  {pid:<8}{'-' if old is None else old:>5}{new:>6}  {reason}")


# ------------------------------------------------------------------- main ---
def main():
    print("DYNAMIC HOSPITAL EMERGENCY PATIENT MANAGEMENT")
    print("1. Enter data manually\n2. Use demo data")
    choice = read_int("Choice: ", 1, 2)
    if choice == 1:
        doctors = input_doctors()
        patients = input_patients()
        changes = input_severity_changes(patients)
        end_time = read_int("Simulation end time (minutes): ", 1)
    else:
        doctors, patients, changes, end_time = demo_data()

    schedule, history, messages, waiting, not_arrived, _ = simulate(
        doctors, patients, changes, end_time)
    report(doctors, patients, schedule, history, messages, waiting,
           list(not_arrived), end_time)


if __name__ == "__main__":
    main()
