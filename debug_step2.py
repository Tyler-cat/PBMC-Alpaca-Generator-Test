#!/usr/bin/env python3
"""
Debug Step 2 entity detection
"""

import os
import sys
from pathlib import Path

# 添加项目路径到sys.path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def debug_entity_detection():
    """Debug entity detection logic"""
    question = "How does NLRC3 deficiency affect pro-inflammatory cytokine production (IL-1β, TNF, IL-6) in immune cells?"
    question_lower = question.lower()
    
    print(f"Question: {question}")
    print(f"Question lower: {question_lower}")
    
    # Test molecule detection
    molecules = ['nlrc3', 'il-1β', 'il-1beta', 'il-6', 'tnf', 'il-18', 'pi3k', 'akt', 'mtor', 'nf-κb', 'nf-kb', 'stat3']
    key_molecules = []
    
    for mol in molecules:
        if mol in question_lower:
            key_molecules.append(mol.upper())
            print(f"  Found molecule: {mol} -> {mol.upper()}")
    
    print(f"Key molecules: {key_molecules}")
    
    # Test deficiency detection
    deficiency_terms = ['deficiency', 'deficient', 'deletion', 'knockout', 'loss']
    deficiency_found = any(term in question_lower for term in deficiency_terms)
    print(f"Deficiency found: {deficiency_found}")
    
    # Test cytokine detection  
    cytokine_terms = ['cytokine', 'chemokine']
    cytokine_found = any(term in question_lower for term in cytokine_terms)
    print(f"Cytokine found: {cytokine_found}")
    
    # Test the conditions
    nlrc3_condition = 'NLRC3' in key_molecules  # Fixed: check for uppercase
    deficiency_condition = 'deficiency' in question_lower
    cytokine_condition = 'cytokine' in question_lower
    
    print(f"NLRC3 in molecules: {nlrc3_condition}")
    print(f"Deficiency in question: {deficiency_condition}")
    print(f"Cytokine in question: {cytokine_condition}")
    
    print(f"Should match NLRC3 cytokine pattern: {nlrc3_condition and deficiency_condition and cytokine_condition}")

def debug_medical_insights():
    """Debug medical insights extraction"""
    
    # Import here to catch any errors
    try:
        from tools.generate_alpaca import _extract_medical_insights
        evidence = ["NLRC3 deficiency leads to elevated IL-1β and TNF levels in macrophages"]
        knowledge_concepts = ["NLRC3 function", "cytokine production", "inflammatory response"]
        
        insights = _extract_medical_insights(evidence, knowledge_concepts, "en")
        print(f"Medical insights: {insights}")
        return insights
        
    except Exception as e:
        print(f"Error in medical insights: {e}")
        return []

if __name__ == "__main__":
    print("=== Debug Entity Detection ===")
    debug_entity_detection()
    
    print("\n=== Debug Medical Insights ===")
    debug_medical_insights()