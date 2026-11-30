"""The workshop's stations, obstacles, and station catalogues."""

from dataclasses import dataclass
from math import hypot

from player import Rect


WIDTH, HEIGHT = 1280, 720
WALKABLE_ROOM = Rect(58, 65, 1220, 400)
ORDER_SIGN_POSITION = (640, 260)
ORDER_SIGN_SIZE = (144, 144)
ORDER_BOARD_POSITIONS = (ORDER_SIGN_POSITION, (450, 260), (830, 260))
ORDER_SIGN_BASE = Rect(604, 250, 676, 275)


OBSTACLES = (
    Rect(128, 382, 465, 570),
    Rect(45, 130, 208, 420),
    ORDER_SIGN_BASE,
    Rect(432, 255, 468, 267.5),
    Rect(812, 255, 848, 267.5),
    Rect(855, 382, 1160, 570),
    Rect(1060, 140, 1228, 420),
    Rect(0, 0, 110, 100),
    Rect(1170, 0, WIDTH, 100),
)


@dataclass(frozen=True)
class Entry:
    name: str
    image: str
    description: str


@dataclass(frozen=True)
class Station:
    name: str
    x: int
    y: int
    subtitle: str
    entries: tuple


EQUIPMENT = (
    Entry("고철 드릴", "eq_drill_01", "초급 드릴 · 재활용 부품 + 전자회로"),
    Entry("보급형 우주복", "eq_suit_01", "초급 우주복 · 재활용 부품 + 전자회로"),
    Entry("소형 산소통", "eq_oxygen_01", "초급 산소 장치 · 재활용 부품 + 전자회로"),
    Entry("합금 드릴", "eq_drill_02", "중급 드릴 · 고급 복합소재 + 전자회로"),
    Entry("강화 우주복", "eq_suit_02", "중급 우주복 · 고급 복합소재 + 전자회로"),
    Entry("순환형 산소통", "eq_oxygen_02", "중급 산소 장치 · 고급 복합소재 + 전자회로"),
    Entry("초경합금 드릴", "eq_drill_advanced", "고급 드릴 · 재활용 부품 + 복합소재 + 전자회로"),
    Entry("고내압 탐사복", "eq_suit_advanced", "고급 우주복 · 재활용 부품 + 복합소재 + 전자회로"),
    Entry("고효율 산소 재생기", "eq_oxygen_advanced", "고급 산소 장치 · 재활용 부품 + 복합소재 + 전자회로"),
)

MATERIALS = (
    Entry("재활용 부품", "mat_01", "기본 재료 1 · 초급 장비의 주재료"),
    Entry("고급 복합소재", "mat_02", "기본 재료 2 · 중급 장비의 주재료"),
    Entry("전자회로", "mat_03", "기본 재료 3 · 초급·중급 장비의 공통 재료"),
)

CUSTOMERS = (
    Entry("초보 작업자", "npc_novice", "대여 성공 보상 · 정밀제어칩"),
    Entry("전문 탐사원", "npc_expert", "대여 성공 보상 · 고출력 코어"),
    Entry("우주 관광객", "npc_tourist", "판매 전용 · 판매가 1.3배"),
    Entry("수상한 상인", "npc_mysterious", "대여 성공 · 수상한 상자 즉시 사용"),
    Entry("정보상", "npc_broker", "대여 성공 · 60초 동안 판매가 1.2배"),
)

PERSONAL_EQUIPMENT = (
    Entry("플라스마 드릴", "eq_drill_03", "최상급 드릴 · 고출력 코어 6개로 제작"),
    Entry("첨단 탐사복", "eq_suit_03", "최상급 우주복 · 고출력 코어 6개로 제작"),
    Entry("자급형 생명유지장치", "eq_oxygen_03", "최상급 산소 장치 · 고출력 코어 6개로 제작"),
    Entry("정밀제어칩", "item_chip", "개인 장비 +1~+5 강화에 2·3·5·8·12개 사용"),
    Entry("고출력 코어", "item_core", "최상급 장비 제작 시 6개 사용"),
    Entry("수상한 상자", "item_secret", "획득 즉시 사용 · 60초 동안 대여 성공률 100%"),
)


RESOURCE_ITEMS = MATERIALS + PERSONAL_EQUIPMENT[3:]


STATIONS = (
    Station("작업대", 290, 345,
            "필요 재료를 조합 슬롯에 넣고 제작하세요. 완성품은 자동 회수됩니다.", EQUIPMENT),
    Station("재료 보관대", 255, 230,
            "재료와 보상을 종류별 한 칸에 합쳐 보관하세요.", RESOURCE_ITEMS),
    Station("주문 게시판", ORDER_SIGN_POSITION[0], ORDER_SIGN_POSITION[1] - 30,
            "공방을 찾는 손님과 대여 보상을 확인하세요.", CUSTOMERS),
    Station("주문 게시판", 450, 230, "고출력 코어 5개로 추가 주문을 해제하세요.", CUSTOMERS),
    Station("주문 게시판", 830, 230, "고출력 코어 10개로 추가 주문을 해제하세요.", CUSTOMERS),
    Station("장비 진열대", 990, 345,
            "장비 종류별 보관함과 캐릭터 가방 사이에서 장비를 옮기세요.", EQUIPMENT),
    Station("강화 장치", 1005, 225,
            "나만의 최상급 장비와 성장 재료를 확인하세요.", PERSONAL_EQUIPMENT),
)


def nearest_station(player):
    if not STATIONS:
        return None
    station = min(STATIONS, key=lambda item: hypot(player.x - item.x, player.y - item.y))
    distance = hypot(player.x - station.x, player.y - station.y)
    return station if distance <= 100 else None
