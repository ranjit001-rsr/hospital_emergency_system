# Dynamic Hospital Emergency Patient Management

A Python simulation of an emergency department where treatment priority changes dynamically with patient severity, waiting time, age and doctor availability.

## Features

- Accepts patient ID, arrival time, age, severity (1 to 5) and required specialization
- Stores doctors with their specializations
- Recalculates every waiting patient's priority every 5 minutes
- Assigns the highest-priority eligible patient to a free doctor (ties: earlier arrival)
- Allows severity changes while a patient is waiting
- Simulates treatment completion and doctor availability

## Priority formula

```
P = 10*S + 2*floor(W/5) + A
```

S = severity, W = waiting time in minutes, A = 5 if age is above 65 or below 5, else 0.

## Data structures

| Structure | Python tool | Use |
|-----------|-------------|-----|
| Queue | `collections.deque` | Patients yet to arrive |
| Priority queue | `heapq` | One heap per specialization |
| Dictionary | `dict` | Patients, doctors, waiting list |

## Run

```bash
python hospital_emergency_system.py
```

Choose **1** to enter your own data or **2** to run the built-in demo. Requires Python 3.8+, no extra libraries.

## Output

- Chronological treatment schedule
- Patient-wise waiting time
- Average and maximum waiting time
- Patients remaining untreated
- History of priority changes

## Assumptions

- Time is in whole minutes from `t = 0`
- Treatment takes 30, 25, 20, 15 or 10 minutes for severity 5 down to 1 (edit `TREATMENT_TIME` to change)
- A doctor treats only patients of the same specialization
