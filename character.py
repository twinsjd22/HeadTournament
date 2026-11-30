from pico2d import load_image, clamp, draw_circle, draw_rectangle, SDL_KEYDOWN, SDL_KEYUP, SDLK_LEFT, SDLK_RIGHT, SDLK_UP, SDLK_SPACE, SDLK_z
from transitions import Machine

import debug_view
import game_framework
from character_data import CHARACTER_TYPES

# 선수 그림 높이 150px = 키 1.75m
PIXEL_PER_METER = (150.0 / 1.75)

# 달리기 속도 (속도 능력치 5 기준)
RUN_SPEED_KMPH = 8.0
RUN_SPEED_MPM = (RUN_SPEED_KMPH * 1000.0 / 60.0)
RUN_SPEED_MPS = (RUN_SPEED_MPM / 60.0)
RUN_SPEED_PPS = (RUN_SPEED_MPS * PIXEL_PER_METER)
# 속도 능력치가 5에서 1단계 낮아질 때마다 줄어드는 비율 (4는 0.9배, 2는 0.7배)
SPEED_STEP_RATE = 0.1

# 스킬 게이지 최대값 (가득 차면 필살 스킬 사용 가능)
GAUGE_MAX = 100
# 스킬 게이지가 오르는 양
GAUGE_TOUCH = 5
GAUGE_SCORE = 30
GAUGE_CONCEDE = 15
# 공 터치로 게이지가 오른 뒤, 이 시간(초) 동안은 다시 터치해도 오르지 않음
# (두 선수 사이에 공이 끼어 연달아 맞을 때 게이지가 한꺼번에 차지 않게 함)
TOUCH_COOLDOWN = 0.5

# 파워 능력치가 3에서 1단계 달라질 때마다 킥 세기가 바뀌는 비율 (5는 1.3배, 2는 0.85배)
POWER_STEP_RATE = 0.15

# 점프 속도와 중력 (경쾌한 점프를 위해 실제 중력의 2배)
JUMP_SPEED_MPS = 9.0
JUMP_SPEED_PPS = (JUMP_SPEED_MPS * PIXEL_PER_METER)
GRAVITY_MPS2 = 9.8 * 2
GRAVITY_PPS2 = (GRAVITY_MPS2 * PIXEL_PER_METER)

# 애니메이션 속도 (1초에 넘기는 그림 칸 수, 지금 속도와 같게)
IDLE_FRAMES_PER_SECOND = 17.0

# 달리기 애니메이션: 보폭 하나에 run 줄 6칸
STRIDE_LENGTH_M = 0.8
RUN_FRAMES_PER_STRIDE = 6
RUN_FRAMES_PER_SECOND = RUN_SPEED_MPS / STRIDE_LENGTH_M * RUN_FRAMES_PER_STRIDE

# 킥 애니메이션 (지금 속도와 같게)
KICK_FRAMES_PER_SECOND = 17.0

# 트릭스터: 이 시간(초) 동안 개인기 동작으로 움직임
TRICK_TIME = 1.0
# 트릭스터 애니메이션 (trick 줄 5칸을 1초에 두 번 반복)
TRICK_FRAMES_PER_SECOND = 10.0
# 트릭스터 돌진 속도: 달리기 속도의 이 배율 (1초 동안 상대를 확실히 지나감)
TRICK_SPEED_RATE = 1.5

# 하드태클: 바라보는 방향으로 이 속도로 미끄러져 나가며 점점 느려짐
TACKLE_SPEED_MPS = 7.0
TACKLE_SPEED_PPS = (TACKLE_SPEED_MPS * PIXEL_PER_METER)
# 하드태클 동작 시간(초), tackle 줄 4칸을 넘어가며 보여 주고 마지막 칸에서 미끄러짐
TACKLE_TIME = 0.6
TACKLE_FRAMES_PER_SECOND = 10.0

