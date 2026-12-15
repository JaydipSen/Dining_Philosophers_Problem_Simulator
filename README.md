# Dining Philosophers Problem — Operating Systems Simulator

An interactive Streamlit teaching application that simulates the classical Dining Philosophers synchronization problem. Compare four resource-allocation strategies, inspect process/fork states, identify deadlock, and analyze throughput and fairness.

## Features

- Configurable 3–10 philosophers, simulation duration, random seed, thinking/eating intervals.
- Synchronized hunger option for reproducing the classic naive deadlock.
- Four strategies: naive left-first, global resource ordering, waiter/arbitrator, and N−1 admission semaphore.
- Interactive visualizations:
  - Philosopher state heatmap
  - Circular dining-table schematic with fork ownership
  - Gantt-style state timeline
  - State-count area chart and process occupancy chart
  - Fork ownership heatmap
  - Fork busy-time chart and distribution
  - Meals per philosopher, meal-share and cumulative-meal charts
  - Waiting-time mean and box plot
  - Overall state distribution
- Metrics: completed meals, eating occupancy, mean wait, Jain fairness index, deadlock detection.
- Chronological event log and CSV exports for events, process states, and fork ownership.
- Built-in explanations of the Coffman conditions and guided laboratory experiments.

## Run locally

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Open the local URL printed by Streamlit (usually http://localhost:8501).

## Deploy on Streamlit Community Cloud

1. Push `app.py`, `requirements.txt`, and `README.md` to the root of a GitHub repository.
2. In Streamlit Community Cloud, create an app from that repository.
3. Select `app.py` as the main file and deploy.

## How the simulator works

The model advances in discrete simulation ticks. At each tick it:
1. Releases forks when an eating interval ends.
2. Moves philosophers whose thinking interval has elapsed to HUNGRY.
3. Visits hungry philosophers in a seeded randomized order and applies the selected resource policy.
4. Records process states, fork ownership, and events.

A philosopher eats only after obtaining both adjacent forks. The simulation is an educational abstraction rather than a real multithreaded program. The randomized order and fixed seed make runs reproducible.

## Strategy summary

| Strategy | Resource rule | Deadlock behavior |
|---|---|---|
| Naive left-first | Acquire left, then right | Can deadlock through circular wait |
| Resource ordering | Acquire lower-numbered fork before higher-numbered fork | Prevents circular wait |
| Waiter/arbitrator | Grant both forks atomically | Prevents hold-and-wait |
| N−1 admission | Admit at most N−1 philosophers to acquisition area | Prevents all N from holding one fork |

The N−1 and waiter policies prevent the modeled deadlock. Fairness and starvation-freedom are separate properties and are not guaranteed solely by deadlock prevention.

## Interpretation notes

- Fork-ownership heatmap: `0` means free; positive integers identify the philosopher holding the fork.
- Jain fairness index is calculated from completed meal counts: `(sum(x)^2) / (N * sum(x^2))`. It is 1 when meal counts are equal (provided at least one meal was completed).
- Eating utilization is the fraction of philosopher-time spent eating, not the fraction of wall-clock time with at least one fork in use.
- A run with no detected deadlock is not proof that deadlock is impossible under that strategy or that starvation cannot occur.

## Dependencies

See `requirements.txt`. Python 3.9+ is recommended.

## License

Choose and add a license appropriate for your repository (for example, MIT) before public distribution.
