from dataclasses import dataclass, field
from .config import Config, Cell, Access


@dataclass(frozen=True)
class Placement:
    cell: Cell
    name: str
    x: int
    y: int
    nx: int = 1
    ny: int = 1
    dx: int = 0
    dy: int = 0
    ix: int = 0
    iy: int = 0
    array: bool = False

    def access(self, port):
        a = self.cell.access[port]
        x1, y1, x2, y2 = a.rect
        return Access(a.layer, (x1+self.x, y1+self.y, x2+self.x, y2+self.y))


@dataclass(frozen=True)
class Port:
    name: str
    width: int
    direction: str
    use: str = "signal"
    bus_type: str = ""
    capacitance_pf: float | None = None  # total load per pin / bus bit


@dataclass
class Macro:
    config: Config
    bbox: tuple
    ports: list[Port]
    placements: list[Placement] = field(default_factory=list)
    shapes: list[Access] = field(default_factory=list)
    pins: dict = field(default_factory=dict)

    def label(self, net, access):
        self.pins.setdefault(net, []).append(access)

    def port_bits(self):
        for port in self.ports:
            for i in range(port.width):
                yield port, f"{port.name}[{i}]" if port.bus_type else port.name
