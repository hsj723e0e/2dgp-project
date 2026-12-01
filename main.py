"""Run the space workshop with: python main.py."""

import ctypes
import os
from pathlib import Path
from math import ceil, sin, tau
from time import perf_counter

from pico2d import pico2d as p2
import sdl2

from soundscape import Soundscape, STATION_CUES, play_cue
from number_sprites import NumberSprites, is_asset_number
from surface_assets import SpriteAtlas
from minion_panel import MinionPanel
from minion_view import MinionView
from order_board_view import OrderBoardView
from inventory_panel import InventoryPanel, MaterialStoragePanel, StoragePanel
from workbench_panel import WorkbenchPanel
from customer_board import CustomerBoard
from customer_effects import CustomerEffectsView
from airlock import Airlock, DOOR_BOUNDS, contains as door_contains
from enhancement_panel import EnhancementPanel
from session_results import SessionResults
from tutorial import WorkshopTutorial
from game_state import GameState, RECIPES, SESSION_DURATION
from player import Player
from exploration import Expedition, PLANETS, SURFACE_ROOM
from exploration_panel import FlightPanel, SurfaceView, NAV_BUTTON, contains
from ui import CATEGORY_ICON_ASSETS, CONTROL_BAR, CREAM, CYAN, GOLD, INK, MUTED, RED, fill_rect, load_grayscale_image
from workshop import (
    EQUIPMENT, HEIGHT, OBSTACLES, ORDER_SIGN_POSITION, ORDER_SIGN_SIZE, ORDER_BOARD_POSITIONS,
    STATIONS, WALKABLE_ROOM, WIDTH, nearest_station,
)


STATION_OPEN_SECONDS = 0.5
STATION_SLIDE_DISTANCE = 180
STATION_SLIDE_DIRECTIONS = {
    "작업대": (0, -1),
    "재료 보관대": (-1, 0),
    "장비 진열대": (1, 0),
    "강화 장치": (0, 1),
}

ASSETS = Path(__file__).resolve().parent / "asset"


def load_fonts(sizes=(15, 18, 22, 26, 30), preferred_paths=(), use_bold=True):
    configured = os.environ.get("SPACE_WORKSHOP_FONT")
    candidates = [
        *preferred_paths,
        Path(configured) if configured else Path("font.ttf"),
        Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / "malgun.ttf",
        Path("/usr/share/fonts/truetype/nanum/NanumGothic.ttf"),
        Path("/System/Library/Fonts/AppleSDGothicNeo.ttc"),
    ]
    font_path = next((path for path in candidates if path.is_file()), None)
    if font_path is None:
        raise FileNotFoundError(
            "Set SPACE_WORKSHOP_FONT to the path of a Korean-capable TTF font."
        )
    bold_path = font_path.with_name(font_path.stem + "bd" + font_path.suffix)
    if not bold_path.is_file():
        bold_path = font_path
    return {
        size: p2.load_font(str(bold_path if use_bold and size >= 18 else font_path), size)
        for size in sizes
    }


