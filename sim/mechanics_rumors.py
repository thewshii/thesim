import random
from .models import Rumor, Agent, AgentStats

def create_rumor(originator: Agent, topic: str, content: str) -> Rumor:
    # Stickiness depends on originator credibility and influence
    stickiness = (originator.stats.credibility * 0.4) + (originator.stats.influence * 0.6)
    
    # Spread rate starts based on stickiness but mutates
    spread_rate = stickiness * random.uniform(0.8, 1.2)
    
    return Rumor(
        id=f"R_{random.randint(1000,9999)}",
        topic=topic,
        content=content,
        originator_id=originator.id,
        spread_rate=spread_rate,
        stickiness=stickiness,
        denial_penalty=0.2 # Base penalty
    )

def process_denial(rumor: Rumor, denier: Agent) -> str:
    """
    Returns the outcome string.
    Modifies rumor stats in place.
    """
    # If denier has high credibility, they can quash it.
    # If rumor is sticky, denial backfires.
    
    impact = denier.stats.credibility - rumor.stickiness
    
    if impact > 0.2:
        rumor.active = False
        return "QUASHED"
    elif impact < -0.2:
        # Backfire
        rumor.spread_rate += rumor.denial_penalty
        rumor.stickiness += 0.1
        return "BACKFIRE"
    else:
        return "INEFFECTIVE"

def mutate_rumor(rumor: Rumor):
    """
    Rumors get distorted over time.
    """
    if random.random() < 0.3:
        rumor.mutations += 1
        rumor.stickiness *= 0.9 # Loses coherence
        rumor.spread_rate *= 1.1 # But becomes more sensational
