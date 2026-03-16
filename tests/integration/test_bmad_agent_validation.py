"""
Integration Test Suite: BMAD Module Agent Validation
Based on: _bmad/bmb/workflows/agent/data/module-agent-validation.md

This test suite validates that module agents meet BMAD quality standards.
"""

import yaml
import os
import re
from pathlib import Path
from typing import Dict, List, Any, Tuple

PROJECT_ROOT = Path(__file__).parent.parent.absolute()

class AgentValidator:
    """Validates BMAD module agents against quality standards"""
    
    def __init__(self, agent_file_path: str):
        self.agent_path = Path(agent_file_path)
        self.agent_data = self._load_agent()
        self.validation_results = []
        
    def _load_agent(self) -> Dict[str, Any]:
        """Load and parse agent YAML file"""
        with open(self.agent_path, 'r') as f:
            return yaml.safe_load(f)
    
    def _add_result(self, category: str, check: str, passed: bool, details: str = ""):
        """Record validation result"""
        self.validation_results.append({
            "category": category,
            "check": check,
            "passed": passed,
            "details": details
        })
    
    # === Module Integration Validation ===
    
    def validate_module_membership(self):
        """Validate agent belongs to and integrates with a module"""
        category = "Module Membership"
        
        # Check module metadata
        module = self.agent_data.get('agent', {}).get('metadata', {}).get('module')
        valid_modules = ['bmm', 'bmgd', 'cis', 'bmb', 'core', 'stand-alone']
        
        if not module:
            self._add_result(category, "Module code present", False, "Missing agent.metadata.module")
        elif module in valid_modules:
            self._add_result(category, "Module code valid", True, f"Module: {module}")
        else:
            self._add_result(category, "Module code valid", False, f"Invalid module code: {module}")
    
    def validate_workflow_integration(self):
        """Validate workflow paths and integration"""
        category = "Workflow Integration"
        
        menu_items = self.agent_data.get('agent', {}).get('menu', [])
        
        for item in menu_items:
            if 'exec' in item:
                workflow_path = item['exec']
                
                # Check for {project-root} variable
                if '{project-root}' not in workflow_path:
                    self._add_result(
                        category, 
                        f"Workflow path uses project-root variable",
                        False, 
                        f"Hardcoded path: {workflow_path}"
                    )
                else:
                    self._add_result(
                        category, 
                        f"Workflow path format correct",
                        True, 
                        f"Path: {workflow_path}"
                    )
                
                # Check path format
                if '_bmad/' not in workflow_path:
                    self._add_result(
                        category,
                        f"Workflow in _bmad directory",
                        False,
                        f"Invalid path: {workflow_path}"
                    )
    
    # === YAML Structure Validation ===
    
    def validate_sidecar_structure(self):
        """Validate sidecar configuration matches actual structure"""
        category = "YAML Structure"
        
        has_sidecar = self.agent_data.get('agent', {}).get('metadata', {}).get('hasSidecar', False)
        
        # Check if sidecar folder exists
        agent_dir = self.agent_path.parent
        sidecar_folder = agent_dir / self.agent_path.stem
        sidecar_exists = sidecar_folder.exists() and sidecar_folder.is_dir()
        
        if has_sidecar and not sidecar_exists:
            self._add_result(
                category,
                "Sidecar configuration matches structure",
                False,
                f"hasSidecar=true but folder not found: {sidecar_folder}"
            )
        elif not has_sidecar and sidecar_exists:
            self._add_result(
                category,
                "Sidecar configuration matches structure",
                False,
                f"hasSidecar=false but folder exists: {sidecar_folder}"
            )
        else:
            self._add_result(
                category,
                "Sidecar configuration matches structure",
                True,
                f"hasSidecar={has_sidecar}, folder_exists={sidecar_exists}"
            )
    
    # === Menu Validation ===
    
    def validate_menu_handlers(self):
        """Validate menu item handlers and paths"""
        category = "Menu Validation"
        
        menu_items = self.agent_data.get('agent', {}).get('menu', [])
        
        for item in menu_items:
            # Check for 'action' instead of 'exec' for workflows
            if 'action' in item and item['action'].endswith('.md'):
                self._add_result(
                    category,
                    "Uses 'exec' for workflows (not 'action')",
                    False,
                    f"Item uses 'action' for workflow: {item.get('name', 'unnamed')}"
                )
            
            # Check for 'todo' placeholders
            if item.get('exec') == 'todo':
                desc = item.get('desc', '')
                if 'coming soon' in desc.lower() or 'planned' in desc.lower():
                    self._add_result(
                        category,
                        "Unimplemented features documented",
                        True,
                        f"TODO item documented: {item.get('name', 'unnamed')}"
                    )
                else:
                    self._add_result(
                        category,
                        "Unimplemented features documented",
                        False,
                        f"TODO item lacks documentation: {item.get('name', 'unnamed')}"
                    )
    
    # === Workflow Path Validation ===
    
    def validate_workflow_paths(self):
        """Validate workflow path formats"""
        category = "Workflow Path Validation"
        
        menu_items = self.agent_data.get('agent', {}).get('menu', [])
        
        for item in menu_items:
            if 'exec' in item and item['exec'] != 'todo':
                workflow_path = item['exec']
                
                # Module workflow pattern
                module_pattern = r'\{project-root\}/_bmad/[a-z-]+/workflows/.+/workflow\.(md|yaml)'
                # Core workflow pattern
                core_pattern = r'\{project-root\}/_bmad/core/workflows/.+/workflow\.(md|yaml)'
                
                if re.match(module_pattern, workflow_path) or re.match(core_pattern, workflow_path):
                    self._add_result(
                        category,
                        f"Workflow path format valid",
                        True,
                        f"Path: {workflow_path}"
                    )
                else:
                    self._add_result(
                        category,
                        f"Workflow path format valid",
                        False,
                        f"Invalid format: {workflow_path}"
                    )
    
    # === Run All Validations ===
    
    def run_validation(self) -> Tuple[int, int]:
        """Run all validations and return (passed, total)"""
        self.validate_module_membership()
        self.validate_workflow_integration()
        self.validate_sidecar_structure()
        self.validate_menu_handlers()
        self.validate_workflow_paths()
        
        passed = sum(1 for r in self.validation_results if r['passed'])
        total = len(self.validation_results)
        
        return passed, total
    
    def print_report(self):
        """Print validation report"""
        print("=" * 80)
        print(f"AGENT VALIDATION REPORT: {self.agent_path.name}")
        print("=" * 80)
        
        # Group by category
        by_category = {}
        for result in self.validation_results:
            cat = result['category']
            if cat not in by_category:
                by_category[cat] = []
            by_category[cat].append(result)
        
        # Print results by category
        for category, results in by_category.items():
            print(f"\n## {category}")
            print("-" * 80)
            
            for r in results:
                status = "✅ PASS" if r['passed'] else "❌ FAIL"
                print(f"{status} | {r['check']}")
                if r['details']:
                    print(f"         {r['details']}")
        
        # Summary
        passed = sum(1 for r in self.validation_results if r['passed'])
        total = len(self.validation_results)
        percentage = (passed / total * 100) if total > 0 else 0
        
        print("\n" + "=" * 80)
        print(f"SUMMARY: {passed}/{total} checks passed ({percentage:.1f}%)")
        print("=" * 80)


