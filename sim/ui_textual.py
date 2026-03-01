from textual.app import App, ComposeResult
from textual.widgets import Header, Footer, Static, RichLog
from textual.containers import Container, Horizontal, Vertical
import asyncio
from rich.panel import Panel
from rich.table import Table
from rich import box
from .models import Agent, Zone, SimulationEvent, Rumor

class SimApp(App):
    CSS = """
    Screen {
        layout: vertical;
    }

    #main-container {
        height: 1fr;
        layout: horizontal;
    }

    #sidebar {
        width: 35%;
        height: 100%;
        border-left: solid blue;
    }

    #feed-container {
        width: 65%;
        height: 100%;
    }

    .panel-box {
        height: 1fr;
        border: solid green;
        margin: 1;
    }

    #header-panel {
        height: 6;
        border: solid blue;
        background: $primary-darken-1;
    }
    """

    def __init__(self, engine, tick_seconds=1.5, **kwargs):
        super().__init__(**kwargs)
        self.engine = engine
        self.tick_seconds = tick_seconds
        self.tick = 0
        self.p1 = None
        self.agents = []
        self.rumors = []

    def compose(self) -> ComposeResult:
        yield Header()
        yield Static(id="header-panel")
        with Container(id="main-container"):
            with Vertical(id="feed-container"):
                yield RichLog(id="feed-log", wrap=True, highlight=True, markup=True)
            with Vertical(id="sidebar"):
                yield Static(id="zones-panel", classes="panel-box")
                yield Static(id="strategy-panel", classes="panel-box")
                yield Static(id="rumors-panel", classes="panel-box")
        yield Footer()

    async def on_mount(self) -> None:
        self.run_worker(self.sim_loop(), thread=True)

    async def sim_loop(self):
        while True:
            self.engine.step()
            p1 = next(a for a in self.engine.agents if a.id == "P1")
            new_evts = self.engine.get_new_events()
            self.call_from_thread(self.update_ui, self.engine.tick_count, p1, self.engine.agents, self.engine.rumors, new_evts)
            await asyncio.sleep(self.tick_seconds)

    def update_ui(self, tick, p1, agents, rumors, new_events):
        self.tick = tick
        self.p1 = p1
        self.agents = agents
        self.rumors = rumors

        # Update Header
        header_panel = self.query_one("#header-panel", Static)
        header_panel.update(self.render_header())

        # Update Feed
        feed_log = self.query_one("#feed-log", RichLog)
        for e in new_events:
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
            
            feed_log.write(f"[{e.tick:03}] [{color}]{e.agent_id}: {e.description}[/]")

        # Update Sidebar
        self.query_one("#zones-panel", Static).update(self.render_zones())
        self.query_one("#strategy-panel", Static).update(self.render_strategy())
        self.query_one("#rumors-panel", Static).update(self.render_rumors())

    def render_header(self) -> Panel:
        if not self.p1: return Panel("Initializing...")
        p1 = self.p1
        status = f"[bold green]P1[/] in {p1.current_zone.value}"
        stats = f"Cash: [bold green]${p1.cash_balance:.2f}[/] | Stress: {p1.stress:.2f} | Broadcast: {p1.broadcast_level:.2f} | Muted: {p1.mute_active}"
        intent = f"[bold yellow]Latent Intent:[/] Ambition {p1.stats.ambition:.2f} | Growth {p1.stats.growth_velocity:.2f} | Threat {p1.stats.threat_level:.2f}"
        
        content = f"TICK: {self.tick} | {status} | {stats}\n{intent}"
        return Panel(content, title="Simulation Control", style="white on blue")

    def render_strategy(self) -> Panel:
        if not self.p1: return Panel("...")
        s = self.p1.strategy
        table = Table(box=None, show_header=False)
        table.add_row("[bold cyan]Objective:[/]", s.objective)
        table.add_row("[bold red]Blockers:[/]", ", ".join(s.blockers) if s.blockers else "None")
        table.add_row("[bold green]Next Step:[/]", s.next_steps)
        table.add_row("[bold yellow]Avoiding:[/]", s.avoiding)
        return Panel(table, title="P1 Strategy Frame", border_style="cyan")

    def render_zones(self) -> Panel:
        # Group agents by zone
        zones = {z: [] for z in Zone}
        for a in self.agents:
            zones[a.current_zone].append(a.archetype.value)
            
        table = Table(box=box.SIMPLE, show_header=True)
        table.add_column("Zone")
        table.add_column("Occupants")
        
        for z, occupants in zones.items():
            occ_str = ", ".join(occupants) if occupants else "-"
            style = "bold white" if z == Zone.HOME else "dim"
            table.add_row(z.value, occ_str, style=style)
            
        return Panel(table, title="Zone Map", border_style="green")

    def render_rumors(self) -> Panel:
        table = Table(box=box.SIMPLE)
        table.add_column("Topic")
        table.add_column("Spread")
        
        for r in self.rumors:
            if r.active:
                table.add_row(r.topic, f"{r.spread_rate:.2f}")
                
        return Panel(table, title="Active Rumors", border_style="red")