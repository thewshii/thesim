from .models import Agent, AgentArchetype

def get_group_multiplier(agent_a: Agent, agent_b: Agent) -> float:
    if agent_a.archetype == AgentArchetype.FAMILY and agent_b.archetype == AgentArchetype.FAMILY:
        return 1.5
    if agent_a.archetype == AgentArchetype.NEIGHBOR and agent_b.archetype == AgentArchetype.NEIGHBOR:
        return 1.2
    return 1.0

def calculate_coalition_pressure(target: Agent, neighbors: list[Agent]) -> float:
    """
    If neighbors are hostile/envious, pressure increases.
    """
    pressure = 0.0
    for n in neighbors:
        if n.stats.envy_threshold < target.stats.access:
            pressure += 0.1
    return pressure
