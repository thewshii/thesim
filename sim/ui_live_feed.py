from rich.layout import Layout
from rich.panel import Panel
from rich.table import Table
from rich.live import Live
from rich.console import Console
from rich.text import Text
from rich import box
from .models import Agent, Zone, SimulationEvent, Rumor

def make_layout() -> Layout:
    layout = Layout()
    layout.split_column(
        Layout(name="header", size=4),
        Layout(name="body")
    )
    layout["body"].split_row(
        Layout(name="feed", ratio=2),
        Layout(name="sidebar", ratio=1)
    )
    layout["sidebar"].split_column(
        Layout(name="zones", ratio=1),
        Layout(name="strategy_panel", ratio=1), # Changed from rumors to strategy
        Layout(name="rumors", ratio=1)
    )
    return layout

def render_strategy(p1: Agent) -> Panel:
    s = p1.strategy
    table = Table(box=None, show_header=False)
    table.add_row("[bold cyan]Objective:[/]", s.objective)
    table.add_row("[bold red]Blockers:[/]", ", ".join(s.blockers) if s.blockers else "None")
    table.add_row("[bold green]Next Step:[/]", s.next_steps)
    table.add_row("[bold yellow]Avoiding:[/]", s.avoiding)
    return Panel(table, title="P1 Strategy Frame", border_style="cyan")

def render_header(tick: int, p1: Agent) -> Panel:
    status = f"[bold green]P1[/] in {p1.current_zone.value}"
    stats = f"Cash: [bold green]${p1.cash_balance:.2f}[/] | Stress: {p1.stress:.2f} | Broadcast: {p1.broadcast_level:.2f} | Muted: {p1.mute_active}"
    intent = f"[bold yellow]Latent Intent:[/] Ambition {p1.stats.ambition:.2f} | Growth {p1.stats.growth_velocity:.2f} | Threat {p1.stats.threat_level:.2f}"
    
    content = f"TICK: {tick} | {status} | {stats}\n{intent}"
    return Panel(content, title="Simulation Control", style="white on blue")

def render_feed(events: list[SimulationEvent]) -> Panel:
    table = Table(box=None, show_header=False, expand=True)
    table.add_column("Tick", width=6, style="dim")
    table.add_column("Event")
    
    for e in events[-18:]: # Show last 18
        color = "white"
        if e.type == "INTERCEPT_SUMMARY": color = "magenta"
        elif e.type == "REACTION": color = "bold red"
        elif e.type == "SIGNAL": color = "yellow"
        elif e.type == "MOVE": color = "cyan"
        elif e.type == "BROADCAST": color = "green"
        elif e.type == "ACTION": color = "blue"
        elif e.type == "EARN": color = "green"
        elif e.type == "LOSS": color = "red"
        elif e.type == "SABOTAGE": color = "bold red"
        elif e.type == "EQUILIBRIUM": color = "bold yellow"
        elif e.type == "STRATEGY": color = "italic white"
        elif e.type == "THOUGHT": color = "dim white"
        
        table.add_row(str(e.tick), f"[{color}]{e.agent_id}: {e.description}[/]")
        
    return Panel(table, title="Live Feed (Latent Field)", border_style="blue")

def render_zones(agents: list[Agent]) -> Panel:
    # Group agents by zone
    zones = {z: [] for z in Zone}
    for a in agents:
        zones[a.current_zone].append(a.archetype.value)
        
    table = Table(box=box.SIMPLE, show_header=True)
    table.add_column("Zone")
    table.add_column("Occupants")
    
    for z, occupants in zones.items():
        occ_str = ", ".join(occupants) if occupants else "-"
        style = "bold white" if z == Zone.HOME else "dim"
        table.add_row(z.value, occ_str, style=style)
        
    return Panel(table, title="Zone Map", border_style="green")

def render_rumors(rumors: list[Rumor]) -> Panel:
    table = Table(box=box.SIMPLE)
    table.add_column("Topic")
    table.add_column("Spread")
    
    for r in rumors:
        if r.active:
            table.add_row(r.topic, f"{r.spread_rate:.2f}")
            
    return Panel(table, title="Active Rumors", border_style="red")