"""Playback for workshop cues and scene ambience."""

import warnings

from pico2d import pico2d as p2
from sdl2 import sdlmixer as mixer


STATION_CUES = {
    "재료 보관대": "open_material",
    "작업대": "open_workbench",
    "장비 진열대": "open_storage",
    "강화 장치": "open_upgrade",
    "주문 게시판": "open_board",
}

CUSTOMER_CUES = {
    "npc_novice": {"sell": "coin", "rent": "rental_voice", "decline": "decline"},
    "npc_expert": {"sell": "sell_expert", "rent": "rent_expert", "decline": "decline_expert"},
    "npc_tourist": {"sell": "sell_tourist", "decline": "decline_tourist"},
    "npc_mysterious": {"sell": "sell_mysterious", "rent": "rent_mysterious", "decline": "decline_mysterious"},
    "npc_broker": {"sell": "sell_broker", "rent": "rent_broker", "decline": "decline_broker"},
}

CUE_VOLUMES = {
    "hover": 30, "select": 41, "close": 40, "open_inventory": 42,
    "open_material": 45, "open_workbench": 45, "open_storage": 45,
    "open_upgrade": 45, "open_board": 45,
    "material_in": 47, "material_out": 47, "gear_in": 51, "gear_out": 51,
    "unlock": 56, "coin": 53, "craft_hammer": 54, "upgrade_hammer": 55,
    "rental_voice": 100, "decline": 74, "board_unlock": 58,
    "minion_hello": 62, "minion_dispatch": 65, "minion_return": 72,
    "equip": 49, "flight": 47,
    "player_attack": 54, "player_hit": 62,
    "attack_earth": 56, "attack_venus": 54, "attack_mars": 58,
    "attack_mercury": 57, "attack_jupiter": 54, "attack_saturn": 53,
    "attack_uranus": 56, "attack_neptune": 52, "attack_sun": 58,
    "gas_burst": 48, "ore_explosion": 63,
    "sell_expert": 54, "sell_tourist": 50, "sell_mysterious": 57, "sell_broker": 52,
    "rent_expert": 96, "rent_mysterious": 98, "rent_broker": 94,
    "decline_expert": 77, "decline_tourist": 76, "decline_mysterious": 78, "decline_broker": 78,
}

FLIGHT_CHANNEL = 0


def play_cue(game, name):
    audio = getattr(game, "audio", None)
    if audio is not None:
        audio.play(name)


def play_customer_cue(game, customer, action):
    cue = CUSTOMER_CUES.get(customer, {}).get(action)
    if cue is not None:
        play_cue(game, cue)


class Soundscape:
    def __init__(self, directory):
        self.cues = {}
        self.ambience = {}
        self.scene = None
        self.flying = False
        self.enabled = p2.audio_on
        if not self.enabled:
            return

        mixer.Mix_AllocateChannels(20)
        mixer.Mix_ReserveChannels(1)
        for name, volume in CUE_VOLUMES.items():
            cue = self.load(directory, name, p2.load_wav)
            if cue is not None:
                cue.set_volume(volume)
                self.cues[name] = cue
        for scene in ("workshop", "surface"):
            track = self.load(directory, scene, p2.load_music)
            if track is not None:
                self.ambience[scene] = track

    @staticmethod
    def load(directory, name, loader):
        path = directory / (name + ".mp3")
        if not path.is_file():
            path = path.with_suffix(".wav")
        try:
            return loader(str(path))
        except OSError as error:
            warnings.warn(f"Could not load game audio: {path.name} ({error})")
            return None

    def play(self, name):
        cue = self.cues.get(name)
        if cue is not None:
            cue.play()

    def sync(self, scene, flying=False):
        if not self.enabled:
            return
        if scene != self.scene:
            self.scene = scene
            mixer.Mix_HaltMusic()
            track = self.ambience.get(scene)
            if track is not None:
                track.set_volume(32 if scene == "workshop" else 30)
                mixer.Mix_FadeInMusic(track.music, -1, 400)

        if flying != self.flying:
            self.flying = flying
            engine = self.cues.get("flight")
            if flying and engine is not None:
                mixer.Mix_FadeInChannel(FLIGHT_CHANNEL, engine.wav, -1, 220)
            elif mixer.Mix_FadingChannel(FLIGHT_CHANNEL) == mixer.MIX_FADING_IN:
                mixer.Mix_HaltChannel(FLIGHT_CHANNEL)
            else:
                mixer.Mix_FadeOutChannel(FLIGHT_CHANNEL, 250)

    def stop(self):
        if self.enabled:
            mixer.Mix_HaltMusic()
            mixer.Mix_HaltChannel(-1)
        self.scene = None
        self.flying = False
