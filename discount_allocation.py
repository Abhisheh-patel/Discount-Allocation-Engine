import json
import pulp # type: ignore
import numpy as np

def compute_scores(agents, weights):
    """Compute normalized composite scores for all agents."""
    max_perf = max(a["performanceScore"] for a in agents)
    max_sen = max(a["seniorityMonths"] for a in agents)
    max_clients = max(a["activeClients"] for a in agents)

    for a in agents:
        p_norm = a["performanceScore"] / max_perf if max_perf else 0
        s_norm = a["seniorityMonths"] / max_sen if max_sen else 0
        t_norm = a["targetAchievedPercent"] / 100.0
        c_norm = a["activeClients"] / max_clients if max_clients else 0

        a["score"] = (
            weights["performance"] * p_norm +
            weights["seniority"] * s_norm +
            weights["target"] * t_norm +
            weights["clients"] * c_norm
        )
    return agents


def auto_compute_weights(agents):
    """Automatically compute weights based on variance of metrics."""
    performance = [a["performanceScore"] for a in agents]
    seniority = [a["seniorityMonths"] for a in agents]
    target = [a["targetAchievedPercent"] for a in agents]
    clients = [a["activeClients"] for a in agents]

    variances = [
        np.var(performance),
        np.var(seniority),
        np.var(target),
        np.var(clients)
    ]

    total_var = sum(variances)
    if total_var == 0:
        return {"performance": 0.25, "seniority": 0.25, "target": 0.25, "clients": 0.25}

    weights = {
        "performance": variances[0] / total_var,
        "seniority": variances[1] / total_var,
        "target": variances[2] / total_var,
        "clients": variances[3] / total_var
    }
    return weights


def allocate_discounts_for_location(location, weights=None, alpha=0.5, beta=1.5):
    """Allocate discounts for a single location with site-level min/max for fairness."""
    site_kitty = location["siteKitty"]
    agents = location["salesAgents"]
    n_agents = len(agents)

    # Step 1: Auto-compute weights
    if weights is None:
        weights = auto_compute_weights(agents)
        print(f"\n[INFO] Location {location.get('locationId','Unknown')} Auto Weights: {weights}")

    # Step 2: Compute scores
    agents = compute_scores(agents, weights)

    # Step 3: Calculate site-level min and max (fairness-based)
    equal_share = site_kitty / n_agents
    min_alloc = int(max(1, alpha * equal_share))
    max_alloc = int(beta * equal_share)

    # Step 4: Define ILP model
    model = pulp.LpProblem("DiscountAllocation", pulp.LpMaximize)
    x = {}

    # Decision variables with site-level min/max
    for a in agents:
        x[a["id"]] = pulp.LpVariable(f"x_{a['id']}", lowBound=min_alloc, upBound=max_alloc, cat="Integer")

    # Step 5: Objective
    model += pulp.lpSum([a["score"] * x[a["id"]] for a in agents])

    # Step 6: Constraint - total allocation == siteKitty
    model += pulp.lpSum([x[a["id"]] for a in agents]) == site_kitty

    # Step 7: Solve ILP
    model.solve(pulp.PULP_CBC_CMD(msg=False))

    # Step 8: Prepare output
    allocations = []
    for a in agents:
        val = x[a["id"]].value()
        alloc = 0 if val is None else int(val)
        justification = (
            f"Score {round(a['score'], 3)} based on "
            f"Performance={a['performanceScore']}, "
            f"Seniority={a['seniorityMonths']}, "
            f"Target%={a['targetAchievedPercent']}, "
            f"Clients={a['activeClients']}"
        )
        allocations.append({
            "id": a["id"],
            "assignedDiscount": alloc,
            "minAllocation": min_alloc,
            "maxAllocation": max_alloc,
            "justification": justification
        })

    return {
        "locationId": location.get("locationId", "Unknown"),
        "weightsUsed": weights,
        "siteLevelMinMax": {"min": min_alloc, "max": max_alloc},
        "allocations": allocations
    }


def allocate_discounts(input_data, weights=None, alpha=0.5, beta=1.5):
    """Allocate discounts for single or multiple locations with fairness-first min/max."""
    if "locations" in input_data:
        return {"locations": [allocate_discounts_for_location(loc, weights, alpha, beta) for loc in input_data["locations"]]}
    else:
        return allocate_discounts_for_location(input_data, weights, alpha, beta)


if __name__ == "__main__":
    sample_input = {
        "locations": [
            {
                "locationId": "L1",
                "siteKitty": 10000,
                "salesAgents": [
                    {"id": "A1", "performanceScore": 90, "seniorityMonths": 18, "targetAchievedPercent": 85, "activeClients": 12},
                    {"id": "A2", "performanceScore": 70, "seniorityMonths": 6, "targetAchievedPercent": 60, "activeClients": 8},
                    {"id": "A3", "performanceScore": 50, "seniorityMonths": 12, "targetAchievedPercent": 70, "activeClients": 10}
                ]
            }
        ]
    }

    result = allocate_discounts(sample_input, alpha=0.5, beta=1.5)
    print(json.dumps(result, indent=2))