def test_analyst_agent():
    """Test BMM analyst agent"""
    agent_path = PROJECT_ROOT / "_bmad/bmm/agents/analyst.agent.yaml"
    
    if not agent_path.exists():
        print(f"⚠️  Agent not found: {agent_path}")
        return
    
    validator = AgentValidator(str(agent_path))
    passed, total = validator.run_validation()
    validator.print_report()
    
    assert passed == total, f"Analyst agent validation failed: {passed}/{total} checks passed"


def test_architect_agent():
    """Test BMM architect agent"""
    agent_path = PROJECT_ROOT / "_bmad/bmm/agents/architect.agent.yaml"
    
    if not agent_path.exists():
        print(f"⚠️  Agent not found: {agent_path}")
        return
    
    validator = AgentValidator(str(agent_path))
    passed, total = validator.run_validation()
    validator.print_report()
    
    # Allow some warnings, but should pass most checks
    threshold = 0.8
    assert (passed / total) >= threshold, f"Architect agent validation below threshold: {passed}/{total}"


def test_game_designer_agent():
    """Test BMGD game-designer agent"""
    agent_path = PROJECT_ROOT / "_bmad/bmgd/agents/game-designer.agent.yaml"
    
    if not agent_path.exists():
        print(f"⚠️  Agent not found: {agent_path}")
        return
    
    validator = AgentValidator(str(agent_path))
    passed, total = validator.run_validation()
    validator.print_report()
    
    threshold = 0.8
    assert (passed / total) >= threshold, f"Game designer agent validation below threshold: {passed}/{total}"


if __name__ == "__main__":
    print("\n🔍 Running BMAD Module Agent Integration Tests...")
    print("=" * 80)
    
    try:
        print("\n### Test 1: Analyst Agent (BMM)")
        test_analyst_agent()
        
        print("\n### Test 2: Architect Agent (BMM)")
        test_architect_agent()
        
        print("\n### Test 3: Game Designer Agent (BMGD)")
        test_game_designer_agent()
        
        print("\n" + "=" * 80)
        print("✅ ALL INTEGRATION TESTS PASSED")
        print("=" * 80)
        
    except AssertionError as e:
        print(f"\n❌ TEST FAILED: {e}")
        exit(1)
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
