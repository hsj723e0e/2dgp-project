import ast
import unittest
from math import ceil
from pathlib import Path
from unittest.mock import Mock
from gear_balance import gear_stat, MAX_ENHANCEMENT, UPGRADE_COINS, PLANET_OXYGEN, RECOMMENDED
from game_state import GameState, EquipmentUnit, basic_upgrade_cost
from exploration import Expedition, PLANETS
from player import Player
from biomes import BIOMES
from enemy_vfx import draw_enemy_vfx


def gear_image(category,tier):
    return f"eq_{category}_"+{1:'01',2:'02',3:'advanced',4:'03'}[tier]


def prepare(key,tier,level):
    state=GameState(clock=lambda:0)
    for category in ('drill','suit','oxygen'):
        image=gear_image(category,tier)
        if tier==4: state.personal_equipment[image]=level
        else:
            state.add_equipment(image,1)
            state.available_units(image)[0].level=level
    exp=Expedition(state)
    for item in state.inventory_items(): exp.choose_gear(item)
    exp.destination=exp.planet=next(p for p in PLANETS if p.image==key)
    player=Player()
    assert exp.leave_ship(player)[0]
    return state,exp,player


class GearBalanceTests(unittest.TestCase):
    def test_every_category_tier_plus_three_equals_next_tier_and_plus_four_is_better(self):
        for category in ('drill','suit','oxygen'):
            for tier in range(1,4):
                for stat in ('drill','armor','oxygen','drain'):
                    image=gear_image(category,tier)
                    following=gear_image(category,tier+1)
                    self.assertAlmostEqual(gear_stat(image,3,stat),gear_stat(following,0,stat))
                    if stat in ('armor','drain'):
                        self.assertLess(gear_stat(image,4,stat),gear_stat(following,0,stat))
                    else: self.assertGreater(gear_stat(image,4,stat),gear_stat(following,0,stat))

    def test_runtime_equivalence_including_oxygen_consumption(self):
        for tier in range(1,4):
            _,left,_=prepare('sun',tier,3)
            _,right,_=prepare('sun',tier+1,0)
            self.assertEqual((left.drill_power,left.armor,left.max_oxygen,left.oxygen_drain),
                             (right.drill_power,right.armor,right.max_oxygen,right.oxygen_drain))

    def test_base_oxygen_capacities_and_increasing_planet_consumption(self):
        self.assertEqual([gear_stat(gear_image('oxygen',tier),0,'oxygen') for tier in range(1,5)], [100,125,150,200])
        keys=('earth','venus','mercury','jupiter','saturn','uranus','neptune','sun')
        self.assertEqual([PLANET_OXYGEN[k] for k in keys], sorted(PLANET_OXYGEN[k] for k in keys))
        for tier in range(1,4):
            self.assertLess(gear_stat(gear_image('oxygen',tier+1),0,'drain'),gear_stat(gear_image('oxygen',tier),0,'drain'))

    def test_upgrade_limit_and_exact_coin_totals(self):
        self.assertEqual(MAX_ENHANCEMENT,5)
        state=GameState();state.coins=10000;state.add_equipment('eq_drill_01',1)
        unit=state.available_units('eq_drill_01')[0]
        for _ in range(12): state.enhance_basic(unit.equipment,unit.identifier)
        self.assertEqual(unit.level,5)
        self.assertEqual(state.coins,10000-sum(UPGRADE_COINS[1]))
        state.personal_equipment['eq_drill_03']=0;state.rewards['item_chip']=999
        for _ in range(12): state.enhance_personal('eq_drill_03')
        self.assertEqual(state.personal_equipment['eq_drill_03'],5)
        self.assertEqual(state.rewards['item_chip'],969)

    def test_recommended_gear_kills_each_enemy_in_three_or_four_hits_and_survives_several(self):
        for key,(tier,level) in RECOMMENDED.items():
            _,exp,player=prepare(key,tier,level)
            profile=BIOMES[key]
            damage=10 if key=='earth' else 30 if key=='sun' else 13+profile.tier*4
            self.assertIn(ceil(exp.aliens[0].health/(25*exp.drill_power)),(3,4))
            self.assertGreaterEqual(100/(damage*exp.armor),6)
            self.assertGreater(exp.max_oxygen/exp.oxygen_drain,85)

    def test_solar_recommended_drill_kills_a_monster_in_three_actual_swings(self):
        _,exp,player=prepare('sun',4,3)
        alien=exp.aliens[0];exp.aliens=[alien]
        player.x,player.y=700,300;alien.x,alien.y=770,300
        for _ in range(3):
            self.assertTrue(exp.attack(player))
            exp.update_surface(player,.45)
        self.assertLessEqual(alien.health,0)
        self.assertGreater(exp.health,80)

    def test_minion_dispatch_also_preserves_tier_equivalence(self):
        def dispatch(tier,level):
            state,exp,player=prepare('earth',tier,level)
            state.minions[0].owned=True
            for item in tuple(state.inventory_items()):
                self.assertTrue(state.equip_minion(0,item)[0])
            self.assertTrue(state.start_minion_dispatch(0,PLANETS[2])[0])
            mission=state.minions[0].dispatch
            return mission.gather_seconds,mission.quantity
        for tier in range(1,4):
            left,right=dispatch(tier,3),dispatch(tier+1,0)
            self.assertEqual(left,right)
            self.assertLess(dispatch(tier,4)[0],right[0])

    def test_enemy_visuals_use_sprite_effects_and_not_primitive_range_calls(self):
        import enemy_vfx
        tree=ast.parse(Path(enemy_vfx.__file__).read_text(encoding='utf-8'))
        calls={getattr(node.func,'attr',getattr(node.func,'id','')) for node in ast.walk(tree) if isinstance(node,ast.Call)}
        self.assertFalse(calls & {'ring','SDL_RenderDrawLine','SDL_RenderDrawRect','SDL_RenderFillRect'})


if __name__=='__main__': unittest.main()
