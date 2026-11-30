import unittest
from math import hypot
from exploration import Expedition, PLANETS, Alien
from biomes import BIOMES, LAYOUTS, mining_factor, step_enemies, Strike, Missile
from game_state import GameState
from player import Player


class BiomeTests(unittest.TestCase):
    def setUp(self):
        self.now=0
        self.state=GameState(clock=lambda:self.now,starter_equipment=True)
        self.exp=Expedition(self.state)
        self.player=Player()
        for item in self.state.inventory_items(): self.exp.choose_gear(item)

    def land(self,key):
        self.exp.outside=False
        self.exp.destination=next(p for p in PLANETS if p.image==key)
        self.exp.launch()
        self.now+=self.exp.destination.flight_seconds
        self.exp.update_flight()
        self.assertTrue(self.exp.leave_ship(self.player)[0])
        return self.exp.nodes[0]

    def test_profiles_increase_in_requested_order_and_spawn_unique_species_layouts(self):
        keys=('earth','venus','mercury','jupiter','saturn','uranus','neptune','sun')
        self.assertEqual([BIOMES[k].hardness for k in keys],sorted(BIOMES[k].hardness for k in keys))
        self.assertEqual([BIOMES[k].count for k in keys],sorted(BIOMES[k].count for k in keys))
        self.assertEqual(BIOMES['venus'].tier,BIOMES['mars'].tier)
        self.assertEqual(len(set(LAYOUTS.values())),9)
        self.assertEqual(len({b.attack for b in BIOMES.values()}),9)
        self.assertEqual(len({b.mode for b in BIOMES.values()}),9)
        for key,profile in BIOMES.items():
            self.land(key)
            self.assertEqual(len(self.exp.aliens),profile.count)
            self.assertTrue(all(a.species==key and a.health==a.max_health==60+profile.tier*40 for a in self.exp.aliens))
            self.assertEqual(tuple((n.x,n.y) for n in self.exp.nodes),LAYOUTS[key])
            self.assertTrue(all(hypot(a.x-n.x,a.y-n.y)>85 for a in self.exp.aliens for n in self.exp.nodes))
            self.assertTrue(all(hypot(n.x-285,n.y-320)>95 for n in self.exp.nodes))

    def test_acid_reduces_rate_and_rest_recovers_heat(self):
        node=self.land('venus');self.exp.aliens=[]
        before=mining_factor(self.exp,node,self.player,.1)
        after=mining_factor(self.exp,node,self.player,4)
        self.assertLess(after,before)
        self.exp.update_surface(self.player,2)
        self.assertLess(node.heat,.2)

    def test_weak_side_and_overheating_change_effective_rate(self):
        node=self.land('mars')
        self.player.x=node.x+node.weak_side*60
        good=mining_factor(self.exp,node,self.player,.1)
        self.player.x=node.x-node.weak_side*60
        self.assertLess(mining_factor(self.exp,node,self.player,.1),good)
        for key in ('mercury','sun'):
            node=self.land(key); node.heat=4
            self.assertEqual(mining_factor(self.exp,node,self.player,.1),0)
            self.exp.aliens=[]
            self.exp.update_surface(self.player,2.2)
            self.assertGreater(mining_factor(self.exp,node,self.player,.1),0)

    def test_periodic_mining_windows_and_ice_shell(self):
        for key in ('jupiter','saturn'):
            node=self.land(key)
            self.exp.surface_time=0
            self.assertEqual(mining_factor(self.exp,node,self.player,.1),0)
            self.exp.surface_time=3
            self.assertEqual(mining_factor(self.exp,node,self.player,.1),1)
        node=self.land('uranus')
        self.assertEqual(mining_factor(self.exp,node,self.player,.1),0)
        self.exp.drill_power=30
        mining_factor(self.exp,node,self.player,.1)
        self.assertEqual(node.shell,0)
        self.assertEqual(mining_factor(self.exp,node,self.player,.1),1)

    def test_pressure_requires_release_and_awards_exactly_once(self):
        node=self.land('neptune');self.exp.aliens=[]
        self.player.x,self.player.y=node.x,node.y-65
        self.exp.update_surface(self.player,7,mining=True)
        self.assertEqual(node.remaining,5)
        self.assertEqual(node.progress,self.exp.mining_seconds)
        self.exp.update_surface(self.player,.1,mining=False)
        self.assertEqual(node.remaining,4)
        self.exp.update_surface(self.player,.5,mining=False)
        self.assertEqual(node.remaining,4)

    def test_all_enemy_attacks_wind_up_then_emit_different_damage_shapes(self):
        for key in BIOMES:
            if key=='earth': continue
            self.land(key)
            alien=self.exp.aliens[0];self.exp.aliens=[alien]
            self.player.x,self.player.y=alien.x-50,alien.y
            step_enemies(self.exp,self.player,.01)
            self.assertIsNotNone(alien.attack_started_at)
            self.assertEqual(self.exp.health,100)
            self.exp.surface_time=alien.attack_started_at+alien.windup+.01
            step_enemies(self.exp,self.player,.01)
            self.assertEqual(len(self.exp.missiles)+len(self.exp.strikes),1)
            attack=(self.exp.missiles+self.exp.strikes)[0]
            self.assertEqual(attack.kind,BIOMES[key].attack)
            step_enemies(self.exp,self.player,.01)
            self.assertEqual(len(self.exp.missiles)+len(self.exp.strikes),1)

    def test_telegraphed_areas_can_be_dodged_and_damage_only_once(self):
        self.land('sun');self.exp.aliens=[]
        self.player.x,self.player.y=500,300
        self.exp.strikes=[Strike(500,300,100,20,1,'nova',(500,300))]
        self.exp.surface_time=.9;step_enemies(self.exp,self.player,.01)
        self.assertEqual(self.exp.health,100)
        self.exp.surface_time=1;step_enemies(self.exp,self.player,.01)
        self.assertEqual(self.exp.health,80)
        step_enemies(self.exp,self.player,.01)
        self.assertEqual(self.exp.health,80)
        self.exp.strikes=[Strike(500,300,100,20,2,'slam',(500,300))]
        self.player.x=700;self.exp.surface_time=2
        step_enemies(self.exp,self.player,.01)
        self.assertEqual(self.exp.health,80)

    def test_homing_projectile_turns_and_expires(self):
        self.land('neptune');self.exp.aliens=[]
        self.player.x,self.player.y=500,400
        shot=Missile(500,200,100,0,20,1,'homing');self.exp.missiles=[shot]
        step_enemies(self.exp,self.player,.1)
        self.assertGreater(shot.vy,0)
        self.exp.surface_time=2
        step_enemies(self.exp,self.player,.1)
        self.assertFalse(self.exp.missiles)

    def test_new_animation_frames_and_cracked_ore_rectangles_fit_their_images(self):
        import json, struct
        from pathlib import Path
        assets=Path(__file__).resolve().parents[1]/'asset'
        for name,count in (('monsters_inner',24),('monsters_middle',24),('monsters_outer',24),('explore_ore_cracked',15)):
            width,height=struct.unpack('>II',(assets/(name+'.png')).read_bytes()[16:24])
            frames=json.loads((assets/(name+'.json')).read_text(encoding='utf-8'))['frames']
            self.assertEqual(len(frames),count)
            for entry in frames:
                rect=entry['frame']
                self.assertGreater(rect['w'],0)
                self.assertGreater(rect['h'],0)
                self.assertGreaterEqual(rect['x'],0)
                self.assertGreaterEqual(rect['y'],0)
                self.assertLessEqual(rect['x']+rect['w'],width)
                self.assertLessEqual(rect['y']+rect['h'],height)


if __name__=='__main__': unittest.main()
