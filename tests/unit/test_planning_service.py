import pytest
from agents.planning_service import PlanningService

def test_generate_plan_with_rules():
    planner = PlanningService()
    rules = ["Budget: $500", "Preference: Python"]
    goal = "Build a scraper"
    
    plan = planner.generate_plan(goal, rules)
    
    assert "phase: CONSTRAINT_CHECK" in plan
    assert any("Budget: $500" in p for p in plan)
    assert any("Preference: Python" in p for p in plan)
    assert "status: READY_TO_EXECUTE" in plan

def test_generate_plan_research():
    planner = PlanningService()
    plan = planner.generate_plan("research apple stocks", [])
    assert any("search_web" in p for p in plan)

def test_generate_plan_calculate():
    planner = PlanningService()
    plan = planner.generate_plan("calculate total revenue", [])
    assert any("run_calculation" in p for p in plan)

def test_generate_plan_generic():
    planner = PlanningService()
    plan = planner.generate_plan("eat pizza", [])
    assert any("execute_task('eat pizza')" in p for p in plan)
