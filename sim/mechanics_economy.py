import random
from typing import Optional
from .models import Agent, Zone, ZONE_PHYSICS, AgentArchetype, EquilibriumReport

def attempt_earn(agent: Agent) -> tuple[float, str]:
    phys = ZONE_PHYSICS[agent.current_zone]
    opportunity_chance = phys.opportunity_rating * (0.5 + (agent.stats.access * 0.5))
    
    if random.random() > opportunity_chance:
        return 0.0, "No opportunity found"
        
    base_val = 1.0
    if agent.current_zone == Zone.COMMERCIAL_SPACE: base_val = 5.0
    elif agent.current_zone == Zone.GOVERNMENT_SPACE: base_val = 10.0
    elif agent.current_zone == Zone.LOW_INCOME_AREA: base_val = 2.0
        
    risk_roll = random.random()
    if risk_roll < phys.sabotage_prob:
        loss = base_val * 0.5
        return -loss, "Transaction failed/scammed"
        
    amount = base_val * (0.8 + random.random() * 0.4)
    # Learning on success
    agent.experience += 1
    return amount, "Transaction successful"

def attempt_sabotage(attacker: Agent, target: Agent) -> tuple[float, str]:
    if attacker.id == target.id: return 0.0, "Self"
    if random.random() > attacker.stats.sabotage_propensity: return 0.0, "No intent"
        
    attack_score = attacker.stats.influence + attacker.stats.chaos_affinity
    defense_score = target.stats.resilience + target.stats.credibility
    
    if attack_score > defense_score + random.uniform(-0.2, 0.2):
        damage = 2.0 * attack_score
        attacker.experience += 1
        return damage, f"Sabotaged by {attacker.id}"
    
    return 0.0, "Sabotage failed"

def perform_learning(agent: Agent, result_type: str):
    """
    Adjust stats based on experience.
    """
    lr = agent.learning_rate
    if result_type == "SUCCESSFUL_EARN":
        agent.stats.access = min(1.0, agent.stats.access + lr * 0.5)
        agent.stats.risk_tolerance = min(1.0, agent.stats.risk_tolerance + lr * 0.2)
    elif result_type == "SABOTAGE_DEFENSE":
        agent.mute_skill = min(1.0, agent.mute_skill + lr)
        agent.stats.resilience = min(1.0, agent.stats.resilience + lr * 0.5)
    elif result_type == "INTERCEPT_SUCCESS":
        agent.whisper_read_skill = min(1.0, agent.whisper_read_skill + lr)

def check_equilibrium(p1: Agent, all_agents: list[Agent]) -> Optional[EquilibriumReport]:
    """
    Detailed equilibrium check with explanation.
    """
    factors = []
    
    # 1. Wealth Stability
    if p1.cash_balance > 50.0:
        factors.append(f"Wealth buffer established (${p1.cash_balance:.2f})")
    
    # 2. Social Friction (Are hostile agents active/near?)
    hostile_nearby = [a for a in all_agents if a.current_zone == p1.current_zone and a.stats.sabotage_propensity > 0.6]
    if not hostile_nearby and p1.current_zone != Zone.PUBLIC_MEDIA:
        factors.append(f"Low friction environment ({p1.current_zone.value})")
        
    # 3. Defensive Posture
    if p1.mute_active and p1.stress < 0.2:
        factors.append("Disciplined signal suppression (Mute Active)")

    # Evaluate
    if p1.cash_balance > 60.0 and len(factors) >= 2:
        return EquilibriumReport(
            type="WEALTH_ACCUMULATION",
            reason="P1 has leveraged zone safety and capital growth into a stable state.",
            causal_factors=factors,
            reward_applied=10.0
        )
        
    if p1.current_zone == Zone.GOVERNMENT_SPACE and p1.stats.access > 0.8 and p1.stats.credibility > 0.8:
        return EquilibriumReport(
            type="INSTITUTIONAL_LOCKIN",
            reason="P1 has achieved high-tier institutional credibility and access.",
            causal_factors=factors + ["High Access + Credibility"],
            reward_applied=20.0
        )
        
    return None
