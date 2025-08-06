# Smart Discount Allocation Engine

## Problem Statement

Red Health operates across multiple locations, and each site has a fixed “kitty” (budget) to be distributed among sales agents. The goal is to fairly allocate this kitty based on various performance metrics while ensuring the logic is explainable and consistent.

## My vision

My goal in designing this allocation engine was to reward high-performing sales agents while ensuring fair opportunities for new or under-performing agents.
Better performers get an edge by receiving slightly higher allocations, which motivates continued excellence.
Other agents still receive a fair baseline allocation, giving them a chance to grow and improve.

This fairness-first approach encourages healthy competition, team motivation, and long-term growth rather than allowing only top performers to dominate every cycle.

---

## Approach

1. **Normalization:** 
   Agent metrics such as performance score, seniority, target achievement, and active clients are normalized to a [0, 1] scale.

2. **Weight Assignment:** 
   Weights are auto-calculated based on the variance of each metric, ensuring high-impact metrics contribute more to the overall score.

3. **Composite Score Calculation:** 
   A composite score is computed per agent using the normalized values and weights.

4. **Fairness Constraints:**
   Each agent receives a discount within min/max bounds derived from equal share using `alpha` and `beta` multipliers.

5. **Integer Linear Programming (ILP):** 
   We solve an ILP using `pulp` to maximize total weighted allocation while adhering to fairness and total kitty constraints.

---

## **Key Constraints & Why They Exist**

1. **Total Allocation = SiteKitty**
   - **Why:** Ensures full budget utilization without leaving surplus or overspending.

2. **Min & Max Allocation per Agent (Site-Level)**
   - **Why:** Guarantees fairness so low performers still get a chance, while preventing top performers from monopolizing the kitty.

3. **Integer Allocations**
   - **Why:** Discounts are practical only in whole units (no fractional allocations).

4. **Performance-Weighted Optimization**
   - **Why:** Allocations maximize overall ROI by rewarding agents who are more likely to convert sales.

5. **Multi-Location Independent Optimization**
   - **Why:** Each branch/site operates with its own budget and team structure.

---

## Files

| File Name | Description |
|-----------|-------------|
| `discount_allocation.py` | Core allocation logic and normalization/ILP implementation |
| `test_case.py` | Contains unit tests and example inputs covering normal, edge, and equal agent cases |


---

##  How to Run

### 1. **Install Dependencies**

```bash
pip install pulp numpy
```

### 2. **Run the Allocation Script**

```bash
python discount_allocation.py
```

### 3. **Run Test Cases**

```bash
pytest -s -v test_case.py
```

---

## Assumptions

- All agent metrics are positively correlated with discount worthiness.
- If weights aren't provided, they are computed automatically from data variance.
- Agents receive between `alpha * equal_share` and `beta * equal_share` to ensure fairness.
- ILP model always has a feasible solution under defined constraints.

---

## Test Coverage

The following cases are tested:

1. **Normal Case** – Agents with varying scores and a decent kitty.
2. **All-Equal Case** – Identical agent stats ensure equal distribution.
3. **High Variance Case** – Prevents domination by star performers.
4. **Low Kitty Case** – Tests rounding logic and fairness under constraints.
5. **Multi-Location Case** – Supports multiple locations with varied scenarios.

---

## 📤 Sample Input

```json
{
  "siteKitty": 10000,
  "salesAgents": [
    {
      "id": "A1",
      "performanceScore": 90,
      "seniorityMonths": 18,
      "targetAchievedPercent": 85,
      "activeClients": 12
    },
    {
      "id": "A2",
      "performanceScore": 70,
      "seniorityMonths": 6,
      "targetAchievedPercent": 60,
      "activeClients": 8
    }
  ]
}
```

## Sample Output

```json
{
  "allocations": [
    {
      "id": "A1",
      "assignedDiscount": 6000,
      "justification": "Score 0.867 based on Performance=90, Seniority=18, Target%=85, Clients=12"
    },
    {
      "id": "A2",
      "assignedDiscount": 4000,
      "justification": "Score 0.621 based on Performance=70, Seniority=6, Target%=60, Clients=8"
    }
  ]
}
```

---

**Author:** Abhishek Patel
2024pgcscs06@nitjsr.ac.in
