import time
import random
import uuid
import asyncio
from . import db
from .models import Agent, AgentArchetype, Zone, AgentStats, Rumor, ZONE_PHYSICS, SignalPacket, EquilibriumReport
from .brain_modal_client import get_brain
from .brain_protocol import BrainContext
from .ui_textual import SimApp
from .mechanics_whisper import generate_signal_packet, attempt_passive_decode
from .mechanics_rumors import create_rumor, process_denial, mutate_rumor
from .mechanics_broadcasts import generate_broadcast
from .mechanics_economy import attempt_earn, attempt_sabotage, check_equilibrium, perform_learning
from .mechanics_shadow import update_signal_noise, perform_masking, evaluate_proposal, generate_side_door_contract

TICK_SECONDS = 2.0 # Slower ticks to allow reading

class SimulationEngine:
    def __init__(self):
        self.tick_count = 1
        self.agents = []
        self.rumors = []
        import os
        use_modal = os.environ.get("USE_MODAL", "false").lower() == "true"
        self.brain = get_brain(use_modal=use_modal)
        self.last_event_id = 0
        self.agent_turn_index = 0 # Track whose turn it is

    def init_world(self):
        db.init_db()
        self.agents = db.load_agents()
        if not self.agents:
            agents = []
            agents.append(Agent(
                id="P1", name="PlayerOne", archetype=AgentArchetype.PLAYER_ONE,
                current_zone=Zone.HOME, 
                stats=AgentStats(credibility=0.8, ambition=0.9, resilience=0.9, growth_velocity=0.8, risk_tolerance=0.6, greed_factor=0.7),
                whisper_read_skill=0.5, mute_skill=0.8, broadcast_level=0.5,
                cash_balance=10.0, learning_rate=0.08
            ))
            agents.append(Agent(
                id="GK1", name="GatekeeperAlpha", archetype=AgentArchetype.GATEKEEPER,
                current_zone=Zone.GOVERNMENT_SPACE, 
                stats=AgentStats(credibility=0.9, access=0.9, ambition=0.2, growth_velocity=0.1, sabotage_propensity=0.3, status_ambition=0.9),
                whisper_read_skill=0.95, mute_skill=0.9, broadcast_level=0.1,
                cash_balance=50.0, learning_rate=0.04
            ))
            agents.append(Agent(
                id="SM1", name="Snake", archetype=AgentArchetype.SMEARER,
                current_zone=Zone.LOW_INCOME_AREA, 
                stats=AgentStats(credibility=0.3, chaos_affinity=0.9, ambition=0.6, sabotage_propensity=0.8),
                whisper_read_skill=0.6, mute_skill=0.4, broadcast_level=0.7,
                cash_balance=5.0, learning_rate=0.1
            ))
            agents.append(Agent(
                id="WD1", name="Watcher", archetype=AgentArchetype.WATCHDOG,
                current_zone=Zone.PUBLIC_MEDIA, 
                stats=AgentStats(credibility=0.7, access=0.6, ambition=0.4),
                whisper_read_skill=0.9, mute_skill=0.5, broadcast_level=0.6,
                cash_balance=20.0
            ))
            agents.append(Agent(
                id="NB1", name="NeighborBob", archetype=AgentArchetype.NEIGHBOR,
                current_zone=Zone.NEIGHBORHOOD, 
                stats=AgentStats(credibility=0.5, ambition=0.3, risk_tolerance=0.2),
                whisper_read_skill=0.3, mute_skill=0.3, broadcast_level=0.4,
                cash_balance=15.0
            ))
            for a in agents:
                db.save_agent(a)
            self.agents = agents
            db.log_event(0, "SYSTEM", "SYSTEM", "Adaptive Game-Theoretic Sim Initialized", "GLOBAL")

    def step(self):
        """
        ATOMIC STEP:
        1. Process ONE agent's turn (Think -> Act).
        2. If that completes a round (all agents acted), run passive physics.
        """
        
        # Select current agent
        agent = self.agents[self.agent_turn_index]
        tick = self.tick_count # Tick increments only after full round
        
        # --- AGENT ACTION PHASE (BLOCKING) ---
        
        # 1. UI Feedback: Explicitly log that we are waiting
        db.log_event(tick, "THOUGHT", agent.id, f"Thinking... [WAITING FOR LLM]", agent.current_zone.value)
        
        # 2. Build Context
        visible = [{"id": a.id, "zone": a.current_zone.value} for a in self.agents if a.current_zone == agent.current_zone and a.id != agent.id]
        if agent.masked_until_tick < tick: agent.masked_until_tick = 0
        
        context = {
            "agent_id": agent.id,
            "current_zone": agent.current_zone.value,
            "cash_balance": agent.cash_balance,
            "stats": agent.stats.__dict__,
            "current_strategy": agent.strategy.__dict__,
            "visible_agents": visible,
            "recent_events": [], 
            "rumors": [{"topic": r.topic} for r in self.rumors],
            "noise_level": ZONE_PHYSICS[agent.current_zone].signal_noise_floor
        }
        
        # 3. BLOCKING CALL to Brain
        try:
            action = self.brain.decide(context)
        except Exception as e:
            db.log_event(tick, "ERROR", agent.id, f"Brain Failure: {str(e)}", agent.current_zone.value)
            # Skip action on fail
            action = {"action_type": "WAIT"}

        # 4. Process Action
        if action.get("reasoning"):
            db.log_event(tick, "THOUGHT", agent.id, f"Reasoning: {action['reasoning']}", agent.current_zone.value)
        
        if action.get("new_strategy"):
            from .models import StrategyFrame
            agent.strategy = StrategyFrame(**action["new_strategy"])
            db.log_event(tick, "STRATEGY", agent.id, f"Strategy Update: {agent.strategy.objective}", agent.current_zone.value)
        
        if action["action_type"] == "MOVE":
            try:
                new_zone = Zone(action["target"])
                agent.current_zone = new_zone
                agent.mute_active = False 
                db.log_event(tick, "MOVE", agent.id, f"Moved to {new_zone.value}", new_zone.value)
            except: pass
        elif action["action_type"] == "ADJUST_BROADCAST":
            val = float(action["parameter"]) if action["parameter"] else 0.5
            agent.broadcast_level = max(0.0, min(1.0, val))
            db.log_event(tick, "SIGNAL", agent.id, f"Broadcast set to {agent.broadcast_level:.2f}", agent.current_zone.value)
        elif action["action_type"] == "ATTEMPT_MUTE":
            agent.mute_active = True
            db.log_event(tick, "ACTION", agent.id, "Attempting signal suppression (Mute)", agent.current_zone.value)
        elif action["action_type"] == "ECONOMIC_ACTION":
            amount, reason = attempt_earn(agent)
            agent.cash_balance += amount
            if amount > 0: perform_learning(agent, "SUCCESSFUL_EARN")
            evt_type = "EARN" if amount >= 0 else "LOSS"
            db.log_event(tick, evt_type, agent.id, f"{reason} ({amount:+.2f})", agent.current_zone.value)
        elif action["action_type"] == "SABOTAGE":
            target_id = action["target"]
            target = next((a for a in self.agents if a.id == target_id), None)
            if target:
                damage, reason = attempt_sabotage(agent, target)
                if damage > 0:
                    target.cash_balance -= damage
                    perform_learning(target, "SABOTAGE_DEFENSE")
                    db.save_agent(target)
                    db.log_event(tick, "SABOTAGE", agent.id, f"{reason} (-{damage:.2f})", agent.current_zone.value)
        elif action["action_type"] == "MASK_CAPACITY":
            reason = perform_masking(agent, tick)
            db.log_event(tick, "ACTION", agent.id, reason, agent.current_zone.value)
        elif action["action_type"] == "PROPOSE_CONTRACT":
            target_id = action["target"]
            target = next((a for a in self.agents if a.id == target_id), None)
            if target and target.archetype == AgentArchetype.GATEKEEPER:
                contract = generate_side_door_contract(agent)
                split = float(action["parameter"]) if action["parameter"] else 0.5
                decision = evaluate_proposal(target, agent, contract, split)
                if decision == "ACCEPT":
                    agent.cash_balance += contract.financial_payout
                    target.stats.influence += contract.reputation_payout * split
                    db.log_event(tick, "EARN", agent.id, f"Contract Accepted via Attribution Arbitrage (Split: {split:.2f})", agent.current_zone.value)
                    db.log_event(tick, "REACTION", target.id, "Gained status from accepted proposal", target.current_zone.value)
                else:
                    db.log_event(tick, "LOSS", agent.id, "Proposal Blocked by Gatekeeper", agent.current_zone.value)
        elif action["action_type"] == "WAIT":
            agent.stress = max(0.0, agent.stress - 0.05)
        db.save_agent(agent)

        # Advance Turn
        self.agent_turn_index += 1
        
        # --- END OF ROUND CHECK ---
        if self.agent_turn_index >= len(self.agents):
            self.agent_turn_index = 0
            self.run_passive_physics(tick)
            self.tick_count += 1

    def run_passive_physics(self, tick):
        """
        Runs once after ALL agents have acted.
        """
        # Physics 1: Broadcasts
        if random.random() < 0.05:
            event = generate_broadcast(tick)
            db.log_event(tick, event.type, event.agent_id, event.description, event.zone, event.metadata)
            
        # Physics 2: Latent Signal Field (Passive Intercepts)
        current_broadcast_context = "None" # Could store from broadcast event
        packets = {a.id: generate_signal_packet(a, current_broadcast_context) for a in self.agents}
        for reader in self.agents:
            intercepts = []
            potential_targets = [p for pid, p in packets.items() if pid != reader.id and (p.zone == reader.current_zone or p.zone == Zone.PUBLIC_MEDIA)]
            for packet in potential_targets:
                last_read = reader.intercept_cooldowns.get(packet.emitter_id, 0)
                if tick - last_read < 8: continue
                dist_penalty = 0.5 if packet.zone == Zone.PUBLIC_MEDIA and reader.current_zone != Zone.PUBLIC_MEDIA else 0.0
                noise_penalty = ZONE_PHYSICS[reader.current_zone].signal_noise_floor
                result = attempt_passive_decode(reader, packet, dist_penalty + noise_penalty)
                if result and result.tier_reached >= 2:
                    intercepts.append(result)
                    reader.intercept_cooldowns[packet.emitter_id] = tick
                    perform_learning(reader, "INTERCEPT_SUCCESS")
            if intercepts:
                if len(intercepts) == 1:
                    r = intercepts[0]
                    desc = f"Intercepts {r.emitter_id} ({r.zone_relation}, conf {r.confidence:.2f}): {r.detail_summary} -> {r.why_it_matters}"
                    db.log_event(tick, "INTERCEPT_SUMMARY", reader.id, desc, reader.current_zone.value, metadata=r.__dict__)
                else:
                    db.log_event(tick, "INTERCEPT_SUMMARY", reader.id, f"Intercepted {len(intercepts)} signals", reader.current_zone.value, metadata={"count": len(intercepts)})

        # Physics 3: Rumors & Equilibrium
        for r in self.rumors:
            if r.active: mutate_rumor(r)
        
        p1 = next(a for a in self.agents if a.id == "P1")
        report = check_equilibrium(p1, self.agents)
        if report:
             factors_str = " | ".join(report.causal_factors)
             db.log_event(tick, "EQUILIBRIUM", "P1", f"{report.type}: {report.reason} Factors: [{factors_str}]", "GLOBAL")
             p1.cash_balance += report.reward_applied
             p1.stats.credibility = min(1.0, p1.stats.credibility + 0.1)
             db.save_agent(p1)
             
        # Physics 4: Zone Updates
        for zone in Zone:
            update_signal_noise(zone, self.agents)

    def get_new_events(self):
        all_events = db.get_recent_events(limit=100)
        new_events = [e for e in all_events if e.id > self.last_event_id]
        if new_events:
            self.last_event_id = max(e.id for e in new_events)
        return new_events

def run():
    engine = SimulationEngine()
    engine.init_world()
    app = SimApp(engine=engine, tick_seconds=TICK_SECONDS)
    app.run()

if __name__ == "__main__":
    run()
