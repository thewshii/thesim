import random
from typing import Optional
from .models import Agent, Zone, ZONE_PHYSICS, SignalPacket, DecodeResult, AgentArchetype

def generate_signal_packet(agent: Agent, public_context: Optional[str] = None) -> SignalPacket:
    """
    Creates the deterministic signal packet emitted by an agent for this tick.
    """
    # 1. Calculate Emission Strength
    # Emission = Broadcast Level * Stress * (1.0 if No Mute else Mute_Leak_Factor)
    base_signal = agent.broadcast_level
    stress_mult = 1.0 + (agent.stress * 1.5) # Stress amplifies significantly
    
    # Mute Logic
    leak_factor = 1.0
    if agent.mute_active:
        zone_physics = ZONE_PHYSICS[agent.current_zone]
        # Check for success
        success_chance = (agent.mute_skill * 0.7) + (zone_physics.mute_effectiveness * 0.3)
        if random.random() < success_chance:
            leak_factor = 0.1 # Successful mute
        else:
            leak_factor = 0.8 # Failed mute (panic factor)
    
    strength = base_signal * stress_mult * leak_factor
    
    return SignalPacket(
        emitter_id=agent.id,
        zone=agent.current_zone,
        emission_strength=strength,
        mute_active=agent.mute_active,
        leak_factor=leak_factor,
        ambition=agent.stats.ambition,
        growth_velocity=agent.stats.growth_velocity,
        threat_level=agent.stats.threat_level,
        public_context=public_context
    )

def attempt_passive_decode(reader: Agent, packet: SignalPacket, dist_penalty: float = 0.0) -> Optional[DecodeResult]:
    """
    Reader attempts to decode the signal packet. Returns DecodeResult or None if signal too weak.
    """
    if reader.id == packet.emitter_id:
        return None
    
    # 1. Calculate SNR
    reader_power = reader.whisper_read_skill + reader.tap_focus
    snr = (packet.emission_strength * 2.5) + reader_power - dist_penalty + random.gauss(0, 0.1)
    
    # Thresholds
    tier_1_thresh = 0.4
    tier_2_thresh = 0.8
    tier_3_thresh = 1.2
    
    if snr < tier_1_thresh:
        return None
        
    tier = 1
    if snr > tier_2_thresh: tier = 2
    if snr > tier_3_thresh: tier = 3
    
    # 2. Generate Estimates (Noisy based on SNR)
    noise = max(0.05, 0.5 - (snr * 0.2)) # Higher SNR -> Lower noise
    est_ambition = packet.ambition + random.gauss(0, noise)
    est_growth = packet.growth_velocity + random.gauss(0, noise)
    est_threat = packet.threat_level + random.gauss(0, noise)
    
    confidence = min(1.0, snr / 2.0)
    
    # 3. Determine Topic Label (Tier 2+)
    topic_label = "VAGUE_ACTIVITY"
    detail_summary = "Indistinct signal"
    
    if tier >= 2:
        # Determine dominant trait
        traits = {
            "RESOURCE_EXPANSION": est_growth,
            "AGGRESSIVE_POSTURE": est_threat,
            "ACCESS_SEEKING": est_ambition
        }
        dominant_trait = max(traits, key=traits.get)
        topic_label = dominant_trait
        
        # Refine if values are low
        if traits[dominant_trait] < 0.4:
            topic_label = "OBSERVATION"
            
    # 4. Determine Detail Summary (Tier 3)
    if tier >= 3:
        if topic_label == "ACCESS_SEEKING":
            detail_summary = "Mapping hierarchy for ascent"
        elif topic_label == "AGGRESSIVE_POSTURE":
            detail_summary = "Preparing to challenge status quo"
        elif topic_label == "RESOURCE_EXPANSION":
            detail_summary = "Accumulating leverage/resources"
        elif topic_label == "OBSERVATION":
            detail_summary = "Passive monitoring of flow"
    elif tier == 2:
         detail_summary = f"Detecting {topic_label.lower().replace('_', ' ')}"
         
    # 5. Generate 'Why It Matters' (Archetype Rules)
    why = _generate_implication(reader, topic_label, est_ambition)
    
    zone_rel = "SAME_ZONE"
    if dist_penalty > 0.4: zone_rel = "RADIO/GLOBAL"
    
    return DecodeResult(
        reader_id=reader.id,
        emitter_id=packet.emitter_id,
        zone_relation=zone_rel,
        snr=snr,
        tier_reached=tier,
        est_ambition=est_ambition,
        est_growth=est_growth,
        est_threat=est_threat,
        topic_label=topic_label,
        detail_summary=detail_summary,
        confidence=confidence,
        why_it_matters=why
    )

def _generate_implication(reader: Agent, topic: str, est_ambition: float) -> str:
    arch = reader.archetype
    
    if arch == AgentArchetype.GATEKEEPER:
        if est_ambition > 0.6 or topic == "ACCESS_SEEKING":
            return "Triggers access restriction; preparing soft-block."
        return "Routine monitoring; no threat detected."
        
    elif arch == AgentArchetype.SMEARER:
        if est_ambition > 0.5:
            return "Identifies ambition as vulnerability for rumor insertion."
        return "Signal too weak for effective smear vector."
        
    elif arch == AgentArchetype.WATCHDOG:
        if topic in ["ACCESS_SEEKING", "AGGRESSIVE_POSTURE"]:
            return "Flags hidden power move; logging for report."
        return "Updates background activity log."
        
    elif arch == AgentArchetype.PLAYER_ONE:
        if topic == "AGGRESSIVE_POSTURE":
            return "Threat detected; consider defensive mute."
        return "Noting intent vector."
        
    elif arch == AgentArchetype.NEIGHBOR:
        if est_ambition > 0.7:
            return "Feels envy/unease at rising neighbor."
        return "Comforted by familiar signal."
        
    return "Noting signal presence."
