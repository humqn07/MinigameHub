import random
import time
import numpy as np
import streamlit as st
import data_manager as dm

# 테트리스 보드 규격, 타일 크기, 목표 점수 및 줄 삭제 배점 상수
ROWS = 20
COLS = 10
CELL_PX = 28
MINI_PX = 18
GOAL_SCORE = 1000
LINE_SCORES = {1: 100, 2: 300, 3: 500, 4: 800}

# 회전 충돌 시 순차 시도하는 Wall Kick 보정 오프셋 (dr, dc)
KICK_OFFSETS = [(0, 0), (0, -1), (0, 1), (0, -2), (0, 2), (-1, 0)]

# 7종 테트로미노 정의 (ID 1~7, 회전 박스 크기, 초기 상대 좌표, RGB 색상)
PIECES = {
    "I": {"id": 1, "box": 4, "cells": [(1, 0), (1, 1), (1, 2), (1, 3)], "rgb": (6, 182, 212)},
    "O": {"id": 2, "box": 2, "cells": [(0, 0), (0, 1), (1, 0), (1, 1)], "rgb": (234, 179, 8)},
    "T": {"id": 3, "box": 3, "cells": [(0, 1), (1, 0), (1, 1), (1, 2)], "rgb": (168, 85, 247)},
    "S": {"id": 4, "box": 3, "cells": [(0, 1), (0, 2), (1, 0), (1, 1)], "rgb": (34, 197, 94)},
    "Z": {"id": 5, "box": 3, "cells": [(0, 0), (0, 1), (1, 1), (1, 2)], "rgb": (239, 68, 68)},
    "J": {"id": 6, "box": 3, "cells": [(0, 0), (1, 0), (1, 1), (1, 2)], "rgb": (59, 130, 246)},
    "L": {"id": 7, "box": 3, "cells": [(0, 2), (1, 0), (1, 1), (1, 2)], "rgb": (249, 115, 22)},
}
ID_TO_RGB = {info["id"]: info["rgb"] for info in PIECES.values()}


# 20×10 빈 보드(모든 칸 0)를 생성
def make_board() -> list[list[int]]:
    return [[0] * COLS for _ in range(ROWS)]


# 7종 테트로미노를 무작위로 섞은 7-Bag 리스트를 생성
def make_bag() -> list[str]:
    bag = list(PIECES.keys())
    random.shuffle(bag)
    return bag


