from enum import Enum, auto
from dataclasses import dataclass, field
from typing import List, Dict, Optional, NamedTuple
import json

class Zone(Enum):
    HOME = "HOME"
    NEIGHBORHOOD = "NEIGHBORHOOD"
    LOW_INCOME_AREA = "LOW_INCOME_AREA"
    GOVERNMENT_SPACE = "GOVERNMENT_SPACE"
    PUBLIC_MEDIA = "PUBLIC_MEDIA"
    COMMERCIAL_SPACE = "COMMERCIAL_SPACE"

@dataclass
class ZonePhysics:
    signal_radius: float 
    leak_probability: float 
    reader_density_modifier: float 
    memory_decay_rate: float 
    mute_effectiveness: float 
    sabotage_prob: float = 0.0 
    opportunity_rating: float = 0.0
    # Envy / Noise Mechanics
    local_gini_coefficient: float = 0.0 # 0.0 to 1.0 (Inequality)
    signal_noise_floor: float = 0.1 # Baseline noise level
    average_wealth_delta: float = 0.0 # Moving average of wealth change

ZONE_PHYSICS = {
    Zone.HOME: ZonePhysics(0.1, 0.05, 0.5, 0.2, 0.8, 0.0, 0.1), 
    Zone.NEIGHBORHOOD: ZonePhysics(0.3, 0.2, 1.0, 0.1, 0.5, 0.05, 0.3, 0.3, 0.15, 0.5), 
    Zone.LOW_INCOME_AREA: ZonePhysics(0.4, 0.4, 1.2, 0.05, 0.3, 0.3, 0.4, 0.6, 0.3, 0.2), 
    Zone.GOVERNMENT_SPACE: ZonePhysics(0.2, 0.1, 2.0, 0.01, 0.6, 0.1, 0.8, 0.4, 0.1, 1.0), 
    Zone.PUBLIC_MEDIA: ZonePhysics(1.0, 0.9, 3.0, 0.0, 0.1, 0.0, 0.5, 0.8, 0.5, 5.0), 
    Zone.COMMERCIAL_SPACE: ZonePhysics(0.5, 0.3, 1.5, 0.1, 0.4, 0.1, 0.7, 0.5, 0.2, 2.0) 
}

class AgentArchetype(Enum):
    PLAYER_ONE = "P1"
    GATEKEEPER = "GATEKEEPER"
    SMEARER = "SMEARER"
    CO_OPTER = "CO_OPTER"
    MORALIZER = "MORALIZER"
    CHAOS_AGENT = "CHAOS"
    WATCHDOG = "WATCHDOG"
    NEUTRAL = "NEUTRAL"
    FAMILY = "FAMILY"
    NEIGHBOR = "NEIGHBOR"

@dataclass
class AgentStats:
    credibility: float = 0.5
    influence: float = 0.1
    access: float = 0.1
    ambition: float = 0.5       
    growth_velocity: float = 0.1 
    threat_level: float = 0.0   
    resilience: float = 0.5
    envy_threshold: float = 0.5
    chaos_affinity: float = 0.1
    risk_tolerance: float = 0.5
    greed_factor: float = 0.5
    sabotage_propensity: float = 0.1
    status_ambition: float = 0.5 # For Gatekeepers (Desire for credit)

@dataclass
class StrategyFrame:
    objective: str = "Survive"
    blockers: List[str] = field(default_factory=list)
    next_steps: str = "Observe field"
    avoiding: str = "Unnecessary risk"

@dataclass
class Agent:
    id: str
    name: str
    archetype: AgentArchetype
    current_zone: Zone
    stats: AgentStats
    
    cash_balance: float = 0.0
    
    # Whisper / Signal Traits
    whisper_read_skill: float = 0.1
    tap_focus: float = 0.0 
    patience: float = 0.5
    
    # Dynamic State
    broadcast_level: float = 0.5 
    mute_active: bool = False
    mute_skill: float = 0.1
    stress: float = 0.0
    
    # Masking Mechanic
    masked_until_tick: int = 0
    visible_wealth_delta: float = 0.0
    wealth_history: List[float] = field(default_factory=list) # Last 5 ticks
    
    # Learning / Adaptation
    learning_rate: float = 0.05
    experience: int = 0
    
    # Strategy
    strategy: StrategyFrame = field(default_factory=StrategyFrame)
    
    # Throttling
    intercept_cooldowns: Dict[str, int] = field(default_factory=dict) 
    
    # Memory
    memory: Dict[str, Dict] = field(default_factory=dict)

    def to_json(self):
        return json.dumps({
            "id": self.id,
            "name": self.name,
            "archetype": self.archetype.value,
            "zone": self.current_zone.value,
            "stats": self.stats.__dict__,
            "cash": self.cash_balance,
            "exp": self.experience,
            "strategy": self.strategy.__dict__
        })

@dataclass
class EquilibriumReport:
    type: str # "WEALTH", "STABILITY", "COVERT_INFILTRATION"
    reason: str
    causal_factors: List[str]
    reward_applied: float

@dataclass
class SignalPacket:
    emitter_id: str
    zone: Zone
    emission_strength: float
    mute_active: bool
    leak_factor: float
    ambition: float
    growth_velocity: float
    threat_level: float
    public_context: Optional[str] = None

@dataclass
class DecodeResult:
    reader_id: str
    emitter_id: str
    zone_relation: str 
    snr: float
    tier_reached: int
    est_ambition: float
    est_growth: float
    est_threat: float
    topic_label: str
    detail_summary: str
    confidence: float
    why_it_matters: str

@dataclass
class Rumor:
    id: str
    topic: str 
    content: str
    originator_id: str
    spread_rate: float
    stickiness: float
    denial_penalty: float
    active: bool = True
    mutations: int = 0

@dataclass
class SimulationEvent:
    id: int
    tick: int
    type: str 
    agent_id: str
    description: str
    zone: str
    metadata: Dict = field(default_factory=dict)

@dataclass
class Contract:
    id: str
    zone: Zone
    financial_payout: float
    reputation_payout: float
    difficulty: float
    owner_id: str