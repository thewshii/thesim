from typing import TypedDict, List, Literal, Optional

class AgentAction(TypedDict):
    action_type: Literal["MOVE", "ADJUST_BROADCAST", "ATTEMPT_MUTE", "WAIT", "ECONOMIC_ACTION", "SABOTAGE", "MASK_CAPACITY", "PROPOSE_CONTRACT"]
    target: Optional[str] 
    content: Optional[str] 
    parameter: Optional[float] 
    reasoning: str # The LLM's justification for this action
    new_strategy: Optional[dict] # {objective, blockers, next_steps, avoiding}

class BrainContext(TypedDict):
    agent_id: str
    current_zone: str
    cash_balance: float
    stats: dict
    current_strategy: dict
    visible_agents: List[dict] 
    recent_events: List[str]
    rumors: List[dict]
