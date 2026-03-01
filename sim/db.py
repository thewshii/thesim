import sqlite3
import json
from typing import List, Optional
from .models import Agent, AgentArchetype, Zone, AgentStats, Rumor, SimulationEvent, StrategyFrame

DB_PATH = "sim.db"

def get_connection():
    return sqlite3.connect(DB_PATH)

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS agents (
        id TEXT PRIMARY KEY,
        name TEXT,
        archetype TEXT,
        zone TEXT,
        stats_json TEXT,
        state_json TEXT
    )
    ''')
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tick INTEGER,
        type TEXT,
        agent_id TEXT,
        description TEXT,
        zone TEXT,
        metadata_json TEXT,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS rumors (
        id TEXT PRIMARY KEY,
        topic TEXT,
        content TEXT,
        originator_id TEXT,
        spread_rate REAL,
        stickiness REAL,
        denial_penalty REAL,
        active INTEGER,
        mutations INTEGER
    )
    ''')
    
    conn.commit()
    conn.close()

def save_agent(agent: Agent):
    conn = get_connection()
    cursor = conn.cursor()
    
    stats_data = agent.stats.__dict__
    state_data = {
        "whisper_read_skill": agent.whisper_read_skill,
        "tap_focus": agent.tap_focus,
        "patience": agent.patience,
        "broadcast_level": agent.broadcast_level,
        "mute_active": agent.mute_active,
        "mute_skill": agent.mute_skill,
        "stress": agent.stress,
        "intercept_cooldowns": agent.intercept_cooldowns,
        "memory": agent.memory,
        "cash_balance": agent.cash_balance,
        "learning_rate": agent.learning_rate,
        "experience": agent.experience,
        "strategy": agent.strategy.__dict__,
        "masked_until_tick": agent.masked_until_tick, # Added
        "visible_wealth_delta": agent.visible_wealth_delta, # Added
        "wealth_history": agent.wealth_history # Added
    }
    
    cursor.execute('''
    INSERT OR REPLACE INTO agents (id, name, archetype, zone, stats_json, state_json)
    VALUES (?, ?, ?, ?, ?, ?)
    ''', (
        agent.id,
        agent.name,
        agent.archetype.value,
        agent.current_zone.value,
        json.dumps(stats_data),
        json.dumps(state_data)
    ))
    
    conn.commit()
    conn.close()

def load_agents() -> List[Agent]:
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM agents')
    rows = cursor.fetchall()
    
    agents = []
    for row in rows:
        stats_dict = json.loads(row[4])
        state_dict = json.loads(row[5])
        
        stats = AgentStats(**stats_dict)
        
        strategy_data = state_dict.get("strategy", {})
        strategy = StrategyFrame(**strategy_data) if strategy_data else StrategyFrame()

        agent = Agent(
            id=row[0],
            name=row[1],
            archetype=AgentArchetype(row[2]),
            current_zone=Zone(row[3]),
            stats=stats,
            whisper_read_skill=state_dict.get("whisper_read_skill", 0.1),
            tap_focus=state_dict.get("tap_focus", 0.0),
            patience=state_dict.get("patience", 0.5),
            broadcast_level=state_dict.get("broadcast_level", 0.5),
            mute_active=state_dict.get("mute_active", False),
            mute_skill=state_dict.get("mute_skill", 0.1),
            stress=state_dict.get("stress", 0.0),
            intercept_cooldowns=state_dict.get("intercept_cooldowns", {}),
            memory=state_dict.get("memory", {}),
            cash_balance=state_dict.get("cash_balance", 0.0),
            learning_rate=state_dict.get("learning_rate", 0.05),
            experience=state_dict.get("experience", 0),
            strategy=strategy,
            masked_until_tick=state_dict.get("masked_until_tick", 0), # Added
            visible_wealth_delta=state_dict.get("visible_wealth_delta", 0.0), # Added
            wealth_history=state_dict.get("wealth_history", []) # Added
        )
        agents.append(agent)
    
    conn.close()
    return agents

def log_event(tick: int, event_type: str, agent_id: str, description: str, zone: str, metadata: dict = None):
    conn = get_connection()
    cursor = conn.cursor()
    
    if metadata is None:
        metadata = {}
        
    cursor.execute('''
    INSERT INTO events (tick, type, agent_id, description, zone, metadata_json)
    VALUES (?, ?, ?, ?, ?, ?)
    ''', (tick, event_type, agent_id, description, zone, json.dumps(metadata)))
    
    conn.commit()
    conn.close()

def get_recent_events(limit: int = 50) -> List[SimulationEvent]:
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM events ORDER BY id DESC LIMIT ?', (limit,))
    rows = cursor.fetchall()
    
    events = []
    for row in rows:
        events.append(SimulationEvent(
            id=row[0],
            tick=row[1],
            type=row[2],
            agent_id=row[3],
            description=row[4],
            zone=row[5],
            metadata=json.loads(row[6])
        ))
    
    conn.close()
    return events[::-1]