# 넘어짐: 이 시간(초) 동안 쓰러져 있다가 일어남
FALL_TIME = 1.2
# 넘어짐 애니메이션 (fall 줄 4칸을 넘어가며 보여 주고 마지막 칸에서 누워 있음)
FALL_FRAMES_PER_SECOND = 10.0

# 철벽 방어 (골키퍼형 필살 스킬): 이 시간(초) 동안 보호막을 순간 펼쳐 주변의 공을 튕겨 냄
GUARD_TIME = 1.0
# 철벽 방어 애니메이션 (guard 줄 6칸을 동작 시간 동안 한 번 보여 줌: 팔 벌리기, 보호막, 마무리)
GUARD_FRAMES_PER_SECOND = 6 / GUARD_TIME
# 공을 튕겨 내는 범위: 몸 가운데보다 조금 아래가 중심, 그림의 파란 원보다 조금 넓게
GUARD_OFFSET_Y = -8
GUARD_RADIUS = 80

# 오버헤드킥 (공중형 필살 스킬): 점프 중에 Z를 누르면 그 자리에서 몸을 뒤집어 머리 위의 공을 참
# 누르는 순간 살짝 떠올라(위로 이 속도) 몸을 뒤집을 시간을 벌어 줌
OVERHEAD_HOP_SPEED_MPS = 3.0
OVERHEAD_HOP_SPEED_PPS = (OVERHEAD_HOP_SPEED_MPS * PIXEL_PER_METER)
# 누른 뒤 몸 뒤집기(2칸)를 보여 주는 시간, 차기(3칸)를 보여 주는 시간 (초)
OVERHEAD_FLIP_TIME = 0.08
OVERHEAD_KICK_TIME = 0.2
# 착지한 뒤 등으로 누워 있는 시간(초)
OVERHEAD_LAND_TIME = 0.4
# 차는 칸(3)에서 위로 올라간 발의 위치 (몸 중심 기준, 공을 보내는 쪽의 반대쪽 위)와 반지름
OVERHEAD_FOOT_X = 40
OVERHEAD_FOOT_Y = 62
OVERHEAD_FOOT_RADIUS = 30


# 거대화 (거인형 필살 스킬): 기합 동작(grow 줄 6칸)을 보여 주는 시간(초), 커진 채 지내는 시간(초), 커지는 배율
GROW_TIME = 0.4
GIANT_TIME = 4.0
GIANT_SCALE = 1.5
# 거대화가 끝날 때 원래 크기로 줄어드는 시간(초)
SHRINK_TIME = 0.2


# 상태마다 쓰는 시트 줄 (위에서부터: 대기, 달리기, 점프, 킥, 태클, 넘어짐, 개인기, 파워, 신규 유형의 필살기)
STATE_ROWS = {'IDLE': 0, 'RUN': 1, 'JUMP': 2, 'KICK': 3, 'TACKLE': 4, 'FALL': 5, 'TRICK': 6, 'POWER': 7,
              'GUARD': 8, 'OVERHEAD': 8, 'GROW': 8, 'SKILL_KICK': 8}


def draw_debug_circle(circle):
    # 충돌 확인용 빨간 원 (pico2d의 draw_circle은 정수만 받으므로 거대화 중 소수가 된 값을 정수로 바꿈)
    x, y, r = circle
    draw_circle(int(x), int(y), int(r), 255, 0, 0)

