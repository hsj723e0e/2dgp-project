"""Repeatable economy benchmark, not a human playtest.

Uses real crafting, customer, rental, inventory, dispatch and mining APIs. The
script keeps starter exploration gear, buys no materials and uses no cheats.
Walking/menu actions have fixed allowances. Mining targets safe veins; monsters
are omitted and a 12-second combat allowance is charged per trip. This measures
an efficient economy route, not survival difficulty or player decision time.
"""
from collections import Counter
import argparse
import json
from pathlib import Path
import random
import statistics
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from exploration import Expedition, PLANETS, LANDING_POINT
from game_state import GameState, RECIPES, PERSONAL_CORE_COST, PERSONAL_IDS
from orders import RENTAL_DURATIONS
from player import Player


def simulate(seed, strategy='mixed'):
    now = [0.0]
    state = GameState(clock=lambda: now[0], rng=random.Random(seed), starter_equipment=True)
    expedition, player = Expedition(state), Player()
    protected = {item.unit_id for item in state.inventory_items()}
    for item in state.inventory_items():
        expedition.choose_gear(item)
        state.store_equipment(item.image, item.unit_id)
    state.unlock_workbench(0)
    milestones = {}
    trips = 0

    def tick(seconds, surface=False, mining=False):
        while seconds > 0 and not state.session_over:
            dt = min(1, seconds, state.session_remaining)
            now[0] += dt
            state.update_crafting()
            state.update_rentals()
            state.update_minion_dispatches()
            state.update_customers()
            if surface:
                expedition.update_surface(player, dt, mining=mining)
            seconds -= dt

    def tidy():
        for image in state.resource_storage:
            if state.resource_inventory(image)[image]:
                state.store_resource(image)
        needed = dict(state.current_order.requirements) if state.current_order else {}
        for image in state.equipment:
            spare = [u for u in state.available_units(image) if u.identifier not in protected]
            for unit in spare[needed.get(image, 0):]:
                state.store_equipment(image, unit.identifier)

    def gather(resource):
        nonlocal trips
        tidy()
        for image, _ in expedition.loadout.values():
            unit = next(u for u in state.storage_units[image] if u.identifier in protected)
            assert state.withdraw_equipment(image, unit.identifier)[0]
        expedition.destination = PLANETS[4 if resource == 'mat_02' else 0]
        if not expedition.launch()[0]:
            raise AssertionError('Protected starter gear was lost')
        tick(8 + expedition.destination.flight_seconds)
        expedition.update_flight()
        if state.session_over:
            return
        assert expedition.leave_ship(player)[0]
        trips += 1
        expedition.aliens.clear()  # Combat is represented by the time allowance below.
        tick(12, surface=True)
        for node in list(expedition.nodes):
            if node.unstable or not expedition.outside or state.session_over:
                continue
            player.x, player.y = node.x, node.y - 65
            tick(3, surface=True)
            while node.remaining and expedition.outside and not state.session_over:
                tick(.1, surface=True, mining=True)
        player.x, player.y = LANDING_POINT
        tick(4, surface=True)
        expedition.return_to_ship(player)
        for image, identifier in expedition.loadout.values():
            state.store_equipment(image, identifier)
        tidy()
        tick(4)

    def stock(image):
        return [u for u in state.available_units(image) if u.identifier not in protected]

    def rare_owned(image):
        return state.rewards[image] + state.resource_storage[image]

    while not state.session_over:
        tidy()
        if state.job is not None:
            tick(max(1, state.remaining))
            continue
        if not state.minions[0].owned and state.coins >= 1150:
            assert state.buy_minion(0)[0]
            milestones.setdefault('first_minion', round(now[0], 1))
            tick(4)
            continue
        minion = state.minions[0]
        if minion.owned and minion.dispatch is None:
            planet = PLANETS[4] if state.resource_storage['mat_02'] < 20 else PLANETS[0]
            assert state.start_minion_dispatch(0, planet)[0]
            tick(4)
            continue
        if strategy != 'sales':
            image = PERSONAL_IDS[0]
            if (state.personal_equipment[image] is None and image not in state.personal_jobs
                    and rare_owned('item_core') >= PERSONAL_CORE_COST
                    and all(state.equipment[part] > 0 for part in state.personal_recipe(image))):
                assert state.withdraw_resource('item_core', PERSONAL_CORE_COST)[0]
                assert state.craft_personal(image)[0]
                tick(6)
                continue
            if state.personal_equipment[image] is not None:
                milestones.setdefault('first_personal', round(now[0], 1))
            if state.personal_equipment[image] is not None and rare_owned('item_chip'):
                state.withdraw_resource('item_chip')
                while state.enhance_personal(image)[0]:
                    pass
                state.store_resource('item_chip')
        order = state.current_order
        if order is None:
            tick(max(1, state.next_customer_in))
            continue
        missing = None
        for image, quantity in order.requirements:
            stored = [u for u in state.storage_units[image] if u.identifier not in protected]
            for unit in stored[:max(0, quantity-len(stock(image)))]:
                assert state.withdraw_equipment(image, unit.identifier)[0]
            if len(stock(image)) < quantity:
                missing = image
                break
        if missing:
            recipe = RECIPES[missing]
            shortage = next((image for image, count in recipe.ingredients.items()
                             if state.resource_storage[image] + state.materials[image] < count), None)
            if shortage:
                gather(shortage)
                continue
            for image, count in recipe.ingredients.items():
                assert state.withdraw_resource(image, count)[0]
            assert state.start_craft(missing)[0]
            tick(6)
            continue
        selected = tuple(unit.identifier for image, count in order.requirements
                         for unit in stock(image)[:count])
        chips, cores = rare_owned('item_chip'), rare_owned('item_core')
        loan = False
        if strategy != 'sales' and state.coins >= 150 and (strategy == 'rentals' or minion.owned):
            loan = (order.customer == 'npc_expert' and cores < PERSONAL_CORE_COST
                    and state.personal_equipment[PERSONAL_IDS[0]] is None)
            loan |= order.customer == 'npc_novice' and chips < (12 if strategy == 'rentals' else 5)
        loan = loan and now[0] + RENTAL_DURATIONS[order.customer] < state.session_end_at
        if loan:
            assert state.start_rental(order.identifier, selected)[0]
        else:
            assert state.sell_order(order.identifier, selected)[0]
            milestones.setdefault('first_sale', round(now[0], 1))
        tick(6)
    result = state.finish_session()
    return dict(seed=seed, strategy=strategy, **milestones, coins=result.coins,
                sold=result.sold_orders, rentals=result.rental_successes,
                lost=result.rental_losses, crafted=result.collected_equipment,
                mining_trips=trips, personal_level=state.personal_equipment[PERSONAL_IDS[0]],
                chips=rare_owned('item_chip'), cores=rare_owned('item_core'))


def benchmark(seeds):
    report = {}
    for strategy in ('sales', 'mixed', 'rentals'):
        runs = [simulate(seed, strategy) for seed in range(seeds)]
        summary = {}
        for metric in ('first_sale', 'first_minion', 'first_personal', 'coins', 'sold', 'rentals',
                       'lost', 'crafted', 'mining_trips', 'personal_level', 'chips', 'cores'):
            values = [r[metric] for r in runs if r.get(metric) is not None]
            summary[metric] = dict(reached=len(values), median=round(statistics.median(values), 1),
                                   minimum=min(values), maximum=max(values)) if values else None
        report[strategy] = summary
    return dict(seeds=seeds, assumptions=__doc__.strip(), results=report)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--seeds', type=int, default=50)
    args = parser.parse_args()
    if args.seeds < 1:
        parser.error('--seeds must be positive')
    print(json.dumps(benchmark(args.seeds), ensure_ascii=False, indent=2))
