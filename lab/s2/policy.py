"""Section 2 · autoscaling policies.  YOU EDIT THIS FILE (policy_queue).

A policy is called every DECIDE_EVERY seconds with an observation and a dict it may use
as memory. It returns the number of workers it wants (the controller clamps to [MIN, MAX]).

    Obs fields:
      t            seconds since start
      waiting      tasks in the queue, not started
      running      tasks being served right now
      ready        workers that finished cold start and take work
      starting     workers still in cold start (they cost money, serve nothing)
      cpu          mean CPU utilisation of ready workers, 0..1
      cold_s       cold start of one worker, seconds (from your Section 1 result)
      capacity     tasks/s one ready worker can serve
"""
from __future__ import annotations

import math
from dataclasses import dataclass

MIN_WORKERS, MAX_WORKERS = 1, 16
DECIDE_EVERY = 5


@dataclass
class Obs:
    t: float
    waiting: int
    running: int
    ready: int
    starting: int
    cpu: float
    cold_s: float
    capacity: float


def policy_cpu(obs: Obs, mem: dict) -> int:
    """Baseline, shaped like the Kubernetes HPA: desired = ceil(current * metric / target),
    tolerance 10 %, scale-down only after the recommendation has stayed lower for 30 s."""
    target, tol, window = 0.60, 0.10, 30
    current = obs.ready + obs.starting
    ratio = obs.cpu / target
    desired = current if abs(ratio - 1) <= tol else math.ceil(current * ratio)
    hist = mem.setdefault("recs", [])
    hist.append((obs.t, desired))
    mem["recs"] = hist = [(t, d) for t, d in hist if obs.t - t <= window]
    if desired < current:
        desired = max(d for _, d in hist)
    return desired


def policy_queue(obs: Obs, mem: dict) -> int:
    """Scale based on queued work and its recent growth."""
    current = obs.ready + obs.starting
    capacity = max(obs.capacity, 1e-6)

    # Estimate how quickly the queue is growing.
    previous_waiting = mem.get("prev_waiting")
    previous_t = mem.get("prev_t")

    growth_rate = 0.0
    if previous_waiting is not None and previous_t is not None:
        elapsed = max(obs.t - previous_t, 1.0)
        growth_rate = max(
            0.0,
            (obs.waiting - previous_waiting) / elapsed,
        )

    mem["prev_waiting"] = obs.waiting
    mem["prev_t"] = obs.t

    # Forecast queue growth, capped at 10 seconds.
    forecast_horizon = 20.0 if obs.cold_s <= 10.0 else 10.0
    projected_waiting = (
        obs.waiting + growth_rate * forecast_horizon
    )

    needed = math.ceil(
        projected_waiting / (capacity * DECIDE_EVERY)
    )
    desired = max(MIN_WORKERS, needed)

    # Starting workers will help soon.
    desired = max(desired, obs.starting)

    # Delay scale-down when the queue just drained.
    if obs.waiting == 0:
        mem["idle_cycles"] = mem.get("idle_cycles", 0) + 1
        if mem["idle_cycles"] < 3:
            desired = max(desired, current)
    else:
        mem["idle_cycles"] = 0

    desired = max(MIN_WORKERS, min(desired, MAX_WORKERS))
    return int(desired)

POLICIES = {
    "cpu": policy_cpu,
    "queue": policy_queue,
}