class Character:
    # 유형별 시트 이미지 (같은 유형끼리는 한 번만 불러와 공유)
    images = {}

    def __init__(self, char_type, x, face_dir, stat_rate=1.0):
        # char_type: 'defender', 'trickster', 'power' 같은 유형 키
        # x, face_dir: 시작 위치와 바라보는 방향 (1은 오른쪽, -1은 왼쪽)
        # stat_rate: 달리기 속도와 킥 세기에 곱하는 배율 (토너먼트 라운드별 상대 강화, 플레이어는 1.0)
        self.char_type = char_type
        # 속도 능력치로 이 선수의 달리기 속도와 달리기 애니메이션 속도를 정함
        speed_rate = (1 - SPEED_STEP_RATE * (5 - CHARACTER_TYPES[char_type]['speed'])) * stat_rate
        self.run_speed_pps = RUN_SPEED_PPS * speed_rate
        self.run_frames_per_second = RUN_FRAMES_PER_SECOND * speed_rate
        # 파워 능력치로 킥 세기 배율을 정함
        self.kick_power_rate = (1 + POWER_STEP_RATE * (CHARACTER_TYPES[char_type]['power'] - 3)) * stat_rate
        self.x, self.y = x, 160
        self.frame = 0
        self.dir = 0
        # 왼쪽, 오른쪽 방향키가 지금 눌려 있는지 (플레이어만 씀, 방향은 두 값으로 계산)
        self.left_pressed = False
        self.right_pressed = False
        self.face_dir = face_dir
        self.vy = 0
        # 스킬 게이지 (새 경기마다 0에서 시작)
        self.gauge = 0
        # 다음 터치 게이지까지 남은 시간
        self.touch_cooldown = 0.0
        # 파워슛 준비 상태 (필살 스킬을 쓰면 다음 킥이 파워슛)
        self.power_shot = False
        # 필살 킥 준비 상태 (감아차기형, 무회전형, 필살 스킬을 쓰면 다음 킥이 자기 필살 킥)
        self.skill_kick = False
        # 이번 킥에서 이미 공을 찼는지 (킥 한 번에 공은 한 번만 맞음)
        self.kick_hit = False
        # 트릭스터로 공을 몰고 가는 중인지
        self.dribble = False
        # 방금 필살 스킬을 썼는지 (경기 화면의 컷인용)
        self.skill_used = False
        # 거대화가 남은 시간 (0이면 원래 크기)
        self.giant_time = 0.0
        if char_type not in Character.images:
            Character.images[char_type] = load_image(CHARACTER_TYPES[char_type]['sheet'])
        self.image = Character.images[char_type]

        # 현재 캐릭터는 IDLE, RUN, JUMP, KICK, POWER 상태를 갖는다.
        # POWER: 파워슛 킥 (파워형 필살 스킬을 준비한 뒤 Space)
        # TRICK: 트릭스터 (개인기형 필살 스킬, 약 1초 동안 개인기 동작으로 이동)
        # TACKLE: 하드태클 (수비형 필살 스킬, 앞으로 미끄러지며 대시)
        # FALL: 하드태클에 맞아 넘어짐 (잠시 움직이지 못함, 점프 중에는 맞지 않음)
        # SKILL_KICK: 필살 킥 (감아차기형 드라이브슛, 무회전형 무회전슛, 필살 스킬로 준비한 뒤 Space로 차는 자기 필살기 줄의 킥)
        # GROW: 거대화 기합 (거인형 필살 스킬, 잠깐 제자리에서 커진 뒤 평소처럼 움직이며 커진 채 지냄)
        # OVERHEAD: 오버헤드킥 (공중형 필살 스킬, 점프 중에 몸을 뒤집어 차고 등으로 착지)
        # GUARD: 철벽 방어 (골키퍼형 필살 스킬, 1초 동안 보호막으로 주변 공을 튕겨 냄, 이때는 태클에 넘어지지 않음)
        self.machine = Machine(
            model=self,
            states=['IDLE', 'RUN', 'JUMP', 'KICK', 'POWER', 'TRICK', 'FALL', 'TACKLE', 'GUARD', 'OVERHEAD', 'GROW',
                    'SKILL_KICK'],
            transitions=[
                {'trigger': 'move_start', 'source': 'IDLE', 'dest': 'RUN'},
                {'trigger': 'move_stop', 'source': 'RUN', 'dest': 'IDLE'},
                {'trigger': 'jump', 'source': ['IDLE', 'RUN'], 'dest': 'JUMP'},
                {'trigger': 'land', 'source': 'JUMP', 'dest': 'IDLE'},
                {'trigger': 'kick', 'source': ['IDLE', 'RUN'], 'dest': 'KICK'},
                {'trigger': 'power_kick', 'source': ['IDLE', 'RUN'], 'dest': 'POWER'},
                {'trigger': 'skill_kick_start', 'source': ['IDLE', 'RUN'], 'dest': 'SKILL_KICK'},
                {'trigger': 'trick', 'source': ['IDLE', 'RUN'], 'dest': 'TRICK'},
                {'trigger': 'trick_end', 'source': 'TRICK', 'dest': 'IDLE'},
                {'trigger': 'tackle', 'source': ['IDLE', 'RUN'], 'dest': 'TACKLE'},
                {'trigger': 'tackle_end', 'source': 'TACKLE', 'dest': 'IDLE'},
                {'trigger': 'guard', 'source': ['IDLE', 'RUN'], 'dest': 'GUARD'},
                {'trigger': 'guard_end', 'source': 'GUARD', 'dest': 'IDLE'},
                {'trigger': 'overhead', 'source': 'JUMP', 'dest': 'OVERHEAD'},
                {'trigger': 'overhead_end', 'source': 'OVERHEAD', 'dest': 'IDLE'},
                {'trigger': 'grow', 'source': ['IDLE', 'RUN'], 'dest': 'GROW'},
                {'trigger': 'grow_end', 'source': 'GROW', 'dest': 'IDLE'},
                {'trigger': 'fall', 'source': ['IDLE', 'RUN', 'KICK', 'POWER', 'SKILL_KICK'], 'dest': 'FALL'},
                # 필살 슛에 맞으면 점프 중이어도 넘어짐 (하드태클은 점프로 피할 수 있게 fall 과 따로 둠)
                {'trigger': 'knock_down', 'source': ['IDLE', 'RUN', 'KICK', 'POWER', 'SKILL_KICK', 'JUMP'], 'dest': 'FALL'},
                {'trigger': 'get_up', 'source': 'FALL', 'dest': 'IDLE'},
                {'trigger': 'kick_end', 'source': ['KICK', 'POWER', 'SKILL_KICK'], 'dest': 'IDLE'},
            ],
            initial='IDLE',
            auto_transitions=False,
            ignore_invalid_triggers=True,
        )

    def on_enter_IDLE(self):
        self.frame = 0

    def on_enter_JUMP(self):
        self.frame = 0
        self.vy = JUMP_SPEED_PPS

    def on_enter_KICK(self):
        self.frame = 0
        self.kick_hit = False

    def on_enter_TRICK(self):
        self.frame = 0
        self.trick_time = TRICK_TIME
        # 돌진 방향은 시작할 때 바라보던 쪽으로 고정 (도중에 방향키를 눌러도 돌아서지 않음)
        self.trick_dir = self.face_dir
        # 공을 발 앞에 붙여 몰고 가는 중인지 (트릭 도중 공에 닿으면 붙음)
        self.dribble = False

    def on_enter_TACKLE(self):
        self.frame = 0
        self.tackle_time = TACKLE_TIME
        # 태클 한 번에 공은 한 번만 쓸어 감
        self.kick_hit = False

    def on_enter_GUARD(self):
        self.frame = 0
        self.guard_time = GUARD_TIME
        # 한 번 쓸 때 이펙트와 게이지 터치는 한 번만
        self.kick_hit = False

    def on_enter_OVERHEAD(self):
        # 점프 중에 들어오므로 도약 칸(0~1)은 건너뛰고 몸 뒤집기부터
        self.frame = 2
        self.vy = OVERHEAD_HOP_SPEED_PPS
        # 누른 뒤 지난 시간 (칸을 고르는 데 씀)
        self.overhead_time = 0.0
        # 공을 보낼 방향은 누를 때 바라보던 쪽으로 고정 (도중에 방향키를 눌러도 바뀌지 않음)
        self.overhead_dir = self.face_dir
        # 아직 공중에 있는지, 착지 뒤 누워 있을 남은 시간
        self.overhead_landed = False
        self.overhead_land_time = OVERHEAD_LAND_TIME
        # 한 번 뛰어올라 공은 한 번만 참
        self.kick_hit = False

    def on_enter_GROW(self):
        self.frame = 0
        self.grow_time = 0.0
        # 기합 동작이 끝난 뒤부터 커진 채 지내는 시간
        self.giant_time = GROW_TIME + GIANT_TIME

    def on_enter_FALL(self):
        self.frame = 0
        self.fall_time = FALL_TIME
        # 땅에서 넘어지면 세로 속도 없음 (점프 중에 맞았으면 그 속도로 떨어지기 시작)
        if self.y <= 160:
            self.vy = 0

    def on_enter_POWER(self):
        self.frame = 0
        self.kick_hit = False

    def on_enter_SKILL_KICK(self):
        self.frame = 0
        self.kick_hit = False

    def handle_event(self, event):
        if event.type == SDL_KEYDOWN and event.key == SDLK_UP:
            self.jump()
            return

        if event.type == SDL_KEYDOWN and event.key == SDLK_z:
            self.use_skill()
            return

        if event.type == SDL_KEYDOWN and event.key == SDLK_SPACE:
            # 파워슛이나 필살 킥이 준비되어 있으면 그 킥, 아니면 보통 킥
            if self.power_shot:
                self.power_kick()
            elif self.skill_kick:
                self.skill_kick_start()
            else:
                self.kick()
            return

        # 방향키는 눌림 / 뗌을 기억해 두고 방향을 다시 계산함
        # (이전 화면에서 누른 키를 이 선수가 만들어진 뒤에 떼어도 방향이 거꾸로 꼬이지 않음)
        if event.type in (SDL_KEYDOWN, SDL_KEYUP) and event.key in (SDLK_LEFT, SDLK_RIGHT):
            pressed = event.type == SDL_KEYDOWN
            if event.key == SDLK_RIGHT:
                self.right_pressed = pressed
            else:
                self.left_pressed = pressed
            self.dir = int(self.right_pressed) - int(self.left_pressed)
        else:
            return

        if self.dir == 0:
            self.move_stop()
        else:
            self.face_dir = self.dir
            self.move_start()

    def update(self):
        self.touch_cooldown = max(self.touch_cooldown - game_framework.frame_time, 0)
        self.giant_time = max(self.giant_time - game_framework.frame_time, 0)

        if self.state == 'IDLE':
            self.frame = (self.frame + IDLE_FRAMES_PER_SECOND * game_framework.frame_time) % 4
        elif self.state == 'RUN':
            self.frame = (self.frame + self.run_frames_per_second * game_framework.frame_time) % 6
            self.x += self.dir * self.run_speed_pps * game_framework.frame_time
            self.x = clamp(50, self.x, 1280 - 50)
        elif self.state == 'JUMP':
            self.x += self.dir * self.run_speed_pps * game_framework.frame_time
            self.x = clamp(50, self.x, 1280 - 50)
            self.y += self.vy * game_framework.frame_time
            self.vy -= GRAVITY_PPS2 * game_framework.frame_time
            if self.vy > JUMP_SPEED_PPS * 0.5:
                self.frame = 1
            elif self.vy > JUMP_SPEED_PPS * 0.125:
                self.frame = 2
            elif self.vy > -JUMP_SPEED_PPS * 0.25:
                self.frame = 3
            else:
                self.frame = 4
            if self.y <= 160:
                self.y = 160
                self.land()
                if self.dir != 0:
                    self.move_start()
        elif self.state in ('KICK', 'POWER', 'SKILL_KICK'):
            self.frame += KICK_FRAMES_PER_SECOND * game_framework.frame_time
            # 필살 킥 줄은 6칸, 보통 킥과 파워슛 줄은 5칸
            last_frame = 6 if self.state == 'SKILL_KICK' else 5
            if self.frame >= last_frame:
                self.kick_end()
                if self.dir != 0:
                    self.move_start()
        elif self.state == 'TRICK':
            # 방향키와 상관없이 바라보는 쪽으로 달리기보다 빠르게 돌진 (상대를 뚫고 지나감)
            self.frame = (self.frame + TRICK_FRAMES_PER_SECOND * game_framework.frame_time) % 5
            self.face_dir = self.trick_dir
            self.x += self.face_dir * self.run_speed_pps * TRICK_SPEED_RATE * game_framework.frame_time
            self.x = clamp(50, self.x, 1280 - 50)
            self.trick_time -= game_framework.frame_time
            if self.trick_time <= 0:
                self.trick_end()
                # 끝나면 누르고 있던 방향키 쪽으로 다시 달림
                if self.dir != 0:
                    self.face_dir = self.dir
                    self.move_start()
        elif self.state == 'TACKLE':
            # 바라보는 방향으로 미끄러지며, 남은 시간에 비례해 점점 느려짐
            self.frame = min(self.frame + TACKLE_FRAMES_PER_SECOND * game_framework.frame_time, 3)
            speed = TACKLE_SPEED_PPS * self.tackle_time / TACKLE_TIME
            self.x += self.face_dir * speed * game_framework.frame_time
            self.x = clamp(50, self.x, 1280 - 50)
            self.tackle_time -= game_framework.frame_time
            if self.tackle_time <= 0:
                self.tackle_end()
                if self.dir != 0:
                    self.move_start()
        elif self.state == 'FALL':
            # 쓰러지는 4칸을 보여 준 뒤 마지막 칸(누운 모습)에서 멈춰 있음
            self.frame = min(self.frame + FALL_FRAMES_PER_SECOND * game_framework.frame_time, 3)
            # 공중에서 맞아 넘어졌으면 땅까지 떨어짐
            if self.y > 160:
                self.y += self.vy * game_framework.frame_time
                self.vy -= GRAVITY_PPS2 * game_framework.frame_time
                if self.y <= 160:
                    self.y, self.vy = 160, 0
            self.fall_time -= game_framework.frame_time
            if self.fall_time <= 0:
                self.get_up()
                if self.dir != 0:
                    self.move_start()
        elif self.state == 'OVERHEAD':
            self.update_overhead()
        elif self.state == 'GROW':
            # 제자리에서 힘을 주는 6칸을 한 번 보여 주고, 그동안 점점 커짐
            self.grow_time += game_framework.frame_time
            self.frame = min(self.grow_time / GROW_TIME * 6, 5)
            if self.grow_time >= GROW_TIME:
                self.grow_end()
                if self.dir != 0:
                    self.face_dir = self.dir
                    self.move_start()
        elif self.state == 'GUARD':
            # 팔을 벌려 보호막을 펼쳤다가 거두는 6칸을 한 번 보여 줌
            self.frame = min(self.frame + GUARD_FRAMES_PER_SECOND * game_framework.frame_time, 5)
            self.guard_time -= game_framework.frame_time
            if self.guard_time <= 0:
                self.guard_end()
                if self.dir != 0:
                    self.face_dir = self.dir
                    self.move_start()

    def update_overhead(self):
        # 오버헤드킥: 공중에서는 점프처럼 움직이고, 착지하면 잠깐 누워 있다가 일어남
        # 그동안 바라보는 쪽은 누를 때의 방향으로 유지 (그림도 공을 보낼 방향도 바뀌지 않음)
        self.face_dir = self.overhead_dir
        if self.overhead_landed:
            self.overhead_land_time -= game_framework.frame_time
            if self.overhead_land_time <= 0:
                self.overhead_end()
                if self.dir != 0:
                    self.face_dir = self.dir
                    self.move_start()
            return

        self.x += self.dir * self.run_speed_pps * game_framework.frame_time
        self.x = clamp(50, self.x, 1280 - 50)
        self.y += self.vy * game_framework.frame_time
        self.vy -= GRAVITY_PPS2 * game_framework.frame_time
        # 누른 뒤 지난 시간에 따라 칸을 고름: 몸 뒤집기(2) → 차기(3) → 등으로 떨어짐(4)
        self.overhead_time += game_framework.frame_time
        if self.overhead_time < OVERHEAD_FLIP_TIME:
            self.frame = 2
        elif self.overhead_time < OVERHEAD_FLIP_TIME + OVERHEAD_KICK_TIME:
            self.frame = 3
        else:
            self.frame = 4
        if self.y <= 160:
            # 등으로 착지해 누운 모습(5)
            self.y = 160
            self.frame = 5
            self.overhead_landed = True

    def release_arrow_keys(self):
        # 방향키를 모두 뗀 것으로 함 (일시정지 메뉴가 떠 있는 동안 뗀 키는 이 선수에게 오지 않기 때문)
        self.left_pressed = False
        self.right_pressed = False
        self.dir = 0
        self.move_stop()

    def reset(self, x, face_dir):
        # 득점 후 처음 자리로 돌아감
        # 하던 동작(태클, 넘어짐, 트릭스터, 킥 등)도 끝내고 서 있는 상태에서 다시 시작
        self.x, self.y = x, 160
        self.vy = 0
        # 몰고 가던 공도 놓음 (되돌린 공이 다시 밀려나지 않게 함)
        self.dribble = False
        # 거대화도 끝내고 원래 크기로
        self.giant_time = 0.0
        self.face_dir = face_dir
        self.frame = 0
        self.machine.set_state('IDLE')
        # 방향키를 누르고 있었다면 바로 달림
        if self.dir != 0:
            self.face_dir = self.dir
            self.move_start()

    def use_skill(self):
        # 게이지가 가득 찼을 때만 필살 스킬 사용, 사용하면 게이지는 0
        if self.gauge < GAUGE_MAX:
            return
        # 오버헤드킥은 점프 중에만, 파워슛과 필살 킥은 준비만 하는 것이라 언제든,
        # 나머지는 서 있거나 달릴 때만 나가므로 그 밖의 상태에서는 게이지를 쓰지 않음
        if self.char_type == 'aerial':
            if self.state != 'JUMP':
                return
        elif self.char_type not in ('power', 'curve', 'knuckle') and self.state not in ('IDLE', 'RUN'):
            return
        self.gauge = 0
        # 경기 화면이 컷인을 띄울 수 있게 알림 (경기 화면이 보고 나서 다시 False로)
        self.skill_used = True
        print(f'필살 스킬 사용 : {CHARACTER_TYPES[self.char_type]["skill"]}')
        if self.char_type == 'power':
            self.power_shot = True
        elif self.char_type in ('curve', 'knuckle'):
            self.skill_kick = True
        elif self.char_type == 'trickster':
            self.trick()
        elif self.char_type == 'defender':
            self.tackle()
        elif self.char_type == 'keeper':
            self.guard()
        elif self.char_type == 'aerial':
            self.overhead()
        elif self.char_type == 'giant':
            self.grow()

    def touch_ball(self):
        # 공을 건드리면 게이지 증가 (쿨다운 중이면 오르지 않음)
        if self.touch_cooldown == 0:
            self.add_gauge(GAUGE_TOUCH)
            self.touch_cooldown = TOUCH_COOLDOWN

    def add_gauge(self, amount):
        # 게이지를 올리되 최대값을 넘지 않게 함
        self.gauge = min(self.gauge + amount, GAUGE_MAX)

    def get_scale(self):
        # 지금 크기 배율: 기합 동안 점점 커지고, 커진 채 지내다가, 끝날 때 원래 크기로 줄어듦
        if self.state == 'GROW':
            return 1 + (GIANT_SCALE - 1) * min(self.grow_time / GROW_TIME, 1.0)
        if self.giant_time > 0:
            return 1 + (GIANT_SCALE - 1) * min(self.giant_time / SHRINK_TIME, 1.0)
        return 1.0

    def scaled(self, dx, dy):
        # 몸 중심 기준 위치 (dx, dy)를 크기 배율에 맞게 바꿈 (발끝 y - 80을 기준으로 커져서 발은 바닥에 붙어 있음)
        scale = self.get_scale()
        return self.x + dx * scale, self.y - 80 + (dy + 80) * scale

    def get_head(self):
        scale = self.get_scale()
        if self.state == 'RUN':
            return *self.scaled(self.face_dir * 16, 39), 30 * scale
        return *self.scaled(self.face_dir * 2, 39), 30 * scale

    def get_guard_circle(self):
        # 철벽 방어 보호막 원 (중심 x, 중심 y, 반지름)
        return self.x, self.y + GUARD_OFFSET_Y, GUARD_RADIUS

    def get_overhead_foot(self):
        # 오버헤드킥으로 몸을 뒤집었을 때 머리 위로 올라간 발 (중심 x, 중심 y, 반지름)
        return self.x - self.face_dir * OVERHEAD_FOOT_X, self.y + OVERHEAD_FOOT_Y, OVERHEAD_FOOT_RADIUS

    def get_bb(self):
        # 몸통 영역 (머리 원 아래부터 발끝까지): 왼쪽, 아래, 오른쪽, 위 (거대화 중에는 커짐)
        left, bottom = self.scaled(-18, -80)
        right, top = self.scaled(18, 10)
        return left, bottom, right, top

    def get_tackle_bb(self):
        # 하드태클로 뻗은 다리 영역 (바닥 가까이, 바라보는 쪽 앞): 왼쪽, 아래, 오른쪽, 위
        if self.face_dir == 1:
            return self.x - 20, self.y - 80, self.x + 75, self.y - 30
        return self.x - 75, self.y - 80, self.x + 20, self.y - 30

    def get_foot(self):
        return *self.scaled(self.face_dir * 37, -22), 20 * self.get_scale()

    def draw(self):
        flip = '' if self.face_dir == 1 else 'h'
        # 오버헤드킥은 골대를 등지고 뒤로 넘어지며 머리 위로 공을 넘기므로,
        # 공을 보내는 쪽(바라보는 쪽)의 반대를 보게 그림을 뒤집음
        if self.state == 'OVERHEAD':
            flip = 'h' if self.face_dir == 1 else ''
        # 시트에서 지금 상태의 줄 (위에서부터 센 번호)
        # pico2d는 이미지 아래쪽이 y = 0이므로, 시트 줄 수에서 거꾸로 세어 clip 위치를 구함
        # (기존 3종은 8줄, 신규 2종은 자기 필살기 줄이 하나 더 있는 9줄이라 줄 수를 이미지 높이로 계산)
        row = STATE_ROWS[self.state]
        sheet_rows = self.image.h // 256
        # 거대화 중에는 발끝을 바닥에 둔 채 크게 그림
        scale = self.get_scale()
        self.image.clip_composite_draw(int(self.frame) * 256, (sheet_rows - 1 - row) * 256, 256, 256,
                                       0, flip, self.x, self.y + 80 * (scale - 1), 160 * scale, 160 * scale)

        # 충돌 확인용 표시 (F1로 켰을 때만)
        if not debug_view.show_bounding:
            return
        draw_debug_circle(self.get_head())
        draw_rectangle(*self.get_bb())
        if self.state in ('KICK', 'POWER', 'SKILL_KICK'):
            draw_debug_circle(self.get_foot())
        if self.state == 'OVERHEAD' and int(self.frame) == 3:
            draw_debug_circle(self.get_overhead_foot())
        if self.state == 'TACKLE':
            draw_rectangle(*self.get_tackle_bb())
        if self.state == 'GUARD':
            draw_debug_circle(self.get_guard_circle())
