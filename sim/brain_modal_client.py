import random
import json
import time
from typing import Optional
from .models import Agent, Zone
from .brain_protocol import BrainContext, AgentAction

def construct_system_prompt(agent_id: str, archetype: str) -> str:
    return f"""You are agent {agent_id}, a {archetype} in a game-theoretic social simulation.
Your goal is to survive, accumulate capital, and navigate social friction.

RULES OF THE WORLD:
1. ZONES:
   - HOME: Safe, hard to detect, but memory decays fast.
   - GOVERNMENT_SPACE: High access rewards, but Gatekeepers scrutinize everything.
   - COMMERCIAL_SPACE: Best for transactions, but risk of scams/sabotage.
   - LOW_INCOME_AREA: High chaos, high sabotage risk, but low reader density.
   - PUBLIC_MEDIA: Global reach, permanent memory, high scrutiny.

2. MECHANICS:
   - SIGNAL FIELD: You emit a latent signal based on your ambition and broadcast level.
   - MUTE: You can suppress your signal, but it requires focus and can fail.
   - INTERCEPTS: You receive noisy reports on others' intents if they are nearby.
   - ECONOMY: Use ECONOMIC_ACTION to earn. Use SABOTAGE to drain rivals.
   - SHADOW OPS: Use MASK_CAPACITY to reduce envy noise. Use PROPOSE_CONTRACT to bribe Gatekeepers with Status (not cash).

3. YOUR BRAIN:
   - You must provide a 'reasoning' for every action.
   - You can update your 'Strategy Frame' (Objective, Blockers, Next Steps, Avoiding).
   - You MUST output a strict JSON object.

Output JSON format:
{{
  "action_type": "MOVE|ADJUST_BROADCAST|ATTEMPT_MUTE|WAIT|ECONOMIC_ACTION|SABOTAGE|MASK_CAPACITY|PROPOSE_CONTRACT",
  "target": "ZoneName or AgentID",
  "parameter": float,
  "reasoning": "Your step-by-step logic",
  "new_strategy": {{ "objective": "...", "blockers": [...], "next_steps": "...", "avoiding": "..." }}
}}"""

class BrainInterface:
    def decide(self, context: BrainContext) -> AgentAction:
        raise NotImplementedError

class LocalDummyBrain(BrainInterface):
    """
    A fallback brain that simulates LLM-style decision making with explicit reasoning.
    """
    def decide(self, context: BrainContext) -> AgentAction:
        time_start = time.time()
        
        # Decision logic based on context (simulating LLM heuristics)
        roll = random.random()
        action_type = "WAIT"
        target = None
        parameter = None
        reasoning = "Observing."

        if context['cash_balance'] < 5.0:
            action_type = "ECONOMIC_ACTION"
            reasoning = "Capital is critically low. Prioritizing resource acquisition over social positioning."
            target = None
        elif context['stats']['ambition'] > 0.8 and context['current_zone'] != "GOVERNMENT_SPACE":
            # G-CTR Check (Simulated)
            # If high friction, try Side Door
            if roll < 0.4:
                action_type = "PROPOSE_CONTRACT"
                target = "GK1" # Assume known gatekeeper
                parameter = 0.9 # High split for attribution arbitrage
                reasoning = "Direct path blocked. Proposing attribution arbitrage to Gatekeeper (Side Door)."
            else:
                action_type = "MOVE"
                target = "GOVERNMENT_SPACE"
                reasoning = f"Current ambition ({context['stats']['ambition']}) requires institutional access. Moving to Government Space."
        elif any(r['topic'] == 'LEAK' for r in context['rumors']):
            action_type = "ATTEMPT_MUTE"
            reasoning = "Active leaks detected in field. Engaging signal suppression to minimize exposure."
            target = None
        elif roll < 0.2:
            action_type = "MASK_CAPACITY"
            reasoning = "Social friction rising. Engaging masking to lower signal noise floor."
        else:
            action_type = random.choice(["WAIT", "ADJUST_BROADCAST", "MOVE"])
            target = random.choice([z.value for z in Zone]) if action_type == "MOVE" else None
            reasoning = "Maintaining current posture while monitoring signal field for opportunities."

        action: AgentAction = {
            "action_type": action_type,
            "target": target,
            "content": None,
            "parameter": parameter if parameter else (random.random() if action_type == "ADJUST_BROADCAST" else None),
            "reasoning": reasoning,
            "new_strategy": None
        }

        if random.random() < 0.3:
            action["new_strategy"] = {
                "objective": "Consolidate resources" if context['cash_balance'] < 20 else "Infiltrate hierarchy",
                "blockers": ["Gatekeeper scrutiny" if context['current_zone'] == "GOVERNMENT_SPACE" else "Market noise"],
                "next_steps": "Seek low-risk earn opportunity",
                "avoiding": "Public exposure"
            }

        return action

class ModalBrain(BrainInterface):
    """
    Actual Modal LLM Client using Gemma-3-27b via vLLM.
    Requires 'modal' package.
    """
    def __init__(self, model_name: str = "ignored"):
        import modal
        print("[ModalBrain] Connecting to 'sim-inference-gemma-v3'...")
        try:
            self.f = modal.Function.from_name("sim-inference-gemma-v3", "generate")
            print("[ModalBrain] Connection SUCCESS.")
        except Exception as e:
            print(f"[ModalBrain] Connection FAILED: {e}")
            raise e
        
    def decide(self, context: BrainContext) -> AgentAction:
        system = construct_system_prompt(context['agent_id'], "Agent")
        user = f"Current Context: {json.dumps(context)}"
        
        print(f"\n[ModalBrain] SENDING PROMPT TO AGENT {context['agent_id']}...")
        
        # Call Modal and BLOCK until response
        try:
            response_str = self.f.remote(system, user, "gemma")
            print(f"[ModalBrain] RESPONSE RECEIVED ({len(response_str)} chars)")
            
            # Parse JSON
            start = response_str.find('{')
            end = response_str.rfind('}') + 1
            if start != -1 and end != -1:
                json_str = response_str[start:end]
                action = json.loads(json_str)
                return action
            else:
                print(f"[ModalBrain] JSON PARSE ERROR. Raw: {response_str}")
                return {"action_type": "WAIT", "target": None, "parameter": None, "reasoning": "Brain Malfunction (JSON Error)", "new_strategy": None}
                
        except Exception as e:
            print(f"[ModalBrain] RPC ERROR: {e}")
            raise e

def get_brain(use_modal=False) -> BrainInterface:
    if use_modal:
        return ModalBrain()
    return LocalDummyBrain()
