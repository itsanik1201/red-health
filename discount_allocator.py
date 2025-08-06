import json
import math
import sys
from typing import List, Dict, Optional

class SalesAgent:
    def __init__(self, agent_data: Dict):
        self.id = agent_data['id']
        self.performance_score = agent_data['performanceScore']
        self.seniority_months = agent_data['seniorityMonths']
        self.target_achieved_percent = agent_data['targetAchievedPercent']
        self.active_clients = agent_data['activeClients']
        
    def to_dict(self):
        return {
            'id': self.id,
            'performanceScore': self.performance_score,
            'seniorityMonths': self.seniority_months,
            'targetAchievedPercent': self.target_achieved_percent,
            'activeClients': self.active_clients
        }

class DiscountAllocator:
    def __init__(self, 
                 site_kitty: float, 
                 sales_agents: List[Dict],
                 min_discount: Optional[float] = None,
                 max_discount: Optional[float] = None):
        self.site_kitty = site_kitty
        self.sales_agents = [SalesAgent(agent) for agent in sales_agents]
        self.min_discount = min_discount
        self.max_discount = max_discount
        
    def calculate_weights(self) -> Dict[str, float]:
        """Calculate weights for each agent based on their attributes"""
        weights = {}
        
        for agent in self.sales_agents:
            # Normalize each attribute to 0-1 scale and combine with weights
            # These weights can be made configurable
            weight = (
                0.4 * (agent.performance_score / 100) +  # Performance 40% weight
                0.2 * (min(agent.seniority_months, 60) / 60) +  # Seniority 20% weight (capped at 5 years)
                0.3 * (agent.target_achieved_percent / 100) +  # Target achievement 30% weight
                0.1 * (agent.active_clients / 20)  # Active clients 10% weight (capped at 20)
            )
            weights[agent.id] = weight
            
        return weights
    
    def allocate_discounts(self) -> Dict:
        """Allocate discounts to each agent based on calculated weights"""
        if not self.sales_agents:
            return {"allocations": [], "remaining_kitty": self.site_kitty}
            
        weights = self.calculate_weights()
        total_weight = sum(weights.values())
        
        if total_weight == 0:
            # All agents have zero weight - distribute equally
            equal_share = self.site_kitty / len(self.sales_agents)
            allocations = [
                {
                    "id": agent.id,
                    "assignedDiscount": equal_share,
                    "justification": "Equal distribution as all agents had same scores"
                }
                for agent in self.sales_agents
            ]
            return {"allocations": allocations, "remaining_kitty": 0}
            
        # Calculate initial allocations based on weights
        allocations = []
        remaining_kitty = self.site_kitty
        
        for agent in self.sales_agents:
            share = (weights[agent.id] / total_weight) * self.site_kitty
            
            # Apply min/max constraints if provided
            if self.min_discount is not None and share < self.min_discount:
                share = self.min_discount
            if self.max_discount is not None and share > self.max_discount:
                share = self.max_discount
                
            # Round to nearest integer for currency
            share = round(share)
            
            allocations.append({
                "id": agent.id,
                "assignedDiscount": share,
                "justification": self.generate_justification(agent, share)
            })
            remaining_kitty -= share
            
        # Handle rounding errors by adjusting the last allocation
        if remaining_kitty != 0 and allocations:
            allocations[-1]["assignedDiscount"] += remaining_kitty
            remaining_kitty = 0
            
        return {"allocations": allocations, "remaining_kitty": max(0, remaining_kitty)}
    
    def generate_justification(self, agent: SalesAgent, assigned_amount: float) -> str:
        """Generate a human-readable justification for the allocation"""
        justifications = []
        
        if agent.performance_score >= 80:
            justifications.append("high performance")
        elif agent.performance_score <= 50:
            justifications.append("needs performance improvement")
            
        if agent.seniority_months >= 24:
            justifications.append("long-term contribution")
        elif agent.seniority_months <= 6:
            justifications.append("new team member")
            
        if agent.target_achieved_percent >= 90:
            justifications.append("excellent target achievement")
        elif agent.target_achieved_percent <= 60:
            justifications.append("moderate target achievement")
            
        if agent.active_clients >= 15:
            justifications.append("high client responsibility")
            
        if not justifications:
            return "Standard allocation based on overall contribution"
            
        return "Allocation based on " + ", ".join(justifications)

def main(input_file: str, output_file: str):
    """Main function to read input, process allocations, and write output"""
    try:
        with open(input_file, 'r') as f:
            input_data = json.load(f)
            
        allocator = DiscountAllocator(
            site_kitty=input_data['siteKitty'],
            sales_agents=input_data['salesAgents']
        )
        
        result = allocator.allocate_discounts()
        
        with open(output_file, 'w') as f:
            json.dump(result, f, indent=2)
            
        print(f"Successfully allocated discounts. Results written to {output_file}")
        
    except FileNotFoundError:
        print(f"Error: Input file {input_file} not found.")
        sys.exit(1)
    except json.JSONDecodeError:
        print(f"Error: Input file {input_file} is not valid JSON.")
        sys.exit(1)
    except KeyError as e:
        print(f"Error: Missing required field in input - {str(e)}")
        sys.exit(1)
    except Exception as e:
        print(f"An unexpected error occurred: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python discount_allocator.py <input_file.json> <output_file.json>")
        sys.exit(1)
        
    input_file = sys.argv[1]
    output_file = sys.argv[2]
    main(input_file, output_file)