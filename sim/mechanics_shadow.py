import random
from typing import List, Optional
from .models import Agent, Zone, ZONE_PHYSICS, AgentArchetype, Contract

def update_signal_noise(zone: Zone, agents: List[Agent]):
    """
    Updates the zone's signal noise floor based on inequality.
    """
    physics = ZONE_PHYSICS[zone]
    
    # Calculate Gini / Wealth Velocity Variance
    deltas = [a.visible_wealth_delta for a in agents if a.current_zone == zone]
    if not deltas: return
    
    avg_delta = sum(deltas) / len(deltas)
    physics.average_wealth_delta = avg_delta
    
    # Check for "Tall Poppies"
    for a in agents:
        if a.current_zone == zone:
            if a.visible_wealth_delta > avg_delta * 2.0:
                 # Envy trigger
                 physics.signal_noise_floor = min(1.0, physics.signal_noise_floor + 0.05)
            elif a.masked_until_tick > 0:
                 # Masking reduces noise
                 physics.signal_noise_floor = max(0.1, physics.signal_noise_floor - 0.05)

def perform_masking(agent: Agent, current_tick: int) -> str:
    """
    Agent sacrifices time to lower visibility/noise.
    """
    agent.masked_until_tick = current_tick + 3
    agent.visible_wealth_delta = 0.0 # Fake it
    return "Masking capacity to reset social friction"

def calculate_gctr_path(agent: Agent, target_zone: Zone, gatekeepers: List[Agent]) -> str:
    """
    Generative Cut-the-Rope Pathfinding.
    Returns: "DIRECT" or "SIDE_DOOR"
    """
    # 1. Build Attack Graph (Simplified)
    # Direct Path Resistance = Gatekeeper Paranoia * Agent Visibility
    
    gatekeeper = next((g for g in gatekeepers if g.current_zone == target_zone), None)
    if not gatekeeper: return "DIRECT"
    
    # Gatekeeper paranoia is roughly their surveillance/mute skill
    resistance = gatekeeper.mute_skill * (agent.stats.ambition + agent.broadcast_level)
    
    # 2. Check Noise
    noise_penalty = ZONE_PHYSICS[agent.current_zone].signal_noise_floor
    
    total_friction = resistance + noise_penalty
    
    if total_friction > 0.7:
        return "SIDE_DOOR" # Path of least resistance
    return "DIRECT"

def generate_side_door_contract(agent: Agent) -> Contract:
    """
    Generates a low-value contract that builds 'Trusted' status.
    """
    return Contract(
        id=f"SD-{random.randint(100,999)}",
        zone=agent.current_zone,
        financial_payout=2.0,
        reputation_payout=0.0,
        difficulty=0.2,
        owner_id="NEIGHBOR"
    )

def evaluate_proposal(gatekeeper: Agent, proposer: Agent, contract: Contract, split: float) -> str:
    """
    Gatekeeper logic for accepting/rejecting based on Status Arbitrage.
    split: % of reputation going to Gatekeeper (0.0 to 1.0)
    """
    # Nash Equilibrium Logic
    # Payoff = (Reputation_Gain * Status_Ambition) - (Threat * Paranoia)
    
    reputation_gain = contract.reputation_payout * split
    utility = reputation_gain * gatekeeper.stats.status_ambition
    
    threat = proposer.stats.threat_level
    if proposer.masked_until_tick > 0:
        threat *= 0.5 # Masking works partially
        
    cost = threat * gatekeeper.mute_skill # Paranoia
    
    if utility > cost:
        return "ACCEPT"
    return "BLOCK"
