"""System health scoring service.

The health score is a 0-100 number computed from current resource usage
relative to the configured warning thresholds:

    score = 100 - weighted_overload

where weighted_overload is the average (over CPU, RAM, disk) of how far
each metric is above 50% of its threshold, normalised to a 0-100 range.

A value at or below half its threshold contributes 0 penalty. A value at
its threshold contributes a large penalty; a value well above it pushes
the score down toward 0.

Status levels (per the project spec):
    90-100 -> Excellent
    75-89  -> Good
    50-74  -> Warning
    0-49   -> Critical
"""


def compute_health_score(cpu, ram, disk, thresholds):
    """Return ``(score, status_label)`` for current usage values.

    Args:
        cpu, ram, disk: current usage percentages (0-100).
        thresholds: dict with keys CPU_THRESHOLD, RAM_THRESHOLD, DISK_THRESHOLD.

    For each metric a penalty is computed from how much of the "headroom
    above half of the threshold" is currently used:

        penalty_i = (usage - threshold/2) / (threshold/2) * 100

    So usage at half the threshold adds 0 penalty, usage at the threshold
    adds 100, and values above that are capped at 100. The three penalties
    are averaged and subtracted from 100 to give the health score.
    """
    usages = {"cpu": cpu, "ram": ram, "disk": disk}
    labels = {"cpu": "CPU_THRESHOLD", "ram": "RAM_THRESHOLD", "disk": "DISK_THRESHOLD"}

    penalties = []
    for key, threshold_key in labels.items():
        thr = float(thresholds.get(threshold_key, 80.0))
        if thr <= 0:
            thr = 80.0
        usage = max(0.0, float(usages.get(key, 0.0)))
        half = thr / 2.0
        if usage <= half:
            penalties.append(0.0)
        else:
            penalty = ((usage - half) / half) * 100.0
            penalties.append(min(100.0, penalty))

    average_penalty = sum(penalties) / len(penalties) if penalties else 0.0
    score = int(round(max(0.0, min(100.0, 100.0 - average_penalty))))

    if score >= 90:
        status = "Excellent"
    elif score >= 75:
        status = "Good"
    elif score >= 50:
        status = "Warning"
    else:
        status = "Critical"

    return score, status
