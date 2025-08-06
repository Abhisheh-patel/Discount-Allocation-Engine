import json
from discount_allocation import allocate_discounts

def print_result(title, input_data, result):
    print(f"\n--- {title} ---")
    print(json.dumps(result, indent=2))

    # For multi-location input
    if "locations" in result:
        for loc_in, loc_out in zip(input_data["locations"], result["locations"]):
            allocations = [a["assignedDiscount"] for a in loc_out["allocations"]]
            total_alloc = sum(allocations)
            print(f"Location {loc_out['locationId']} -> Total Allocation = {total_alloc} / SiteKitty = {loc_in['siteKitty']}")
    else:
        # Single location
        allocations = [a["assignedDiscount"] for a in result["allocations"]]
        total_alloc = sum(allocations)
        print(f"Total Allocation = {total_alloc} / SiteKitty = {input_data['siteKitty']}")
    print("-" * 60)


def validate_location_allocations(location_in, location_out):
    """Validate allocations for one location."""
    allocations = [a["assignedDiscount"] for a in location_out["allocations"]]
    total_alloc = sum(allocations)

    # 1. Total allocation must match siteKitty
    assert total_alloc == location_in["siteKitty"]

    # 2. Each allocation must respect site-level min and max
    min_alloc = location_out["siteLevelMinMax"]["min"]
    max_alloc = location_out["siteLevelMinMax"]["max"]
    for alloc in allocations:
        assert min_alloc <= alloc <= max_alloc

    # 3. Fairness check: gap between max and min shouldn't exceed (max - min)
    assert max(allocations) - min(allocations) <= (max_alloc - min_alloc)


# ---------------------- TEST CASES ----------------------

def test_single_location_normal_case():
    """Normal distribution with moderate performance differences."""
    input_data = {
        "siteKitty": 1000,
        "salesAgents": [
            {"id": "A1", "performanceScore": 90, "seniorityMonths": 18, "targetAchievedPercent": 85, "activeClients": 12},
            {"id": "A2", "performanceScore": 70, "seniorityMonths": 6, "targetAchievedPercent": 60, "activeClients": 8},
            {"id": "A3", "performanceScore": 50, "seniorityMonths": 12, "targetAchievedPercent": 70, "activeClients": 10},
        ]
    }

    result = allocate_discounts(input_data, alpha=0.5, beta=1.5)
    print_result("Single Location - Normal Case", input_data, result)
    validate_location_allocations(input_data, result)


def test_all_equal_case():
    """All agents have identical metrics -> allocations should be nearly equal."""
    input_data = {
        "siteKitty": 900,
        "salesAgents": [
            {"id": "A1", "performanceScore": 50, "seniorityMonths": 10, "targetAchievedPercent": 50, "activeClients": 5},
            {"id": "A2", "performanceScore": 50, "seniorityMonths": 10, "targetAchievedPercent": 50, "activeClients": 5},
            {"id": "A3", "performanceScore": 50, "seniorityMonths": 10, "targetAchievedPercent": 50, "activeClients": 5},
        ]
    }

    result = allocate_discounts(input_data, alpha=0.5, beta=1.5)
    print_result("Single Location - All Equal Case", input_data, result)
    validate_location_allocations(input_data, result)


def test_high_variance_case():
    """One star performer and all others very low -> fairness prevents domination."""
    input_data = {
        "siteKitty": 1000,
        "salesAgents": [
            {"id": "A1", "performanceScore": 100, "seniorityMonths": 20, "targetAchievedPercent": 100, "activeClients": 20},
            {"id": "A2", "performanceScore": 10, "seniorityMonths": 1, "targetAchievedPercent": 5, "activeClients": 1},
            {"id": "A3", "performanceScore": 5,  "seniorityMonths": 1, "targetAchievedPercent": 2, "activeClients": 1},
            {"id": "A4", "performanceScore": 1,  "seniorityMonths": 1, "targetAchievedPercent": 1, "activeClients": 1},
        ]
    }

    result = allocate_discounts(input_data, alpha=0.5, beta=1.5)
    print_result("Single Location - High Variance Case", input_data, result)
    validate_location_allocations(input_data, result)


def test_low_sitekitty_edge_case():
    """Very small siteKitty to ensure min allocation rounding works."""
    input_data = {
        "siteKitty": 7,
        "salesAgents": [
            {"id": "A1", "performanceScore": 100, "seniorityMonths": 10, "targetAchievedPercent": 100, "activeClients": 10},
            {"id": "A2", "performanceScore": 1, "seniorityMonths": 1, "targetAchievedPercent": 1, "activeClients": 1},
        ]
    }

    result = allocate_discounts(input_data, alpha=0.5, beta=1.5)
    print_result("Single Location - Low SiteKitty Edge Case", input_data, result)
    validate_location_allocations(input_data, result)


def test_multi_location_mixed_case():
    """Mixed scenario: one location all-equal, another high variance."""
    input_data = {
        "locations": [
            {
                "locationId": "L1",
                "siteKitty": 1000,
                "salesAgents": [
                    {"id": "A1", "performanceScore": 50, "seniorityMonths": 10, "targetAchievedPercent": 50, "activeClients": 5},
                    {"id": "A2", "performanceScore": 50, "seniorityMonths": 10, "targetAchievedPercent": 50, "activeClients": 5},
                ]
            },
            {
                "locationId": "L2",
                "siteKitty": 1200,
                "salesAgents": [
                    {"id": "B1", "performanceScore": 90, "seniorityMonths": 15, "targetAchievedPercent": 90, "activeClients": 15},
                    {"id": "B2", "performanceScore": 20, "seniorityMonths": 3, "targetAchievedPercent": 10, "activeClients": 3},
                    {"id": "B3", "performanceScore": 10, "seniorityMonths": 1, "targetAchievedPercent": 5, "activeClients": 1},
                ]
            }
        ]
    }

    result = allocate_discounts(input_data, alpha=0.5, beta=1.5)
    print_result("Multi-Location - Mixed Case", input_data, result)

    for loc_in, loc_out in zip(input_data["locations"], result["locations"]):
        validate_location_allocations(loc_in, loc_out)