# 테트리스 전용 세션 상태(tet_*)를 초기화
def init_state():
    if "game_data" not in st.session_state:
        st.session_state.game_data = dm.load_data()

    defaults = {
        "tet_board": make_board(),
        "tet_piece": None,
        "tet_queue": make_bag() + make_bag(),
        "tet_hold": None,
        "tet_hold_used": False,
        "tet_score": 0,
        "tet_lines": 0,
        "tet_level": 1,
        "tet_start_lv": 1,
        "tet_combo": -1,
        "tet_max_combo": 0,
        "tet_tetrises": 0,
        "tet_b2b": False,
        "tet_running": False,
        "tet_paused": False,
        "tet_over": False,
        "tet_saved": False,
        "tet_sync": False,
        "tet_drop_at": 0.0,
        "tet_locks": 0,
        "tet_msg": "게임 시작 버튼을 눌러 플레이하세요!",
        "tet_logs": [],
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


# 게임이 일시정지나 종료 없이 진행 중인지 반환
def is_active() -> bool:
    return bool(
        st.session_state.tet_running
        and not st.session_state.tet_paused
        and not st.session_state.tet_over
        and st.session_state.tet_piece is not None
    )


# 현재 레벨에 따른 자동 중력 낙하 간격(초)을 반환
def drop_delay(level: int) -> float:
    return max(0.20, 0.80 - (level - 1) * 0.065)


# 블록의 4개 칸이 경계 안에 있고 기존 블록과 충돌하지 않는지 O(1) 검사
def can_place(board: list[list[int]], cells: list[tuple[int, int]], row: int, col: int) -> bool:
    for dr, dc in cells:
        nr, nc = row + dr, col + dc
        if nc < 0 or nc >= COLS or nr >= ROWS:
            return False
        if nr >= 0 and board[nr][nc] != 0:
            return False
    return True


# N×N 바운딩 박스 좌표를 시계/반시계 90도 회전
def rotate_cells(cells: list[tuple[int, int]], box: int, clockwise: bool = True) -> list[tuple[int, int]]:
    if clockwise:
        return [(c, box - 1 - r) for r, c in cells]
    return [(box - 1 - c, r) for r, c in cells]


# 회전 후 충돌 시 KICK_OFFSETS 후보를 순차 적용해 보정 위치 반환
def try_kick(
    board: list[list[int]],
    cells: list[tuple[int, int]],
    box: int,
    row: int,
    col: int,
    clockwise: bool = True,
) -> tuple[list[tuple[int, int]], int, int, bool]:
    rot = rotate_cells(cells, box, clockwise=clockwise)
    for dr, dc in KICK_OFFSETS:
        if can_place(board, rot, row + dr, col + dc):
            return rot, row + dr, col + dc, True
    return cells, row, col, False


# 현재 블록이 충돌 직전까지 내려갈 수 있는 고스트 착지 행을 탐색
def ghost_row(board: list[list[int]], cells: list[tuple[int, int]], row: int, col: int) -> int:
    gr = row
    while can_place(board, cells, gr + 1, col):
        gr += 1
    return gr


# 꽉 찬 가로줄을 제거하고 삭제 줄 수만큼 상단에 빈 행을 보충
def clear_lines(board: list[list[int]]) -> tuple[list[list[int]], int]:
    remain = [r for r in board if any(v == 0 for v in r)]
    cleared = ROWS - len(remain)
    return [[0] * COLS for _ in range(cleared)] + remain, cleared


# 삭제 줄 수, 레벨, 연속 콤보, Back-to-Back 테트리스 보너스를 합산
def calc_score(cleared: int, level: int, combo: int = 0, b2b: bool = False) -> int:
    if cleared <= 0:
        return 0
    pts = LINE_SCORES.get(cleared, 800) * level
    if cleared == 4 and b2b:
        pts = int(pts * 1.5)
    return pts + max(0, combo) * 50 * level


# 게임 오버 확정 후 중복 없이 JSON 전적과 세션 기록에 저장
def end_game():
    st.session_state.tet_running = False
    st.session_state.tet_paused = False
    st.session_state.tet_over = True

    if not st.session_state.tet_saved:
        score = int(st.session_state.tet_score)
        is_win = score >= GOAL_SCORE
        dm.record_game_result("tetris", is_win=is_win, score=score, lower_is_better=False)
        st.session_state.tet_saved = True
        st.session_state.tet_sync = True
        st.session_state.tet_logs.append({
            "회차": f"{len(st.session_state.tet_logs) + 1}판",
            "점수": f"{score:,}점",
            "삭제 줄": f"{st.session_state.tet_lines}줄",
            "도달 레벨": f"Lv.{st.session_state.tet_level}",
            "최대 콤보": f"{st.session_state.tet_max_combo}연속",
            "테트리스": f"{st.session_state.tet_tetrises}회",
            "결과": "🏆 승리" if is_win else "💥 목표 미달",
        })


# 7-Bag 큐에서 새 블록을 꺼내 상단에 배치하고 충돌 시 게임 종료
def spawn_piece(kind: str | None = None) -> bool:
    while len(st.session_state.tet_queue) < 7:
        st.session_state.tet_queue.extend(make_bag())

    kind = kind or st.session_state.tet_queue.pop(0)
    info = PIECES[kind]
    piece = {
        "kind": kind,
        "id": info["id"],
        "box": info["box"],
        "cells": list(info["cells"]),
        "row": -1 if kind == "I" else 0,
        "col": (COLS - info["box"]) // 2,
    }
    st.session_state.tet_piece = piece
    st.session_state.tet_drop_at = time.time()
    st.session_state.tet_locks = 0

    if not can_place(st.session_state.tet_board, piece["cells"], piece["row"], piece["col"]):
        end_game()
        return False
    return True


# 보드와 점수를 초기화하고 새 테트리스 판을 시작
def start_game():
    st.session_state.tet_board = make_board()
    st.session_state.tet_queue = make_bag() + make_bag()
    st.session_state.tet_hold = None
    st.session_state.tet_hold_used = False
    st.session_state.tet_score = 0
    st.session_state.tet_lines = 0
    st.session_state.tet_level = st.session_state.tet_start_lv
    st.session_state.tet_combo = -1
    st.session_state.tet_max_combo = 0
    st.session_state.tet_tetrises = 0
    st.session_state.tet_b2b = False
    st.session_state.tet_running = True
    st.session_state.tet_paused = False
    st.session_state.tet_over = False
    st.session_state.tet_saved = False
    st.session_state.tet_sync = False
    st.session_state.tet_msg = "블록을 쌓아 가로줄을 완성하세요!"
    spawn_piece()


# 진행 중 게임의 일시정지 상태를 전환
def toggle_pause():
    if st.session_state.tet_running and not st.session_state.tet_over:
        st.session_state.tet_paused = not st.session_state.tet_paused
        st.session_state.tet_drop_at = time.time()


# 현재 블록을 보드에 고정하고 줄 삭제·점수·레벨업을 반영
def lock_piece():
    piece = st.session_state.tet_piece
    board = st.session_state.tet_board
    for dr, dc in piece["cells"]:
        nr, nc = piece["row"] + dr, piece["col"] + dc
        if 0 <= nr < ROWS and 0 <= nc < COLS:
            board[nr][nc] = piece["id"]

    new_board, cleared = clear_lines(board)
    st.session_state.tet_board = new_board

    if cleared > 0:
        st.session_state.tet_combo += 1
        st.session_state.tet_max_combo = max(st.session_state.tet_max_combo, st.session_state.tet_combo)
        pts = calc_score(cleared, st.session_state.tet_level, st.session_state.tet_combo, st.session_state.tet_b2b)
        if cleared == 4:
            st.session_state.tet_tetrises += 1
            tag = "⚡ B2B TETRIS!" if st.session_state.tet_b2b else "🔥 TETRIS!"
            st.session_state.tet_b2b = True
        else:
            tag = f"✨ {cleared}줄 삭제!"
            st.session_state.tet_b2b = False
        if st.session_state.tet_combo > 0:
            tag += f" ({st.session_state.tet_combo}콤보)"

        st.session_state.tet_score += pts
        st.session_state.tet_lines += cleared
        start_lv = st.session_state.tet_start_lv
        st.session_state.tet_level = max(start_lv, start_lv + st.session_state.tet_lines // 10)
        st.session_state.tet_msg = f"{tag} +{pts:,}점"
    else:
        st.session_state.tet_combo = -1

    st.session_state.tet_hold_used = False
    spawn_piece()


# 바닥 접촉 상태에서 이동/회전 시 최대 4회까지 착지 유예 시간을 연장
def extend_lock(piece: dict):
    on_floor = not can_place(st.session_state.tet_board, piece["cells"], piece["row"] + 1, piece["col"])
    if on_floor and st.session_state.tet_locks < 4:
        st.session_state.tet_locks += 1
        st.session_state.tet_drop_at = time.time()


# 현재 블록을 좌(-1) 또는 우(+1)로 이동
def move_piece(dc: int):
    if not is_active():
        return
    p = st.session_state.tet_piece
    if can_place(st.session_state.tet_board, p["cells"], p["row"], p["col"] + dc):
        p["col"] += dc
        extend_lock(p)


# 현재 블록을 90도 회전하고 필요 시 Wall Kick 보정
def rotate_piece(clockwise: bool = True):
    if not is_active():
        return
    p = st.session_state.tet_piece
    if p["kind"] == "O":
        return
    cells, nr, nc, ok = try_kick(st.session_state.tet_board, p["cells"], p["box"], p["row"], p["col"], clockwise)
    if ok:
        p["cells"], p["row"], p["col"] = cells, nr, nc
        extend_lock(p)


# 현재 블록을 아래로 1칸 내리거나 바닥이면 즉시 고정
def soft_drop():
    if not is_active():
        return
    p = st.session_state.tet_piece
    if can_place(st.session_state.tet_board, p["cells"], p["row"] + 1, p["col"]):
        p["row"] += 1
        st.session_state.tet_score += 1
        st.session_state.tet_drop_at = time.time()
        st.session_state.tet_locks = 0
    else:
        lock_piece()


# 현재 블록을 고스트 위치까지 즉시 낙하해 고정
def hard_drop():
    if not is_active():
        return
    p = st.session_state.tet_piece
    gr = ghost_row(st.session_state.tet_board, p["cells"], p["row"], p["col"])
    st.session_state.tet_score += max(0, gr - p["row"]) * 2
    p["row"] = gr
    lock_piece()


# 현재 블록을 보관함(Hold)과 1턴당 1회 교체
def hold_piece():
    if not is_active() or st.session_state.tet_hold_used:
        return
    cur = st.session_state.tet_piece["kind"]
    prev = st.session_state.tet_hold
    st.session_state.tet_hold = cur
    spawn_piece(prev)
    st.session_state.tet_hold_used = True


# 경과 시간이 낙하 주기에 도달하면 블록을 자동으로 1칸 낙하
def step_gravity():
    if not is_active():
        return
    now = time.time()
    if now - st.session_state.tet_drop_at < drop_delay(st.session_state.tet_level):
        return
    p = st.session_state.tet_piece
    if can_place(st.session_state.tet_board, p["cells"], p["row"] + 1, p["col"]):
        p["row"] += 1
        st.session_state.tet_drop_at = now
        st.session_state.tet_locks = 0
    else:
        lock_piece()


# NumPy RGB 배열의 지정 좌표에 입체 블록 또는 고스트 윤곽선 타일을 그림
def draw_tile(img: np.ndarray, x: int, y: int, size: int, rgb: tuple[int, int, int], ghost: bool = False):
    if x < 0 or y < 0 or y + size > img.shape[0] or x + size > img.shape[1]:
        return
    if ghost:
        img[y + 2 : y + 4, x + 2 : x + size - 2] = rgb
        img[y + size - 4 : y + size - 2, x + 2 : x + size - 2] = rgb
        img[y + 2 : y + size - 2, x + 2 : x + 4] = rgb
        img[y + 2 : y + size - 2, x + size - 4 : x + size - 2] = rgb
        return

    hi = tuple(min(255, c + 45) for c in rgb)
    lo = tuple(max(0, c - 45) for c in rgb)
    img[y + 1 : y + size - 1, x + 1 : x + size - 1] = rgb
    img[y + 1 : y + 4, x + 1 : x + size - 1] = hi
    img[y + 1 : y + size - 1, x + 1 : x + 4] = hi
    img[y + size - 4 : y + size - 1, x + 1 : x + size - 1] = lo
    img[y + 1 : y + size - 1, x + size - 4 : x + size - 1] = lo


# 현재 20×10 보드, 고스트 피스, 낙하 블록을 NumPy RGB 이미지로 렌더링
def board_img() -> np.ndarray:
    img = np.full((ROWS * CELL_PX, COLS * CELL_PX, 3), (15, 23, 42), dtype=np.uint8)
    img[::CELL_PX, :] = (30, 41, 59)
    img[:, ::CELL_PX] = (30, 41, 59)

    board = st.session_state.tet_board
    for r in range(ROWS):
        for c in range(COLS):
            if board[r][c]:
                draw_tile(img, c * CELL_PX, r * CELL_PX, CELL_PX, ID_TO_RGB[board[r][c]])

    p = st.session_state.tet_piece
    if p is not None:
        rgb = PIECES[p["kind"]]["rgb"]
        gr = ghost_row(board, p["cells"], p["row"], p["col"])
        for dr, dc in p["cells"]:
            nr, nc = gr + dr, p["col"] + dc
            if 0 <= nr < ROWS and 0 <= nc < COLS:
                draw_tile(img, nc * CELL_PX, nr * CELL_PX, CELL_PX, rgb, ghost=True)
        for dr, dc in p["cells"]:
            nr, nc = p["row"] + dr, p["col"] + dc
            if 0 <= nr < ROWS and 0 <= nc < COLS:
                draw_tile(img, nc * CELL_PX, nr * CELL_PX, CELL_PX, rgb, ghost=False)

    img[:2, :] = (71, 85, 105)
    img[-2:, :] = (71, 85, 105)
    img[:, :2] = (71, 85, 105)
    img[:, -2:] = (71, 85, 105)
    return img


# HOLD 또는 NEXT 블록 목록을 작은 NumPy RGB 미리보기 이미지로 렌더링
def mini_img(kinds: list[str | None], rows_box: int = 4, dimmed: bool = False) -> np.ndarray:
    w, h = 6 * MINI_PX, rows_box * MINI_PX
    img = np.full((h, w, 3), (15, 23, 42), dtype=np.uint8)

    slot_h = h // max(1, len(kinds))
    for idx, kind in enumerate(kinds):
        if not kind or kind not in PIECES:
            continue
        info = PIECES[kind]
        cells = info["cells"]
        min_r = min(r for r, _ in cells)
        max_r = max(r for r, _ in cells)
        min_c = min(c for _, c in cells)
        max_c = max(c for _, c in cells)

        pw = (max_c - min_c + 1) * MINI_PX
        ph = (max_r - min_r + 1) * MINI_PX
        sx = (w - pw) // 2
        sy = idx * slot_h + (slot_h - ph) // 2
        rgb = tuple(int(c * 0.45) for c in info["rgb"]) if dimmed else info["rgb"]
        for r, c in cells:
            draw_tile(img, sx + (c - min_c) * MINI_PX, sy + (r - min_r) * MINI_PX, MINI_PX, rgb)

    img[:1, :] = (51, 65, 85)
    img[-1:, :] = (51, 65, 85)
    img[:, :1] = (51, 65, 85)
    img[:, -1:] = (51, 65, 85)
    return img


# main.py에서 호출되는 테트리스 진입점 함수
def run():
    init_state()

    st.header("🧱 11. 테트리스 (Tetris)")
    st.caption(
        f"방향키(← → ↑ ↓)·Space 단축키 또는 조작 버튼으로 블록을 쌓아 **{GOAL_SCORE:,}점 이상** 달성 시 승리! "
        "게임 종료 시 전적이 자동 저장됩니다."
    )

    rec = st.session_state.game_data.get("summary", {}).get("tetris", {})
    played = rec.get("played", 0)
    wins = rec.get("wins", 0)
    best = rec.get("best_score")
    rate = (wins / played * 100.0) if played > 0 else 0.0

    c1, c2, c3, c4 = st.columns([1, 1, 1, 1.1])
    c1.metric("🎮 누적 플레이", f"{played}판")
    c2.metric("🏆 승리 (1,000점↑)", f"{wins}승", f"승률 {rate:.1f}%")
    c3.metric("👑 최고 점수", f"{int(best):,}점" if best is not None else "기록 없음")
    with c4:
        st.session_state.tet_start_lv = st.selectbox(
            "⚡ 시작 레벨",
            options=list(range(1, 11)),
            index=st.session_state.tet_start_lv - 1,
            format_func=lambda lv: f"Lv.{lv}",
            disabled=is_active(),
        )

    st.divider()
    tick = 0.25 if is_active() else None

    # 진행 중일 때만 0.25초 주기로 fragment를 갱신해 자동 낙하와 조작을 처리
    @st.fragment(run_every=tick)
    def show_panel():
        step_gravity()
        if st.session_state.tet_sync:
            st.session_state.tet_sync = False
            st.rerun()

        active = is_active()
        col_l, col_m, col_r = st.columns([1.05, 1.45, 1.35])

        with col_l:
            with st.container(border=True):
                st.markdown("**📦 HOLD (단축키 H)**")
                st.image(mini_img([st.session_state.tet_hold], 4, st.session_state.tet_hold_used), width=115)

            with st.container(border=True):
                st.metric("점수 (SCORE)", f"{st.session_state.tet_score:,}점", f"목표 {GOAL_SCORE:,}점")
                m1, m2 = st.columns(2)
                m1.metric("줄", f"{st.session_state.tet_lines}줄")
                m2.metric("레벨", f"Lv.{st.session_state.tet_level}")
                st.caption(
                    f"콤보: **{max(0, st.session_state.tet_combo)}** · "
                    f"테트리스: **{st.session_state.tet_tetrises}회**"
                )

            start_lbl = "🔄 새 게임 시작" if (st.session_state.tet_running or st.session_state.tet_over) else "▶️ 게임 시작"
            if st.button(start_lbl, key="tet_btn_start", type="primary", width="stretch"):
                start_game()
                st.rerun()

            pause_lbl = "▶️ 계속하기 (P)" if st.session_state.tet_paused else "⏸️ 일시정지 (P)"
            if st.button(
                pause_lbl,
                key="tet_btn_pause",
                shortcut="P",
                disabled=not st.session_state.tet_running or st.session_state.tet_over,
                width="stretch",
            ):
                toggle_pause()
                st.rerun()

        with col_m:
            with st.container(border=True):
                st.image(board_img(), width=280)
                if st.session_state.tet_over:
                    sc = st.session_state.tet_score
                    summary = f"최종 **{sc:,}점** ({st.session_state.tet_lines}줄 · Lv.{st.session_state.tet_level}) — JSON 저장 완료!"
                    st.success(f"🎉 승리 달성! {summary}") if sc >= GOAL_SCORE else st.warning(f"🏁 게임 종료! {summary}")
                elif st.session_state.tet_paused:
                    st.info("⏸️ 일시정지 중입니다. P 키 또는 [계속하기]를 누르세요.")
                elif not st.session_state.tet_running:
                    st.info("▶️ [게임 시작] 버튼을 눌러 테트리스를 시작하세요!")
                else:
                    st.caption(f"💡 {st.session_state.tet_msg}")

        with col_r:
            with st.container(border=True):
                st.markdown("**🔮 NEXT (다음 블록)**")
                st.image(mini_img(st.session_state.tet_queue[:3], 10), width=115)

            with st.container(border=True):
                st.markdown("**🎮 조작 패드 (키보드 지원)**")
                r1 = st.columns(3)
                r1[0].button("↺ 역회전", key="tet_rot_ccw", shortcut="Z", on_click=rotate_piece, args=(False,), disabled=not active, width="stretch")
                r1[1].button("↻ 회전", key="tet_rot_cw", shortcut="Up", on_click=rotate_piece, args=(True,), disabled=not active, width="stretch")
                r1[2].button("📦 홀드", key="tet_hold_btn", shortcut="H", on_click=hold_piece, disabled=not active or st.session_state.tet_hold_used, width="stretch")

                r2 = st.columns(3)
                r2[0].button("◀ 왼쪽", key="tet_left", shortcut="Left", on_click=move_piece, args=(-1,), disabled=not active, width="stretch")
                r2[1].button("▼ 내리기", key="tet_down", shortcut="Down", on_click=soft_drop, disabled=not active, width="stretch")
                r2[2].button("▶ 오른쪽", key="tet_right", shortcut="Right", on_click=move_piece, args=(1,), disabled=not active, width="stretch")

                st.button("⏬ 하드 드롭 (즉시 착지)", key="tet_hard", shortcut="Space", type="primary", on_click=hard_drop, disabled=not active, width="stretch")
                st.caption("← → 이동 · ↑ 회전 · Z 역회전 · ↓ 내리기 · Space 하드드롭 · H 홀드 · P 일시정지")

    show_panel()

    if st.session_state.tet_logs:
        with st.expander(f"📋 이번 세션 플레이 기록 ({len(st.session_state.tet_logs)}판)", expanded=st.session_state.tet_over):
            st.table(st.session_state.tet_logs[::-1])


if __name__ == "__main__":
    st.set_page_config(page_title="테트리스 (Tetris)", page_icon="🧱", layout="wide")
    run()