class Game:
    tutorial = None
    return_to_menu = False

    def __init__(self):
        sdl2.SDL_SetWindowTitle(p2.window, "나만의 우주공방".encode("utf-8"))
        sdl2.SDL_SetHint(b"SDL_RENDER_SCALE_QUALITY", b"0")
        sdl2.SDL_SetRenderDrawBlendMode(p2.renderer, sdl2.SDL_BLENDMODE_BLEND)
        self.audio = Soundscape(ASSETS / "audio")
        self.background = p2.load_image(str(ASSETS / "bg_workshop_room.png"))
        self.order_sign = p2.load_image(str(ASSETS / "order_sign.png"))
        self.exploration_images = {planet.image: p2.load_image(str(ASSETS / f"bg_planet_{planet.image}.png"))
                                   for planet in PLANETS}
        self.exploration_images.update({name: p2.load_image(str(ASSETS / f"explore_{name}.png"))
                                        for name in ("ship", "deposit", "alien")})
        self.ore_sprites = SpriteAtlas(ASSETS / 'explore_ore_stages')
        self.alien_sprites = SpriteAtlas(ASSETS / 'explore_alien_actions')
        self.monster_sprites = {name: SpriteAtlas(ASSETS / ('monsters_'+name)) for name in ('inner','middle','outer')}
        self.cracked_ores = SpriteAtlas(ASSETS / 'explore_ore_cracked')
        self.surface_effects = {name: SpriteAtlas(ASSETS / 'pixelfx' / name)
                                for name in ('geyser', 'poison-cloud', 'claw-swipe',
                                             'hit-spark', 'dirt-explosion', 'small-explosion', 'charge-up','lightning-strike',
                                             'plasma-ball','spirit-flame','fire-breath','ice-crystal','ice-spikes',
                                             'ground-slam','spin-slash','flame-pillar')}
        self.enhancement_hammer = p2.load_image(str(ASSETS / 'ui_enhancement_hammer.png'))
        self.enhancement_effects = {name: SpriteAtlas(ASSETS / 'pixelfx' / name)
                                    for name in ('hammer-smash', 'level-up')}
        self.mining_meters = {kind: p2.load_image(str(ASSETS / f"ui_mining_{kind}.png"))
                              for kind in ("health", "oxygen")}
        self.drill_sound = p2.load_wav(str(ASSETS / "explore_drill.wav")) if p2.audio_on else None
        if self.drill_sound:
            self.drill_sound.set_volume(24)
        self.next_drill_sound = 0.0
        self.explorer_sheet = p2.load_image(str(ASSETS / "player_exploration.png"))
        self.player_sheet = p2.load_image(str(ASSETS / "player_walk.png"))
        self.panel_image = p2.load_image(str(ASSETS / "ui_order_panel.png"))
        self.button = p2.load_image(str(ASSETS / "ui_button.png"))
        self.button_hover = p2.load_image(str(ASSETS / "ui_button_selected.png"))
        self.button_disabled = p2.load_image(str(ASSETS / "ui_button_disabled.png"))
        image_names = {entry.image for station in STATIONS for entry in station.entries}
        self.icons = {name: p2.load_image(str(ASSETS / f"{name}.png")) for name in image_names}
        self.icons["coins"] = p2.load_image(str(ASSETS / "ui_coin.png"))
        self.icons["sale_boost"] = self.icons["coins"]
        self.category_icons = {category: p2.load_image(str(ASSETS / filename))
                               for category, filename in CATEGORY_ICON_ASSETS.items()}
        self.grayscale_icons = {name: load_grayscale_image(ASSETS / f"{name}.png")
                                for name in image_names if not name.startswith("npc_")}
        self.grayscale_category_icons = {category: load_grayscale_image(ASSETS / filename)
                                         for category, filename in CATEGORY_ICON_ASSETS.items()}
        self.fonts = load_fonts()
        windows_fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
        self.tutorial_fonts = load_fonts(
            sizes=(18, 22),
            preferred_paths=(windows_fonts / "NotoSansKR-VF.ttf",
                             Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")),
            use_bold=False,
        )
        sdl2.sdlttf.TTF_SetFontStyle(self.tutorial_fonts[22].font, sdl2.sdlttf.TTF_STYLE_BOLD)
        self.number_sprites = NumberSprites(ASSETS / 'ui_number_digits')
        self.player = Player()
        self.state = GameState(starter_equipment=True)
        self.running = True
        self.active_station = None
        self.station_opened_at = None
        self.inventory_open = False
        self.selected_minion = None
        self.selected_entry = 0
        self.mouse = (0, 0)
        self.feedback = ""
        self.feedback_success = True
        self.minion_panel = MinionPanel(self)
        self.minion_view = MinionView(self)
        self.inventory_panel = InventoryPanel(self)
        self.storage_panel = StoragePanel(self)
        self.material_storage_panel = MaterialStoragePanel(self)
        self.workbench_panel = WorkbenchPanel(self)
        self.customer_board = CustomerBoard(self)
        self.customer_effects = CustomerEffectsView(self, ASSETS)
        self.order_board_view = OrderBoardView(self)
        self.enhancement_panel = EnhancementPanel(self)
        self.result_screen = SessionResults(self)
        self.expedition = Expedition(self.state)
        self.expedition.announce('재료 보관대에 시작 재료가 있습니다. 꺼내서 첫 장비를 제작하세요.')
        self.airlock = Airlock(self, ASSETS)
        self.flight_panel = FlightPanel(self)
        self.surface_view = SurfaceView(self)
        self.navigation_open = False

    def text(self, x, y, text, size=18, color=CREAM):
        if is_asset_number(text, size):
            self.number_sprites.draw(x, y, text, size, color, self.fonts[size])
        else:
            self.fonts[size].draw(x, y, text, color)

    def reset_session(self, tutorial=False):
        duration = None if tutorial else SESSION_DURATION
        self.state = GameState(starter_equipment=True, session_duration=duration)
        self.tutorial = WorkshopTutorial(self.state) if tutorial else None
        self.return_to_menu = False
        self.player = Player()
        self.active_station = None
        self.station_opened_at = None
        self.inventory_open = False
        self.selected_minion = None
        self.selected_entry = 0
        self.feedback = ""
        self.feedback_success = True
        self.mouse = (0, 0)
        self.workbench_panel.reset()
        self.customer_board.reset()
        self.enhancement_panel.reset()
        self.expedition = Expedition(self.state)
        if not tutorial:
            self.expedition.announce('재료 보관대에 시작 재료가 있습니다. 꺼내서 첫 장비를 제작하세요.')
        self.next_drill_sound = 0.0
        self.navigation_open = False
        self.airlock.reset()
        self.flight_panel.reset()
        self.running = True

    def close_panel(self):
        if self.active_station or self.inventory_open or self.selected_minion is not None:
            play_cue(self, "close")
        self.workbench_panel.reset()
        self.active_station = None
        self.station_opened_at = None
        self.inventory_open = False
        self.selected_minion = None
        self.feedback = ""

    def select_entry(self, index):
        selected = index % len(self.active_station.entries)
        if selected != self.selected_entry and self.active_station.name == "작업대":
            self.state.clear_craft_materials()
            play_cue(self, "select")
        self.selected_entry = selected
        if self.active_station.name == "작업대":
            self.state.workbench_slots[self.state.selected_workbench].recipe_index = selected
        self.feedback = ""

    def interact(self):
        if self.inventory_open:
            return
        if self.active_station or self.selected_minion is not None:
            self.close_panel()
            return
        station = nearest_station(self.player)
        if station is not None:
            self.open_station(station)

    def toggle_inventory(self):
        if self.inventory_open:
            self.close_panel()
            return
        if self.active_station or self.selected_minion is not None:
            self.close_panel()
        self.inventory_open = True
        play_cue(self, "open_inventory")
        self.player.moving = False
        self.player.walk_time = 0.0
        self.selected_entry = 0
        self.feedback = ""

    def open_station(self, station):
        if self.tutorial and not self.tutorial.allows_station(station):
            return
        self.active_station = station
        self.station_opened_at = perf_counter()
        play_cue(self, STATION_CUES[station.name])
        self.player.moving = False
        self.player.walk_time = 0.0
        self.selected_entry = 0
        self.feedback = ""
        if station.name == "작업대":
            self.workbench_panel.reset()
            self.selected_entry = self.state.workbench_slots[self.state.selected_workbench].recipe_index
        elif station.name == "주문 게시판":
            self.state.selected_order_board = next(
                index for index, (x, _) in enumerate(ORDER_BOARD_POSITIONS) if x == station.x
            )
            self.customer_board.reset()
        elif station.name == "강화 장치":
            self.enhancement_panel.reset()

    def update_tutorial(self):
        if self.tutorial is None:
            return
        self.tutorial.update(self.expedition)
        if self.tutorial.complete:
            now = self.state.clock()
            self.state.session_started_at = now
            self.state.session_end_at = now + SESSION_DURATION
            board = self.state.order_boards[0]
            if board.order is None and board.next_customer_at is None:
                board.next_customer_at = now
            self.tutorial = None
            self.expedition.announce("튜토리얼 완료 · 공방 운영을 시작합니다.")

    def handle_events(self, events):
        self.state.finish_session()
        for event in events:
            self.update_tutorial()
            if self.tutorial:
                if self.tutorial.handle_event(event, HEIGHT):
                    self.update_tutorial()
                    continue
                if event.type == sdl2.SDL_KEYDOWN:
                    if event.key == sdl2.SDLK_F5:
                        self.reset_session(tutorial=True)
                        break
                    if event.key == sdl2.SDLK_F9:
                        if not self.state.workbench_slots[0].unlocked:
                            self.state.unlock_workbench(0)
                        self.tutorial.finish()
                        self.update_tutorial()
                        continue
                    if event.key == sdl2.SDLK_F10:
                        continue
            if event.type == sdl2.SDL_QUIT:
                self.running = False
            elif self.state.result is not None:
                self.result_screen.handle_event(event)
            elif self.airlock.dialogue or self.airlock.busy:
                self.airlock.handle_event(event)
            elif self.expedition.outside:
                self.surface_view.handle_event(event)
            elif event.type == sdl2.SDL_KEYDOWN and event.key == sdl2.SDLK_r and not self.navigation_open:
                self.toggle_inventory()
            elif self.selected_minion is not None:
                if event.type == sdl2.SDL_KEYDOWN and event.key in (sdl2.SDLK_e, sdl2.SDLK_RETURN, sdl2.SDLK_ESCAPE):
                    self.close_panel()
                elif event.type == sdl2.SDL_MOUSEMOTION:
                    self.mouse = event.x, HEIGHT - event.y
                elif event.type == sdl2.SDL_MOUSEBUTTONDOWN and event.button == sdl2.SDL_BUTTON_LEFT:
                    self.mouse = event.x, HEIGHT - event.y
                    self.minion_panel.handle_click(*self.mouse)
            elif self.navigation_open:
                self.flight_panel.handle_event(event)
            elif self.active_station and self.station_opened_at is not None and perf_counter() - self.station_opened_at < STATION_OPEN_SECONDS:
                if event.type == sdl2.SDL_KEYDOWN and event.key == sdl2.SDLK_ESCAPE:
                    self.close_panel()
                elif event.type == sdl2.SDL_MOUSEMOTION:
                    self.mouse = event.x, HEIGHT - event.y
            elif event.type == sdl2.SDL_KEYDOWN:
                if event.key == sdl2.SDLK_F10:
                    if not self.tutorial:
                        self.feedback_success, self.feedback = self.state.apply_cheat()
                        self.customer_board.cancel_selection()
                elif (self.active_station and self.active_station.name == "주문 게시판"
                      and self.customer_board.unit_action and event.key in (sdl2.SDLK_RETURN, sdl2.SDLK_ESCAPE)):
                    self.order_board_view.handle_key(event.key)
                elif event.key == sdl2.SDLK_ESCAPE:
                    if self.active_station or self.inventory_open:
                        self.close_panel()
                    elif self.tutorial:
                        self.return_to_menu = True
                        break
                    else:
                        self.running = False
                elif event.key in (sdl2.SDLK_e, sdl2.SDLK_RETURN):
                    self.interact()
                elif self.inventory_open:
                    continue
                elif self.active_station and self.active_station.name == "주문 게시판":
                    self.order_board_view.handle_key(event.key)
                elif self.active_station and self.active_station.name == "강화 장치":
                    self.enhancement_panel.handle_key(event.key)
                elif self.active_station and self.active_station.name == "작업대":
                    self.workbench_panel.handle_key(event.key)
            elif event.type == sdl2.SDL_MOUSEMOTION:
                self.mouse = (event.x, HEIGHT - event.y)
            elif event.type == sdl2.SDL_MOUSEBUTTONDOWN and event.button in (sdl2.SDL_BUTTON_LEFT, sdl2.SDL_BUTTON_RIGHT):
                self.mouse = (event.x, HEIGHT - event.y)
                shift = bool(sdl2.SDL_GetModState() & sdl2.KMOD_SHIFT)
                self.handle_click(*self.mouse, button=event.button, shift=shift)

    def handle_click(self, x, y, button=sdl2.SDL_BUTTON_LEFT, shift=False):
        if self.airlock.dialogue or self.airlock.busy:
            return
        if (self.selected_minion is None and not self.active_station
                and not self.inventory_open and not self.navigation_open
                and button == sdl2.SDL_BUTTON_LEFT and door_contains(DOOR_BOUNDS, x, y)):
            if self.tutorial is None or self.tutorial.allows_airlock:
                self.airlock.open()
            return
        if self.selected_minion is not None:
            if button == sdl2.SDL_BUTTON_LEFT:
                self.minion_panel.handle_click(x, y)
            return
        if (not self.active_station and not self.inventory_open and not self.navigation_open
                and button == sdl2.SDL_BUTTON_LEFT and self.order_board_view.click_world(x, y)):
            return
        if (not self.active_station and not self.inventory_open and not self.navigation_open
                and (self.tutorial is None)
                and button == sdl2.SDL_BUTTON_LEFT and self.minion_view.handle_click(x, y)):
            return
        if (not self.active_station and not self.inventory_open
                and button == sdl2.SDL_BUTTON_LEFT and contains(NAV_BUTTON, x, y)):
            if self.tutorial is None or self.tutorial.allows_navigation:
                self.navigation_open = True
                self.player.moving = False
            return
        if self.inventory_open:
            if button == sdl2.SDL_BUTTON_LEFT:
                self.inventory_panel.handle_click(x, y)
            return
        if not self.active_station:
            return
        quantity = 1
        if button == sdl2.SDL_BUTTON_RIGHT:
            quantity = 10
        if shift:
            quantity = None
        if self.active_station.name == "장비 진열대":
            self.storage_panel.handle_click(x, y, quantity, button)
            return
        if self.active_station.name == "재료 보관대":
            self.material_storage_panel.handle_click(x, y, quantity, button)
            return
        if button != sdl2.SDL_BUTTON_LEFT:
            return
        if self.active_station.name == "작업대":
            self.workbench_panel.handle_click(x, y)
            return
        if self.active_station.name == "주문 게시판":
            self.order_board_view.handle_click(x, y)
            return
        if self.active_station.name == "강화 장치":
            self.enhancement_panel.handle_click(x, y)
            return

    def panel_action(self):
        if self.active_station.name == "작업대":
            return self.workbench_panel.action_status()
        return None

    def perform_action(self):
        if self.active_station.name == "작업대":
            self.workbench_panel.start_craft()

    def draw_button(self, bounds, label, enabled=True, selected=False):
        left, bottom, right, top = bounds
        hovered = left <= self.mouse[0] <= right and bottom <= self.mouse[1] <= top
        image = self.button_hover if hovered or selected else self.button
        if not enabled:
            image = self.button_disabled
        image.draw((left + right) / 2, (bottom + top) / 2, right - left, top - bottom)
        text_width, text_height = ctypes.c_int(), ctypes.c_int()
        sdl2.sdlttf.TTF_SizeUTF8(self.fonts[18].font, label.encode("utf-8"), ctypes.byref(text_width), ctypes.byref(text_height))
        self.text((left + right - text_width.value) / 2, (bottom + top) / 2 + 1, label, 18, INK)

    def sync_audio(self):
        expedition = self.expedition
        self.audio.sync("surface" if expedition.outside else "workshop", expedition.flying)
        # Simultaneous attacks and hazards should not stack identical WAVs.
        # Keep the cue if the same event caused an emergency return this frame.
        for cue in dict.fromkeys(expedition.combat_cues):
            self.audio.play(cue)
        expedition.combat_cues.clear()
        if self.state.minion_return_pending:
            self.state.minion_return_pending = False
            self.audio.play("minion_return")

    def update(self, dt):
        self.state.update_minion_dispatches()
        completed = self.state.update_crafting()
        if completed is not None:
            if completed in self.state.personal_equipment:
                self.feedback_success = True
                self.feedback = '개인 최상급 장비 제작 완료 · 자동 회수되었습니다.'
            elif self.active_station and self.active_station.name == "작업대":
                self.feedback = ""
        if self.state.finish_session() is not None:
            return
        self.update_tutorial()
        self.state.update_rentals()
        previous_order = self.state.current_order
        self.state.update_customers()
        if previous_order is None and self.state.current_order is not None:
            if self.active_station and self.active_station.name == "주문 게시판":
                self.feedback = ""
        self.expedition.update_flight()
        if self.airlock.busy:
            self.airlock.update(dt)
            return
        if self.airlock.dialogue:
            return
        if self.expedition.outside:
            dx, dy, keys = self.movement_input()
            focused = bool(sdl2.SDL_GetKeyboardFocus())
            if self.inventory_open:
                dx = dy = 0
            self.player.update(dx, dy, dt, SURFACE_ROOM, self.expedition.obstacles)
            mining = (focused and not self.inventory_open and not (dx or dy)
                      and bool(keys[sdl2.SDL_SCANCODE_E]) and not self.expedition.near_ship(self.player))
            self.expedition.update_surface(self.player, dt, mining)
            if (self.drill_sound and self.expedition.mining_node is not None
                    and self.expedition.surface_time >= self.next_drill_sound):
                self.drill_sound.play()
                self.next_drill_sound = self.expedition.surface_time + 0.22
            if not mining:
                self.next_drill_sound = 0.0
            if not self.expedition.outside:
                self.inventory_open = False
            return
        if self.active_station or self.inventory_open or self.navigation_open or self.selected_minion is not None:
            return
        dx, dy, _ = self.movement_input()
        self.player.update(dx, dy, dt, WALKABLE_ROOM, OBSTACLES)

    def movement_input(self):
        keys = sdl2.SDL_GetKeyboardState(None)
        dx = dy = 0
        if sdl2.SDL_GetKeyboardFocus():
            dx = int(bool(keys[sdl2.SDL_SCANCODE_D] or keys[sdl2.SDL_SCANCODE_RIGHT]))
            dx -= int(bool(keys[sdl2.SDL_SCANCODE_A] or keys[sdl2.SDL_SCANCODE_LEFT]))
            dy = int(bool(keys[sdl2.SDL_SCANCODE_W] or keys[sdl2.SDL_SCANCODE_UP]))
            dy -= int(bool(keys[sdl2.SDL_SCANCODE_S] or keys[sdl2.SDL_SCANCODE_DOWN]))
        return dx, dy, keys

    def draw_shadow(self):
        for offset in range(-4, 5):
            half_width = int(17 * (1 - (offset / 5) ** 2) ** 0.5)
            fill_rect(self.player.x - half_width, self.player.y + offset, half_width * 2, 1, INK, 75)

    def draw_station_labels(self):
        nearby = nearest_station(self.player)
        for station in STATIONS:
            if station.name == "주문 게시판":
                continue
            selected = station is nearby
            width = len(station.name) * 18 + 28
            label_y = station.y + 26
            if station.name == "주문 게시판":
                label_y = ORDER_SIGN_POSITION[1] + ORDER_SIGN_SIZE[1] + 4
            x, y = station.x - width / 2, label_y
            fill_rect(x - 1, y - 1, width + 2, 28, CYAN if selected else (68, 87, 97), 220)
            fill_rect(x, y, width, 26, INK, 235)
            self.text(x + 14, y + 14, station.name, color=CYAN if selected else CREAM)
            if selected:
                fill_rect(station.x - 4, station.y + 10, 8, 4, GOLD)

    def draw_station_transition(self):
        if self.station_opened_at is None:
            self.draw_panel()
            return
        progress = (perf_counter() - self.station_opened_at) / STATION_OPEN_SECONDS
        if progress >= 1:
            self.station_opened_at = None
            self.draw_panel()
            return

        # Keep part of the window visible from the first frame.
        offset = round(STATION_SLIDE_DISTANCE * (1 - progress) ** 2)
        direction = STATION_SLIDE_DIRECTIONS.get(self.active_station.name)
        if direction is None:
            board_x = self.active_station.x
            if board_x == ORDER_SIGN_POSITION[0]:
                direction = (0, -1)
            else:
                direction = (-1, 0) if board_x < ORDER_SIGN_POSITION[0] else (1, 0)
        dx, dy = direction
        # Translate the panel's draw rectangles, including pico2d images and fonts.
        # Leave the SDL viewport fixed so all directions use the same clipping.
        to_sdl_rect = p2.to_sdl_rect

        def shifted_rect(x, y, width, height):
            return to_sdl_rect(x + dx * offset, y - dy * offset, width, height)

        p2.to_sdl_rect = shifted_rect
        try:
            self.draw_panel()
        finally:
            p2.to_sdl_rect = to_sdl_rect

    def draw_panel(self):
        station = self.active_station
        if station.name == "장비 진열대":
            self.storage_panel.draw()
            return
        if station.name == "작업대":
            self.workbench_panel.draw()
            return
        if station.name == "주문 게시판":
            self.order_board_view.draw()
            return
        if station.name == "강화 장치":
            self.enhancement_panel.draw()
            return
        if station.name == "재료 보관대":
            self.material_storage_panel.draw()

    def draw_crafting_status(self):
        jobs = [(index, slot.job) for index, slot in enumerate(self.state.workbench_slots)
                if slot.job is not None]
        if not jobs:
            return
        index, job = min(jobs, key=lambda entry: (entry[1].ready_at, entry[0]))
        remaining = max(0, job.ready_at-self.state.clock())
        name = next(entry.name for entry in EQUIPMENT if entry.image == job.equipment)
        fill_rect(366, 665, 600, 39, INK, 240)
        label = '가방 대기' if remaining == 0 else '제작 중'
        self.text(382, 687, f'작업대 {index+1} · {name} {label} · 총 {len(jobs)}개', 15)
        fill_rect(814, 675, 98, 26, (53, 45, 30))
        self.text(824, 687, f'{remaining:.1f}', 26, GOLD)
        self.text(923, 687, '초', 18, MUTED)
        progress = max(0, min(1, 1-remaining/RECIPES[job.equipment].seconds))
        fill_rect(382, 669, 568, 3, (40, 68, 83))
        fill_rect(382, 669, 568*progress, 3, CYAN)

    def draw_coin_counter(self):
        fill_rect(1044, 665, 218, 39, INK, 240)
        self.icons["coins"].draw(1068, 685, 28, 28)
        self.text(1091, 686, str(self.state.coins), 22, GOLD)

    def draw_session_timer(self):
        if self.tutorial:
            return
        remaining = ceil(self.state.session_remaining)
        minutes, seconds = divmod(remaining, 60)
        color = RED if remaining <= 60 else CREAM
        fill_rect(18, 628, 282, 29, INK, 240)
        self.text(34, 643, f"남은 시간 {minutes:02d}:{seconds:02d}", 18, color)

    def draw_panel_frame(self):
        # Nine-slice drawing keeps the original pixel border and screws intact.
        margin = 48
        source_x = (0, margin, self.panel_image.w - margin, self.panel_image.w)
        source_y = (0, margin, self.panel_image.h - margin, self.panel_image.h)
        target_x = (205, 205 + margin, 1075 - margin, 1075)
        target_y = (85, 85 + margin, 635 - margin, 635)
        for row in range(3):
            for column in range(3):
                width = target_x[column + 1] - target_x[column]
                height = target_y[row + 1] - target_y[row]
                self.panel_image.clip_draw(
                    source_x[column], source_y[row],
                    source_x[column + 1] - source_x[column],
                    source_y[row + 1] - source_y[row],
                    target_x[column] + width / 2,
                    target_y[row] + height / 2,
                    width, height,
                )

    def draw(self):
        p2.clear_canvas()
        if self.expedition.outside and self.state.result is None:
            self.surface_view.draw()
            self.customer_effects.draw()
            if self.tutorial:
                self.tutorial.draw(self)
            return
        self.background.draw(WIDTH / 2, HEIGHT / 2)
        self.airlock.draw_window()
        if self.state.result is not None:
            self.result_screen.draw()
            return
        self.airlock.draw_world()
        self.draw_shadow()
        sign_y = ORDER_SIGN_POSITION[1]
        if self.player.y > sign_y:
            self.airlock.draw_player()
            self.order_board_view.draw_world()
        else:
            self.order_board_view.draw_world()
            self.airlock.draw_player()
        self.minion_view.draw()
        self.draw_station_labels()
        fill_rect(18, 665, 282, 39, INK, 225)
        self.text(34, 686, "나만의 우주공방", 22)
        fill_rect(0, -1, WIDTH + 1, 45, CONTROL_BAR)
        if self.inventory_open:
            self.text(28, 23, "R / ESC  인벤토리 닫기", 15, CREAM)
        elif self.active_station:
            controls = "↑ ↓ / W S 선택   E / ESC 닫기"
            if self.active_station.name == "장비 진열대":
                controls = "좌클릭 1개 / 우클릭 10개 / SHIFT+클릭 전체   E / ESC 닫기"
            elif self.active_station.name == "재료 보관대":
                controls = "좌클릭 1개 / 우클릭 10개 / SHIFT+클릭 전체   E / ESC 닫기"
            elif self.active_station.name == "작업대":
                controls = "TAB 작업대 전환   ↑ ↓ 장비 선택   재료 1·2·3   SPACE 제작 / 잠금 해제   E / ESC 닫기"
            elif self.active_station.name == "주문 게시판":
                controls = "1 판매   2 대여   3 거절   TAB 대여 현황   E / ESC 닫기"
                if self.tutorial and self.tutorial.practicing_rental:
                    controls = "2 대여   TAB 대여 현황   E / ESC 닫기"
                if self.state.current_order and self.state.current_order.customer == 'npc_tourist':
                    controls = "1 판매   3 거절   TAB 대여 현황   E / ESC 닫기"
                if self.order_board_view.locked:
                    controls = "SPACE 게시판 잠금 해제   E / ESC 닫기"
                elif self.customer_board.unit_action == "rent":
                    controls = "가방 장비 클릭 선택   요구 수량 모두 선택 시 즉시 대여   ESC 취소"
                elif self.customer_board.unit_action:
                    controls = "↑ ↓ 요청 선택   ← → 장비 선택   SPACE 확정   ESC 취소"
            elif self.active_station.name == "강화 장치":
                controls = "TAB 분류 전환   ↑ ↓ 종류   SPACE 제작 / 강화   E / ESC 닫기"
                if self.enhancement_panel.mode == "basic":
                    controls = "TAB 분류 전환   가방 장비 클릭 선택   SPACE 강화   E / ESC 닫기"
            self.text(28, 23, controls, 15, MUTED)
            self.text(1002, 23, "ESC  시설 닫기", 15, MUTED)
        else:
            self.text(28, 23, "WASD / 방향키", 15, CREAM)
            self.text(149, 23, "이동", 15, MUTED)
            self.text(211, 23, "R", 18, CYAN)
            self.text(233, 23, "인벤토리", 15, MUTED)
            self.text(328, 23, "E", 18, GOLD)
            self.text(351, 23, "시설 이용", 15, MUTED)
            exit_label = "ESC  메뉴로" if self.tutorial else "ESC  공방 나가기"
            self.text(1002, 23, exit_label, 15, MUTED)
        nearby = nearest_station(self.player)
        if (nearby and not self.active_station and not self.inventory_open and not self.navigation_open
                and (not self.tutorial or self.tutorial.allows_station(nearby))):
            self.text(483, 23, f"E / ENTER  {nearby.name} 이용", 18, GOLD)
        if self.inventory_open:
            self.inventory_panel.draw()
        elif self.active_station:
            self.draw_station_transition()
        self.draw_crafting_status()
        self.draw_coin_counter()
        self.draw_session_timer()
        if self.feedback.startswith("F10") and not self.feedback_success:
            fill_rect(366, 622, 600, 32, INK, 240)
            self.text(382, 638, self.feedback, 15, RED)
        if self.state.rentals:
            active = sum(contract.status in ("active", "returning") for contract in self.state.rentals)
            completed = len(self.state.rentals) - active
            fill_rect(1044, 628, 218, 29, INK, 240)
            self.text(1055, 643, f"대여 {active}건 · 결과 {completed}건", 15, GOLD)
        if self.selected_minion is not None:
            self.minion_panel.draw()
        elif self.navigation_open:
            self.flight_panel.draw()
        else:
            if not self.active_station and not self.inventory_open:
                enabled = self.tutorial is None or self.tutorial.allows_navigation
                self.draw_button(NAV_BUTTON, "행성 항로", enabled=enabled)
            self.surface_view.draw_notice()
        self.airlock.draw_dialogue()
        self.customer_effects.draw()
        if self.tutorial:
            self.tutorial.draw(self)


class StartMenu:
    BUTTONS = (
        ("play", "Play", (510, 315, 770, 374), 0.15),
        ("quit", "종료", (510, 239, 770, 298), 0.30),
    )
    # Delay, starting position, and travel distance in the menu's sky.
    METEORS = (
        (0.35, (250, 688), (165, -133)),
        (2.8, (810, 704), (-198, -137)),
        (5.2, (925, 511), (-117, -98)),
    )

    def __init__(self, game):
        self.game = game
        self.background = p2.load_image(str(ASSETS / "bg_start_menu.png"))
        self.title = p2.load_image(str(ASSETS / "ui_start_title.png"))
        self.started_at = perf_counter()
        self.hovered_action = None

    def button_positions(self, elapsed):
        for action, label, bounds, delay in self.BUTTONS:
            if elapsed < delay:
                continue
            progress = min(1, (elapsed - delay) / 0.45)
            offset = round(36 * (1 - progress) ** 3)
            left, bottom, right, top = bounds
            yield action, label, (left, bottom - offset, right, top - offset)

    def handle_events(self, events):
        for event in events:
            if event.type == sdl2.SDL_QUIT:
                self.game.running = False
                return None
            if event.type == sdl2.SDL_KEYDOWN:
                if event.key == sdl2.SDLK_ESCAPE:
                    self.game.running = False
                    return None
                if event.key == sdl2.SDLK_RETURN:
                    return "play"
            if event.type in (sdl2.SDL_MOUSEMOTION, sdl2.SDL_MOUSEBUTTONDOWN):
                self.game.mouse = (event.x, HEIGHT - event.y)
            if event.type == sdl2.SDL_MOUSEBUTTONDOWN and event.button == sdl2.SDL_BUTTON_LEFT:
                elapsed = perf_counter() - self.started_at
                for action, _, bounds in self.button_positions(elapsed):
                    if contains(bounds, *self.game.mouse):
                        if action == "quit":
                            self.game.running = False
                            return None
                        return action
        return None

    def draw_meteors(self, elapsed):
        elapsed %= 8
        for delay, (x, y), (dx, dy) in self.METEORS:
            progress = (elapsed - delay) / 0.9
            if not 0 < progress < 1:
                continue

            brightness = min(1, progress * 9, (1 - progress) * 5)
            for step in range(12, 0, -1):
                trail_progress = progress - step * 0.014
                if trail_progress < 0:
                    continue
                alpha = round(180 * brightness * (13 - step) / 12)
                fill_rect(round(x + dx * trail_progress), round(y + dy * trail_progress),
                          4, 3, (121, 205, 245), alpha)
            head_x = round(x + dx * progress)
            head_y = round(y + dy * progress)
            fill_rect(head_x - 2, head_y - 1, 9, 6, (129, 212, 248), round(80 * brightness))
            fill_rect(head_x, head_y, 5, 3, (235, 250, 255), round(255 * brightness))

    def draw_lights(self, elapsed):
        for index, (x, y) in enumerate(((249, 681), (394, 644), (885, 625), (957, 420))):
            pulse = (1 + sin(tau * (elapsed / 4 + index * 0.28))) / 2
            alpha = round(110 * pulse)
            fill_rect(x - 4, y, 9, 1, CYAN, alpha)
            fill_rect(x, y - 4, 1, 9, CYAN, alpha)
            fill_rect(x, y, 2, 2, CREAM, alpha)

        for index, (x, y) in enumerate(((71, 465), (98, 437))):
            pulse = (1 + sin(tau * (elapsed / 2.3 + index * 0.35))) / 2
            fill_rect(x - 4, y - 7, 9, 15, GOLD, round(30 * pulse))
            fill_rect(x - 1, y - 5, 3, 11, CREAM, round(135 * pulse))

    def draw(self):
        game = self.game
        elapsed = perf_counter() - self.started_at
        p2.clear_canvas()
        self.background.draw(WIDTH / 2, HEIGHT / 2, WIDTH, HEIGHT)
        self.draw_lights(elapsed)
        self.draw_meteors(elapsed)

        progress = min(1, elapsed / 0.7)
        remaining = (1 - progress) ** 3
        self.title.opacify(1 - remaining)
        title_width = min(650, 150 * self.title.w / self.title.h)
        title_height = title_width * self.title.h / self.title.w
        self.title.draw(WIDTH / 2, 520 + 28 * remaining, title_width, title_height)

        buttons = tuple(self.button_positions(elapsed))
        hovered = next((action for action, _, bounds in buttons if contains(bounds, *game.mouse)), None)
        if hovered != self.hovered_action:
            self.hovered_action = hovered
            if hovered is not None:
                play_cue(game, "hover")
        for _, label, bounds in buttons:
            game.draw_button(bounds, label)


def configure_fullscreen():
    if sdl2.SDL_SetWindowFullscreen(p2.window, sdl2.SDL_WINDOW_FULLSCREEN_DESKTOP) != 0:
        raise RuntimeError(f"Could not enter fullscreen: {sdl2.SDL_GetError().decode()}")
    output_width, output_height = ctypes.c_int(), ctypes.c_int()
    if sdl2.SDL_GetRendererOutputSize(p2.renderer, ctypes.byref(output_width), ctypes.byref(output_height)) != 0:
        raise RuntimeError(f"Could not read fullscreen size: {sdl2.SDL_GetError().decode()}")
    # Keep the game in its existing coordinates while filling the physical display.
    sdl2.SDL_RenderSetScale(p2.renderer, output_width.value / WIDTH, output_height.value / HEIGHT)


def canvas_events():
    events = p2.get_events()
    window_width, window_height = ctypes.c_int(), ctypes.c_int()
    sdl2.SDL_GetWindowSize(p2.window, ctypes.byref(window_width), ctypes.byref(window_height))
    for event in events:
        if event.type in (sdl2.SDL_MOUSEMOTION, sdl2.SDL_MOUSEBUTTONDOWN, sdl2.SDL_MOUSEBUTTONUP):
            event.x = event.x * WIDTH // max(1, window_width.value)
            event.y = event.y * HEIGHT // max(1, window_height.value)
    return events


def main():
    p2.open_canvas(WIDTH, HEIGHT, sync=True)
    game = menu = None
    try:
        configure_fullscreen()
        game = Game()
        menu = StartMenu(game)
        previous_time = perf_counter()
        while game.running:
            current_time = perf_counter()
            dt = min(current_time - previous_time, 0.05)
            previous_time = current_time
            events = canvas_events()
            if menu is not None:
                action = menu.handle_events(events)
                if action:
                    game.reset_session(tutorial=True)
                    game.sync_audio()
                    previous_time = perf_counter()
                    menu = None
                    game.draw()
                elif game.running:
                    menu.draw()
            else:
                game.handle_events(events)
                if game.return_to_menu:
                    game.audio.stop()
                    menu = StartMenu(game)
                    menu.draw()
                elif game.running:
                    game.update(dt)
                    game.sync_audio()
                    game.draw()
            if game.running:
                p2.update_canvas()
    finally:
        # Release textures and fonts while SDL's renderer is still alive.
        if game is not None:
            game.audio.stop()
        del menu, game
        p2.close_canvas()


if __name__ == "__main__":
    main()
