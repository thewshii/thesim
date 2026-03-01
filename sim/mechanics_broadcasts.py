import random
from .models import SimulationEvent, Zone

BROADCAST_TOPICS = [
    "Economic Downturn",
    "Political Scandal",
    "Infrastructure Failure",
    "New Regulation",
    "Celebrity Gossip"
]

def generate_broadcast(tick: int) -> SimulationEvent:
    topic = random.choice(BROADCAST_TOPICS)
    
    return SimulationEvent(
        id=random.randint(10000, 99999),
        tick=tick,
        type="BROADCAST",
        agent_id="SYSTEM",
        description=f"Global Broadcast: {topic}",
        zone=Zone.PUBLIC_MEDIA.value,
        metadata={"topic": topic, "severity": random.random()}
    )
