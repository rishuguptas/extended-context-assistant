from typing import List

class PlanningService:
    def __init__(self):
        pass

    def generate_plan(self, goal: str, rules: List[str]) -> List[str]:
        """
        Generates a plan to achieve the goal, explicitly acknowledging constraints.
        """
        plan = []
        
        # 1. Acknowledge Constraints
        if rules:
            plan.append("phase: CONSTRAINT_CHECK")
            for rule in rules:
                plan.append(f"checked_constraint: {rule}")
        
        # 2. Mock Plan Generation derived from Goal
        plan.append("phase: EXECUTION_PLANNING")
        
        # Simple heuristic for demonstration
        if "research" in goal.lower():
            plan.append("step: search_web(query=goal)")
            plan.append("step: analyze_results()")
        elif "calculate" in goal.lower():
            plan.append("step: run_calculation()")
        else:
            plan.append(f"step: execute_task('{goal}')")
            
        # 3. Finalize
        plan.append("status: READY_TO_EXECUTE")
        
        return plan
