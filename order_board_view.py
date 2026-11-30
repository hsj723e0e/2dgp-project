"""Workshop board silhouettes, unlock panel and independent board routing."""
import sdl2
from game_state import ORDER_BOARD_CORE_COSTS
from workshop import ORDER_BOARD_POSITIONS, ORDER_SIGN_SIZE, STATIONS
from ui import CYAN, GOLD, INK, MUTED, CREAM, fill_rect, draw_item_icon, quantity_badge

UNLOCK = (530, 180, 850, 240)
CLOSE = (940, 550, 1036, 590)


def contains(bounds, x, y):
    left, bottom, right, top = bounds
    return left <= x <= right and bottom <= y <= top


def board_scale(index):
    return 1.0 if index == 0 else 0.5


def board_bounds(index):
    x, y = ORDER_BOARD_POSITIONS[index]
    scale = board_scale(index)
    return (x-68*scale, y-12*scale, x+68*scale, y+140*scale)


def dashed_box(left, bottom, width, height, color, scale=1):
    gap, dash, thickness = max(1, round(12*scale)), 6*scale, max(1, 2*scale)
    for x in range(int(left), int(left+width), gap):
        fill_rect(x, bottom, min(dash,left+width-x), thickness, color)
        fill_rect(x, bottom+height-thickness, min(dash,left+width-x), thickness, color)
    for y in range(int(bottom), int(bottom+height), gap):
        fill_rect(left, y, thickness, min(dash,bottom+height-y), color)
        fill_rect(left+width-thickness, y, thickness, min(dash,bottom+height-y), color)


class OrderBoardView:
    def __init__(self, game):
        self.game = game

    @property
    def locked(self):
        state = self.game.state
        return not state.order_boards[state.selected_order_board].unlocked

    def open(self, index):
        game = self.game
        x, y = ORDER_BOARD_POSITIONS[index]
        game.state.selected_order_board = index
        game.active_station = next(s for s in STATIONS if s.name == '주문 게시판' and s.x == x)
        game.customer_board.reset()
        game.feedback = ''
        game.player.moving = False
        game.player.walk_time = 0

    def click_world(self, x, y):
        for index, (bx, by) in enumerate(ORDER_BOARD_POSITIONS):
            if contains(board_bounds(index), x, y):
                self.open(index)
                return True
        return False

    def draw_world(self):
        game = self.game
        for index, (x, y) in enumerate(ORDER_BOARD_POSITIONS):
            board = game.state.order_boards[index]
            scale = board_scale(index)
            if board.unlocked:
                game.order_sign.draw(x, y+(ORDER_SIGN_SIZE[1]/2-6)*scale,
                                     ORDER_SIGN_SIZE[0]*scale, ORDER_SIGN_SIZE[1]*scale)
            else:
                color = CYAN if contains(board_bounds(index), *game.mouse) else MUTED
                fill_rect(x-58*scale,y+53*scale,116*scale,76*scale,INK,100)
                dashed_box(x-58*scale,y+53*scale,116*scale,76*scale,color,scale)
                dashed_box(x-8*scale,y+6*scale,16*scale,47*scale,color,scale)
                dashed_box(x-33*scale,y,66*scale,7*scale,color,scale)
                draw_item_icon(game, 'item_core', x-20*scale, y+91*scale, 28*scale, 28*scale)
                game.text(x+2*scale,y+91*scale,str(ORDER_BOARD_CORE_COSTS[index]),15,GOLD)
            label = '주문 게시판' if index == 0 else ('좌측 게시판' if index == 1 else '우측 게시판')
            label_y = y-40 if index == 0 else y+144*scale+6
            fill_rect(x-77,label_y,154,26,INK,235)
            game.text(x-65,label_y+13,label,18,CREAM if board.unlocked else MUTED)
            if not board.unlocked:
                game.text(x-37,y-14,'잠금 해제',15,GOLD)

    def unlock(self):
        game = self.game
        game.feedback_success, game.feedback = game.state.unlock_order_board(game.state.selected_order_board)
        if game.feedback_success:
            game.customer_board.reset()

    def handle_key(self, key):
        if not self.locked:
            self.game.customer_board.handle_key(key)
        elif key == sdl2.SDLK_SPACE:
            self.unlock()

    def handle_click(self, x, y):
        if not self.locked:
            self.game.customer_board.handle_click(x, y)
        elif contains(CLOSE,x,y):
            self.game.close_panel()
        elif contains(UNLOCK,x,y):
            self.unlock()

    def draw(self):
        if not self.locked:
            self.game.customer_board.draw()
            return
        game, state = self.game, self.game.state
        cost = ORDER_BOARD_CORE_COSTS[state.selected_order_board]
        fill_rect(0,44,1280,676,INK,190)
        game.draw_panel_frame()
        game.text(278,572,'추가 주문 게시판 잠금 해제',30)
        game.draw_button(CLOSE,'닫기')
        draw_item_icon(game,'item_core',640,433,100,100)
        game.text(400,350,'별도의 손님 주문을 동시에 받을 수 있습니다.',18)
        quantity_badge(game,455,285,state.rewards['item_core'],'가방 보유',CYAN,170)
        quantity_badge(game,655,285,cost,'필요 코어',GOLD,170)
        game.draw_button(UNLOCK,'고출력 코어로 잠금 해제',state.rewards['item_core'] >= cost and not state.session_over)
        game.text(390,155,game.feedback or '보관 중인 코어는 먼저 가방으로 꺼내세요.',15,MUTED)
