"""Workshop companion ownership and equipment slots."""

from dataclasses import dataclass, field

MINION_PRICES = (1000, 5000, 10000)
MINION_POSITIONS = ((850, 65), (950, 65), (1050, 65))
GEAR_CATEGORIES = ('drill', 'suit', 'oxygen')


@dataclass
class Minion:
    price: int
    owned: bool = False
    loadout: dict = field(default_factory=dict)

    def equipped_items(self, state):
        available = {(item.image, item.unit_id): item for item in state.inventory_items()}
        return {category: available[token] for category, token in self.loadout.items()
                if token in available}
