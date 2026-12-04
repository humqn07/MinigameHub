import random  # 백트래킹 후보 숫자 섞기 및 힌트 칸 무작위 선택용 기본 모듈
import time  # 클리어 최단 시간 측정 및 경과 시간 계산용 기본 모듈
import numpy as np  # 보드 배열 처리 및 수치 연산 보조용 라이브러리
import streamlit as st  # 웹 UI 및 인터랙티브 위젯 구성을 위한 스트림릿 라이브러리
import data_manager as dm  # 프로젝트 공용 JSON 전적 기록 관리 모듈

# ==============================================================================
# [비트마스크 연산용 상수 (1~9 숫자 고속 후보 탐색)]
# ==============================================================================
# 숫자 1~9에 해당하는 9개 비트가 모두 켜진 마스크 (이진수 1111111110 = 1022)
ALL_DIGITS_MASK = 0b1111111110

# 0~1023 정수에 켜져 있는 비트 개수를 O(1) 속도로 조회하기 위한 사전 계산 테이블
BIT_COUNT = tuple(bin(i).count("1") for i in range(1024))

# ==============================================================================
# [게임 모드 및 5단계 난이도 설정 상수 (모든 보드 표준 9x9 통일)]
# ==============================================================================
DIFFICULTIES = [
    "이지 (Easy)",
    "노말 (Normal)",
    "하드 (Hard)",
    "익스트림 (Extreme)",
    "위대한 도전 (Grand Challenge)",
]

# 모드 1: 사무라이 스도쿠 (표준 9x9 정통 스도쿠 기반, 최대 15x15 격자 제한)
SAMURAI_CONFIG = {
    "이지 (Easy)": {
        "boards": [(0, 0)],
        "size": 9,
        "blank_ratio": 0.32,
        "desc": "단일 9x9 보드 (1판) / 전체 격자 9x9 / 빈칸 약 32%",
    },
    "노말 (Normal)": {
        "boards": [(0, 0)],
        "size": 9,
        "blank_ratio": 0.48,
        "desc": "단일 9x9 보드 (1판) / 전체 격자 9x9 / 빈칸 약 48%",
    },
    "하드 (Hard)": {
        "boards": [(0, 0), (6, 6)],
        "size": 15,
        "blank_ratio": 0.40,
        "desc": "트윈 9x9 스도쿠 (2판 대각선 연결, 중앙 3x3 박스 1곳 공유) / 전체 15x15 / 빈칸 약 40%",
    },
    "익스트림 (Extreme)": {
        # (0, 6) 코너 보드를 먼저 배치해 (0, 0)과 (6, 6) 보드가 모서리를 공유하며 자연스럽게 이어지게 합니다.
        "boards": [(0, 6), (0, 0), (6, 6)],
        "size": 15,
        "blank_ratio": 0.42,
        "desc": "트리플 9x9 스도쿠 (3판 ㄱ자 연결, 모서리 3x3 박스 공유) / 전체 15x15 / 빈칸 약 42%",
    },
    "위대한 도전 (Grand Challenge)": {
        "boards": [(0, 0), (0, 6), (6, 0), (6, 6)],
        "size": 15,
        "blank_ratio": 0.44,
        "desc": "쿼드 사무라이 9x9 스도쿠 (4판 사각 연결, 15x15 빈틈없이 결합) / 빈칸 약 44%",
    },
}

# 모드 2: 스테이지 릴레이 스도쿠 (표준 9x9 정통 스도쿠 연속 클리어)
RELAY_CONFIG = {
    "이지 (Easy)": {"stages": 1, "blanks": 25, "desc": "총 1판 클리어 / 판당 빈칸 25개"},
    "노말 (Normal)": {"stages": 1, "blanks": 40, "desc": "총 1판 클리어 / 판당 빈칸 40개"},
    "하드 (Hard)": {"stages": 2, "blanks": 42, "desc": "총 2판 연속 클리어 / 판당 빈칸 42개"},
    "익스트림 (Extreme)": {"stages": 3, "blanks": 45, "desc": "총 3판 연속 클리어 / 판당 빈칸 45개"},
    "위대한 도전 (Grand Challenge)": {"stages": 5, "blanks": 48, "desc": "총 5판 연속 클리어 / 판당 빈칸 48개"},
}


# ==============================================================================
# [전적 저장 연동 함수]
# ==============================================================================
def record_sudoku_result(is_clear: bool, elapsed_sec: float = None):
    """
    게임이 클리어되거나 목숨 3회 소진으로 종료될 때 data_manager에 전적을 기록하는 함수입니다.
    data_manager.py의 기본 키 목록에 'sudoku'가 없더라도 오류가 나지 않도록
    저장소 내부에 'sudoku' 요약 항목을 안전하게 먼저 확인한 뒤 record_game_result()를 호출합니다.
    """
    data = dm.load_data()
    if "sudoku" not in data.get("summary", {}):
        data.setdefault("summary", {})["sudoku"] = {
            "played": 0,
            "wins": 0,
            "best_score": None,
        }
        dm.save_data(data)

    # 승리 시에는 경과 시간(초, 소수점 1자리)을 기록하고, 실패 시에는 None을 전달합니다.
    final_score = round(elapsed_sec, 1) if (is_clear and elapsed_sec is not None) else None
    dm.record_game_result(
        game_key="sudoku",
        is_win=is_clear,
        score=final_score,
        lower_is_better=True,
    )


# ==============================================================================
# [표준 9x9 단일 및 15x15 사무라이 스도쿠 고속 백트래킹 엔진]
# ==============================================================================
def get_samurai_metadata(boards: list):
    """
    연결된 9x9 보드들의 시작 좌표 목록을 받아
    1) 실제 보드에 속하는 모든 유효 좌표 목록(active_cells)
    2) 각 좌표가 어느 보드의 어떤 (행, 열, 박스)에 속하는지 매핑 정보(cell_refs)
    3) 3x3 박스별 보드 겹침 횟수(box_overlap_count)
    를 미리 계산해 반환하는 함수입니다.
    """
    active_set = set()
    cell_refs = {}
    box_overlap_count = {}

    for b_idx, (r0, c0) in enumerate(boards):
        # 현재 9x9 보드를 구성하는 9개의 3x3 박스 위치를 등록해 겹침 횟수를 셉니다.
        for br in range(3):
            for bc in range(3):
                macro_coord = ((r0 // 3) + br, (c0 // 3) + bc)
                box_overlap_count[macro_coord] = box_overlap_count.get(macro_coord, 0) + 1

        # 9x9 보드의 81개 칸을 전체 격자 좌표로 변환해 소속 정보를 저장합니다.
        for lr in range(9):
            for lc in range(9):
                gr, gc = r0 + lr, c0 + lc
                lb = (lr // 3) * 3 + (lc // 3)
                active_set.add((gr, gc))
                cell_refs.setdefault((gr, gc), []).append((b_idx, lr, lc, lb))

    return sorted(active_set), cell_refs, box_overlap_count


def solve_9x9_subgrid_random(sub_grid: list, node_budget: list = None) -> bool:
    """
    이미 일부 칸(겹치는 3x3 박스 등)이 채워져 있을 수 있는 단일 9x9 보드를
    비트마스크 + 최소 잔여 값(MRV) 백트래킹으로 무작위 완성하는 고속 함수입니다.
    """
    if node_budget is None:
        node_budget = [4000]

    row_mask = [0] * 9
    col_mask = [0] * 9
    box_mask = [0] * 9
    empty_cells = []

    # 현재 보드의 초기 숫자를 비트마스크에 반영하고 빈칸 목록을 수집합니다.
    for r in range(9):
        for c in range(9):
            val = sub_grid[r][c]
            b = (r // 3) * 3 + (c // 3)
            if val != 0:
                bit = 1 << val
                # 초기 겹침 상태에 모순이 있는지 점검합니다.
                if (row_mask[r] & bit) or (col_mask[c] & bit) or (box_mask[b] & bit):
                    return False
                row_mask[r] |= bit
                col_mask[c] |= bit
                box_mask[b] |= bit
            else:
                empty_cells.append((r, c, b))

    def backtrack() -> bool:
        """비트마스크를 이용해 후보가 가장 적은 빈칸부터 채워 나가는 내부 재귀 함수입니다."""
        if node_budget[0] <= 0:
            return False
        node_budget[0] -= 1

        best_idx = -1
        best_avail = 0
        best_count = 10

        # 빈칸 중 들어갈 수 있는 숫자 후보 개수가 가장 적은 칸을 찾습니다(MRV 휴리스틱).
        for idx, (r, c, b) in enumerate(empty_cells):
            if sub_grid[r][c] == 0:
                avail = ALL_DIGITS_MASK & ~(row_mask[r] | col_mask[c] | box_mask[b])
                cnt = BIT_COUNT[avail]
                if cnt == 0:
                    return False  # 넣을 숫자가 없으면 즉시 되돌아갑니다.
                if cnt < best_count:
                    best_count = cnt
                    best_idx = idx
                    best_avail = avail
                    if cnt == 1:
                        break  # 후보가 1개뿐인 확정 칸이면 즉시 선택해 속도를 높입니다.

        if best_idx == -1:
            return True  # 모든 빈칸을 성공적으로 채웠습니다.

        r, c, b = empty_cells[best_idx]
        # 가능한 숫자들을 꺼내 무작위 순서로 섞습니다.
        cands = [num for num in range(1, 10) if best_avail & (1 << num)]
        random.shuffle(cands)

        for num in cands:
            bit = 1 << num
            sub_grid[r][c] = num
            row_mask[r] |= bit
            col_mask[c] |= bit
            box_mask[b] |= bit

            if backtrack():
                return True

            # 실패 시 상태 복구(백트래킹)
            sub_grid[r][c] = 0
            row_mask[r] ^= bit
            col_mask[c] ^= bit
            box_mask[b] ^= bit

        return False

    return backtrack()


def build_cyclic_quad_fallback(size: int) -> list:
    """
    4판 사각 연결(15x15)에서 무작위 생성이 겹침 제약으로 드물게 지연될 경우를 대비한
    100% 수학적 무결성 보장용 순환 확장 생성 보조 함수입니다.
    기본 9x9 정답판을 행/열 3칸씩 순환 배치해 4개 보드 모두 완벽한 스도쿠가 되게 합니다.
    """
    base = [[0] * 9 for _ in range(9)]
    solve_9x9_subgrid_random(base)

    grid = [[0] * size for _ in range(size)]
    for gr in range(size):
        for gc in range(size):
            grid[gr][gc] = base[gr % 9][gc % 9]
    return grid


def generate_samurai_solution(boards: list, size: int) -> list:
    """
    선택된 사무라이 난이도의 보드 좌표 배치에 맞춰 모순 없는 전체 정답판을 생성하는 함수입니다.
    """
    for _ in range(15):
        solution = [[0] * size for _ in range(size)]
        success = True
        for r0, c0 in boards:
            sub = [solution[r0 + dr][c0 : c0 + 9] for dr in range(9)]
            if not solve_9x9_subgrid_random(sub, node_budget=[3500]):
                success = False
                break
            for dr in range(9):
                for dc in range(9):
                    solution[r0 + dr][c0 + dc] = sub[dr][dc]
        if success:
            return solution

    return build_cyclic_quad_fallback(size)


def count_samurai_solutions(
    grid: list,
    active_cells: list,
    num_boards: int,
    cell_refs: dict,
    limit: int = 2,
    node_budget: list = None,
) -> int:
    """
    비트마스크와 MRV 휴리스틱을 사용해 현재 사무라이 퍼즐(최대 15x15)의 정답 개수를
    최대 limit개까지 초고속으로 세어 유일해 여부를 판별하는 함수입니다.
    """
    if node_budget is None:
        node_budget = [900]  # 15x15 보드에서도 1초 이내 생성을 보장하는 탐색 한도

    row_mask = [[0] * 9 for _ in range(num_boards)]
    col_mask = [[0] * 9 for _ in range(num_boards)]
    box_mask = [[0] * 9 for _ in range(num_boards)]
    empty_refs = []

    for gr, gc in active_cells:
        val = grid[gr][gc]
        refs = cell_refs[(gr, gc)]
        if val != 0:
            bit = 1 << val
            for b_idx, lr, lc, lb in refs:
                row_mask[b_idx][lr] |= bit
                col_mask[b_idx][lc] |= bit
                box_mask[b_idx][lb] |= bit
        else:
            empty_refs.append((gr, gc, refs))

    def backtrack(remaining_limit: int) -> int:
        """남은 빈칸 중 확정 칸(후보 1개)을 최우선으로 선택해 유일해를 검증하는 재귀 함수입니다."""
        if node_budget[0] <= 0:
            return remaining_limit
        node_budget[0] -= 1

        best_idx = -1
        best_avail = 0
        best_count = 10

        for idx, (gr, gc, refs) in enumerate(empty_refs):
            if grid[gr][gc] == 0:
                used = 0
                for b_idx, lr, lc, lb in refs:
                    used |= row_mask[b_idx][lr] | col_mask[b_idx][lc] | box_mask[b_idx][lb]
                avail = ALL_DIGITS_MASK & ~used
                cnt = BIT_COUNT[avail]
                if cnt == 0:
                    return 0
                if cnt < best_count:
                    best_count = cnt
                    best_idx = idx
                    best_avail = avail
                    if cnt == 1:
                        break  # 후보가 1개뿐인 확정 칸을 즉시 우선 선택합니다.

        if best_idx == -1:
            return 1

        gr, gc, refs = empty_refs[best_idx]
        found = 0
        for num in range(1, 10):
            bit = 1 << num
            if best_avail & bit:
                grid[gr][gc] = num
                for b_idx, lr, lc, lb in refs:
                    row_mask[b_idx][lr] |= bit
                    col_mask[b_idx][lc] |= bit
                    box_mask[b_idx][lb] |= bit

                found += backtrack(remaining_limit - found)

                grid[gr][gc] = 0
                for b_idx, lr, lc, lb in refs:
                    row_mask[b_idx][lr] ^= bit
                    col_mask[b_idx][lc] ^= bit
                    box_mask[b_idx][lb] ^= bit

                if found >= remaining_limit:
                    return found

        return found

    return backtrack(limit)


def generate_samurai_puzzle(difficulty_key: str):
    """
    선택된 난이도에 맞춰 9x9 단일 또는 최대 15x15 사무라이 스도쿠의
    완성 정답판(solution)과 유일해가 보장된 문제판(puzzle)을 생성해 반환하는 함수입니다.
    """
    cfg = SAMURAI_CONFIG[difficulty_key]
    boards = cfg["boards"]
    size = cfg["size"]
    blank_ratio = cfg["blank_ratio"]

    active_cells, cell_refs, box_overlap_count = get_samurai_metadata(boards)
    solution = generate_samurai_solution(boards, size)

    target_blanks = int(round(len(active_cells) * blank_ratio))
    puzzle = [row[:] for row in solution]
    shuffled_cells = active_cells[:]
    random.shuffle(shuffled_cells)

    blanks_made = 0
    num_boards = len(boards)
    for gr, gc in shuffled_cells:
        if blanks_made >= target_blanks:
            break
        backup = puzzle[gr][gc]
        puzzle[gr][gc] = 0
        if count_samurai_solutions(puzzle, active_cells, num_boards, cell_refs, limit=2) == 1:
            blanks_made += 1
        else:
            puzzle[gr][gc] = backup

    return puzzle, solution, active_cells, box_overlap_count


def generate_9x9_puzzle(target_blanks: int):
    """
    릴레이 모드용 표준 9x9 스도쿠 보드를 생성하는 함수입니다.
    내부적으로 사무라이 고속 엔진의 단일 9x9 모드를 재사용해 일관성과 속도를 모두 확보합니다.
    """
    boards = [(0, 0)]
    active_cells, cell_refs, _ = get_samurai_metadata(boards)

    best_puzzle = None
    best_solution = None
    best_blanks = -1

    for _ in range(3):
        solution = [[0] * 9 for _ in range(9)]
        solve_9x9_subgrid_random(solution)

        puzzle = [row[:] for row in solution]
        shuffled = active_cells[:]
        random.shuffle(shuffled)

        blanks_made = 0
        for r, c in shuffled:
            if blanks_made >= target_blanks:
                break
            backup = puzzle[r][c]
            puzzle[r][c] = 0
            if count_samurai_solutions(puzzle, active_cells, 1, cell_refs, limit=2) == 1:
                blanks_made += 1
            else:
                puzzle[r][c] = backup

        if blanks_made > best_blanks:
            best_blanks = blanks_made
            best_puzzle = puzzle
            best_solution = solution

        if blanks_made >= target_blanks:
            break

    return best_puzzle, best_solution


# ==============================================================================
# [세션 상태 초기화 및 게임 진행 제어 함수]
# ==============================================================================
def init_sudoku_state():
    """
    스도쿠 게임에 필요한 모든 세션 상태 변수를 안전하게 초기화하는 함수입니다.
    메뉴 이동 후 다시 돌아와도 기존 보드와 점수가 유지되도록 키가 없을 때만 초기화합니다.
    """
    defaults = {
        "sudoku_mode": "🔗 사무라이 스도쿠 모드 (9x9 겹치는 다중 보드)",
        "sudoku_difficulty": "이지 (Easy)",
        "sudoku_status": "idle",       # idle(대기), playing(진행 중), won(클리어), lost(실패)
        "sudoku_game_id": 0,           # 새 게임/새 스테이지마다 입력 위젯 키를 구분하기 위한 번호
        "sudoku_lives": 3,             # 남은 목숨 (최대 3개)
        "sudoku_hints_left": 2,        # 현재 보드에서 남은 힌트 횟수 (판당 최대 2회)
        "sudoku_start_time": None,     # 게임 시작 시각
        "sudoku_end_time": None,       # 게임 종료 시각
        "sudoku_board": None,          # 현재 플레이어에게 보이는 보드 (2차원 리스트)
        "sudoku_solution": None,       # 정답 보드 (2차원 리스트)
        "sudoku_fixed_cells": set(),   # 초기 고정 힌트 좌표 집합
        "sudoku_solved_cells": set(),  # 사용자가 맞히거나 힌트로 채운 좌표 집합
        "sudoku_active_cells": [],     # 보드에 실제로 존재하는 유효 좌표 목록
        "sudoku_box_overlaps": {},     # 사무라이 모드에서 3x3 박스별 겹침 횟수 정보
        "sudoku_size": 9,              # 현재 전체 격자 한 변 크기 (9 또는 15)
        "sudoku_stage": 1,             # 릴레이 모드 현재 스테이지 번호
        "sudoku_total_stages": 1,      # 릴레이 모드 목표 전체 스테이지 수
        "sudoku_feedback": None,       # 직전 입력에 대한 피드백 메시지
        "sudoku_just_won": False,      # 승리 축하 풍선 효과를 1회만 실행하기 위한 플래그
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def setup_board_for_current_state():
    """
    현재 선택된 모드(사무라이 또는 릴레이)와 난이도에 맞춰 보드를 생성해 세션에 저장하는 함수입니다.
    """
    mode = st.session_state["sudoku_mode"]
    diff = st.session_state["sudoku_difficulty"]
    st.session_state["sudoku_game_id"] += 1
    st.session_state["sudoku_hints_left"] = 2

    if mode.startswith("🔗"):
        puzzle, solution, active_cells, box_overlaps = generate_samurai_puzzle(diff)
        st.session_state["sudoku_size"] = SAMURAI_CONFIG[diff]["size"]
        st.session_state["sudoku_active_cells"] = active_cells
        st.session_state["sudoku_box_overlaps"] = box_overlaps
    else:
        cfg = RELAY_CONFIG[diff]
        puzzle, solution = generate_9x9_puzzle(cfg["blanks"])
        st.session_state["sudoku_size"] = 9
        st.session_state["sudoku_active_cells"] = [(r, c) for r in range(9) for c in range(9)]
        st.session_state["sudoku_box_overlaps"] = {}

    st.session_state["sudoku_board"] = puzzle
    st.session_state["sudoku_solution"] = solution
    st.session_state["sudoku_fixed_cells"] = {
        (r, c) for r, c in st.session_state["sudoku_active_cells"] if puzzle[r][c] != 0
    }
    st.session_state["sudoku_solved_cells"] = set()


def start_new_game(mode: str, difficulty: str):
    """
    사용자가 [새 게임 시작] 버튼을 눌렀을 때 전체 상태를 초기화하고 첫 판을 시작하는 함수입니다.
    """
    st.session_state["sudoku_mode"] = mode
    st.session_state["sudoku_difficulty"] = difficulty
    st.session_state["sudoku_status"] = "playing"
    st.session_state["sudoku_lives"] = 3
    st.session_state["sudoku_start_time"] = time.time()
    st.session_state["sudoku_end_time"] = None
    st.session_state["sudoku_feedback"] = None
    st.session_state["sudoku_just_won"] = False
    st.session_state["sudoku_stage"] = 1

    if mode.startswith("🔗"):
        st.session_state["sudoku_total_stages"] = 1
    else:
        st.session_state["sudoku_total_stages"] = RELAY_CONFIG[difficulty]["stages"]

    setup_board_for_current_state()


def check_board_completion():
    """
    현재 보드의 모든 유효 칸이 채워졌는지 확인하고,
    완료되었을 경우 다음 스테이지로 넘어가거나 최종 클리어 및 전적 저장을 수행하는 함수입니다.
    """
    board = st.session_state["sudoku_board"]
    active_cells = st.session_state["sudoku_active_cells"]

    if any(board[r][c] == 0 for r, c in active_cells):
        return

    mode = st.session_state["sudoku_mode"]
    cur_stage = st.session_state["sudoku_stage"]
    total_stages = st.session_state["sudoku_total_stages"]

    if mode.startswith("🏃") and cur_stage < total_stages:
        st.session_state["sudoku_stage"] = cur_stage + 1
        setup_board_for_current_state()
        st.session_state["sudoku_feedback"] = (
            "success",
            f"🎉 Stage {cur_stage} 클리어! 이어서 Stage {cur_stage + 1} / {total_stages} 보드가 시작됩니다!",
        )
        return

    st.session_state["sudoku_end_time"] = time.time()
    elapsed = st.session_state["sudoku_end_time"] - st.session_state["sudoku_start_time"]
    st.session_state["sudoku_status"] = "won"
    st.session_state["sudoku_just_won"] = True
    st.session_state["sudoku_feedback"] = (
        "success",
        f"🏆 축하합니다! {round(elapsed, 1)}초 만에 모든 퍼즐을 완벽히 클리어했습니다!",
    )
    record_sudoku_result(is_clear=True, elapsed_sec=elapsed)


def handle_cell_input(r: int, c: int, widget_key: str):
    """
    사용자가 빈칸에 숫자를 입력했을 때 즉시 호출되어 1~9 범위 및 정답 여부를 검사하는 콜백 함수입니다.
    """
    if st.session_state["sudoku_status"] != "playing":
        return

    raw_val = st.session_state.get(widget_key, "").strip()
    if raw_val == "":
        return

    # 모든 보드가 표준 9x9 스도쿠로 통일되었으므로 입력 범위는 1~9입니다.
    if not raw_val.isdigit() or not (1 <= int(raw_val) <= 9):
        st.session_state[widget_key] = ""
        st.session_state["sudoku_feedback"] = (
            "warning",
            f"⚠️ ({r + 1}행 {c + 1}열) 1부터 9 사이의 숫자만 입력할 수 있습니다.",
        )
        return

    val = int(raw_val)
    solution = st.session_state["sudoku_solution"]

    if val == solution[r][c]:
        st.session_state["sudoku_board"][r][c] = val
        st.session_state["sudoku_solved_cells"].add((r, c))
        st.session_state["sudoku_feedback"] = (
            "success",
            f"✅ ({r + 1}행 {c + 1}열) 숫자 {val} 정답입니다!",
        )
        check_board_completion()
    else:
        st.session_state[widget_key] = ""
        st.session_state["sudoku_lives"] -= 1
        lives_left = st.session_state["sudoku_lives"]

        if lives_left <= 0:
            st.session_state["sudoku_end_time"] = time.time()
            st.session_state["sudoku_status"] = "lost"
            st.session_state["sudoku_feedback"] = (
                "error",
                f"💥 ({r + 1}행 {c + 1}열) '{val}'은(는) 오답입니다! 목숨 3회를 모두 소진해 게임이 종료되었습니다.",
            )
            record_sudoku_result(is_clear=False, elapsed_sec=None)
        else:
            st.session_state["sudoku_feedback"] = (
                "error",
                f"❌ ({r + 1}행 {c + 1}열) '{val}'은(는) 오답입니다! 목숨이 1개 차감되었습니다. (남은 목숨: {'❤️' * lives_left})",
            )


def use_hint():
    """
    [💡 힌트] 버튼 클릭 시 남은 빈칸 중 1개를 무작위로 골라 정답으로 채워주는 함수입니다.
    """
    if st.session_state["sudoku_status"] != "playing" or st.session_state["sudoku_hints_left"] <= 0:
        return

    board = st.session_state["sudoku_board"]
    solution = st.session_state["sudoku_solution"]
    empty_cells = [(r, c) for r, c in st.session_state["sudoku_active_cells"] if board[r][c] == 0]

    if not empty_cells:
        return

    r, c = random.choice(empty_cells)
    board[r][c] = solution[r][c]
    st.session_state["sudoku_solved_cells"].add((r, c))
    st.session_state["sudoku_hints_left"] -= 1
    st.session_state["sudoku_feedback"] = (
        "info",
        f"💡 힌트 사용! ({r + 1}행 {c + 1}열)에 정답 숫자 **{solution[r][c]}**이(가) 채워졌습니다.",
    )
    check_board_completion()


def cheat_solve_current_board():
    """
    발표 시연용 치트 버튼 클릭 시 현재 보드의 모든 빈칸을 정답으로 즉시 채우는 함수입니다.
    """
    if st.session_state["sudoku_status"] != "playing":
        return

    board = st.session_state["sudoku_board"]
    solution = st.session_state["sudoku_solution"]
    for r, c in st.session_state["sudoku_active_cells"]:
        if board[r][c] == 0:
            board[r][c] = solution[r][c]
            st.session_state["sudoku_solved_cells"].add((r, c))

    check_board_completion()


# ==============================================================================
# [UI 스타일링(.st-key-sudoku_compact_zone 보드 전용 CSS) 및 보드 렌더링 함수]
# ==============================================================================
def inject_compact_zone_css(board_max_width: int, cell_px: int, font_rem: float):
    """
    오직 스도쿠 보드만을 감싸는 전용 컨테이너(.st-key-sudoku_compact_zone) 내부에
    중앙 정렬, 조밀한 열 간격, 그리고 1:1 정사각형 셀 스타일을 적용하는 CSS 주입 함수입니다.
    상단 상태 표시줄(메트릭, 힌트 버튼, 색상 안내)은 이 컨테이너 바깥에 두어 폭이 줄어들지 않습니다.
    - board_max_width: 내부 스도쿠 보드 격자의 최대 가로 폭
    - cell_px: 정사각형 한 칸의 최대 픽셀 크기
    - font_rem: 칸 내부 숫자 글자 크기(rem)
    """
    st.markdown(
        f"""
        <style>
        /* 1. 보드 전용 컴팩트 컨테이너 최대 폭 제한 및 화면 중앙 정렬 */
        .st-key-sudoku_compact_zone {{
            max-width: {board_max_width}px !important;
            margin: 0 auto !important;
        }}

        /* 2. 보드 내부 가로 배치 간격 축소 및 줄바꿈 방지 */
        .st-key-sudoku_compact_zone [data-testid="stHorizontalBlock"] {{
            gap: 2px !important;
            margin-bottom: 2px !important;
            flex-wrap: nowrap !important;
            align-items: flex-start !important;
        }}

        /* 3. 보드 각 열의 최소 너비 제한 해제 및 균등 배분 */
        .st-key-sudoku_compact_zone [data-testid="stColumn"],
        .st-key-sudoku_compact_zone [data-testid="column"] {{
            min-width: 0 !important;
            flex: 1 1 0 !important;
            padding: 0 !important;
        }}

        /* 4. 보드 내부 세로 줄 간격 2px로 최소화 */
        .st-key-sudoku_compact_zone [data-testid="stVerticalBlock"] {{
            gap: 2px !important;
        }}

        /* 5. 표준 3x3 박스 컨테이너 여백 축소 및 굵은 테두리 강조 */
        .st-key-sudoku_compact_zone [data-testid="stVerticalBlockBorderWrapper"] {{
            padding: 3px !important;
            border: 2px solid #475569 !important;
            border-radius: 6px !important;
            background-color: rgba(148, 163, 184, 0.06) !important;
        }}

        /* 6. 마크다운 셀 래퍼 여백 초기화 */
        .st-key-sudoku_compact_zone [data-testid="stMarkdownContainer"] {{
            width: 100% !important;
            margin: 0 !important;
            padding: 0 !important;
        }}

        /* 7. 고정 힌트, 정답 완료, 공유 모서리, 투명 여백 칸에 적용되는 1:1 정사각형 스타일 */
        .st-key-sudoku_compact_zone .sudoku-cell {{
            width: 100% !important;
            max-width: {cell_px}px !important;
            aspect-ratio: 1 / 1 !important;
            margin: 0 auto !important;
            padding: 0 !important;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            border-radius: 5px !important;
            font-size: {font_rem}rem !important;
            font-weight: 700 !important;
            line-height: 1 !important;
            box-sizing: border-box !important;
            user-select: none !important;
        }}

        /* 8. 입력 위젯(stTextInput) 여백, 라벨, 'Press Enter' 안내 문구 숨김 */
        .st-key-sudoku_compact_zone div[data-testid="stTextInput"] {{
            width: 100% !important;
            max-width: {cell_px}px !important;
            margin: 0 auto !important;
            padding: 0 !important;
        }}
        .st-key-sudoku_compact_zone div[data-testid="stTextInput"] label,
        .st-key-sudoku_compact_zone div[data-testid="InputInstructions"] {{
            display: none !important;
        }}

        /* 9. 입력 위젯 외곽 박스를 고정 칸과 동일한 1:1 정사각형으로 강제 고정 */
        .st-key-sudoku_compact_zone div[data-testid="stTextInput"] div[data-baseweb="input"] {{
            width: 100% !important;
            max-width: {cell_px}px !important;
            min-width: 0 !important;
            height: auto !important;
            min-height: 0 !important;
            aspect-ratio: 1 / 1 !important;
            padding: 0 !important;
            margin: 0 !important;
            border-radius: 5px !important;
            border: 1.5px solid #64748b !important;
            background-color: #ffffff !important;
            box-sizing: border-box !important;
        }}
        .st-key-sudoku_compact_zone div[data-testid="stTextInput"] div[data-baseweb="input"]:focus-within {{
            border: 2px solid #2563eb !important;
            box-shadow: 0 0 0 2px rgba(37, 99, 235, 0.25) !important;
        }}
        .st-key-sudoku_compact_zone div[data-testid="stTextInput"] div[data-baseweb="base-input"] {{
            width: 100% !important;
            height: 100% !important;
            min-height: 0 !important;
            min-width: 0 !important;
            padding: 0 !important;
            margin: 0 !important;
            background-color: transparent !important;
        }}

        /* 10. 실제 숫자 input 태그: 정중앙 정렬 및 선명한 굵은 글씨 */
        .st-key-sudoku_compact_zone div[data-testid="stTextInput"] input {{
            width: 100% !important;
            height: 100% !important;
            min-height: 0 !important;
            min-width: 0 !important;
            padding: 0 !important;
            margin: 0 !important;
            text-align: center !important;
            font-size: {font_rem}rem !important;
            font-weight: 700 !important;
            line-height: 1 !important;
            color: #0f172a !important;
            background-color: transparent !important;
            caret-color: #2563eb !important;
        }}

        /* 11. 숫자 입력 스피너(+/- 화살표) 숨김 처리 */
        .st-key-sudoku_compact_zone input::-webkit-outer-spin-button,
        .st-key-sudoku_compact_zone input::-webkit-inner-spin-button {{
            -webkit-appearance: none !important;
            display: none !important;
            margin: 0 !important;
        }}
        .st-key-sudoku_compact_zone input[type="number"] {{
            -moz-appearance: textfield !important;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_rules_guide():
    """
    표준 9x9 스도쿠 규칙과 최대 15x15 사무라이 연결 구조, 스테이지 릴레이 규칙을
    초보자도 이해하기 쉽게 표와 예시로 정리한 접이식 안내 박스를 출력하는 함수입니다.
    """
    with st.expander("📖 스도쿠 게임 방법 및 모드별 상세 규칙 보기", expanded=False):
        st.markdown(
            """
            ### 1️⃣ 표준 9x9 스도쿠 기본 3대 규칙 (3x3 박스, 숫자 `1~9`)
            모든 보드는 가로 9줄 × 세로 9줄, 그리고 `3x3` 크기 박스 9개로 이루어진 **표준 9x9 정통 스도쿠**입니다.
            | 규칙 번호 | 핵심 원칙 | 설명 및 예시 |
            | :--- | :--- | :--- |
            | **규칙 1** | **가로줄 중복 금지** | 각 9x9 보드의 가로 한 줄에 `1`부터 `9`까지 숫자가 한 번씩만 들어가야 합니다. |
            | **규칙 2** | **세로줄 중복 금지** | 각 9x9 보드의 세로 한 줄에도 `1`부터 `9`까지 숫자가 중복 없이 들어가야 합니다. |
            | **규칙 3** | **3x3 박스 내 중복 금지** | 굵은 테두리로 나뉜 `3x3` 구역 9칸 안에서도 `1~9` 숫자가 겹치면 안 됩니다. |

            ---
            ### 2️⃣ 🔗 사무라이 스도쿠 모드 (9x9 다중 보드, 최대 `15x15` 연결 구조)
            - **핵심 개념:** 여러 개의 표준 `9x9` 보드가 모서리 `3x3` 박스를 공유하며 최대 `15x15` 공간 안에 맞물려 연결되는 퍼즐입니다.
            - **노란색 공유 모서리(`3x3` 박스) 공략 팁:**
              - 노란색으로 강조된 칸은 **2개 이상의 `9x9` 보드에 동시에 속한 공유 영역**입니다.
              - 공유 영역에 들어가는 숫자는 연결된 모든 보드의 가로·세로 규칙을 동시에 만족해야 하므로, 한쪽 보드에서 못 찾는 단서를 맞은편 보드의 줄에서 찾아낼 수 있습니다!

            | 난이도 | 보드 연결 형태 | 전체 격자 크기 | 빈칸 비율 |
            | :--- | :--- | :---: | :---: |
            | **이지 (Easy)** | 단일 `9x9` 보드 **1판** `[(0, 0)]` | `9x9` | 약 32% |
            | **노말 (Normal)** | 단일 `9x9` 보드 **1판** `[(0, 0)]` | `9x9` | 약 48% |
            | **하드 (Hard)** | 트윈 `9x9` **2판 대각선 연결** *(중앙 `3x3` 1곳 공유)* | `15x15` | 약 40% |
            | **익스트림 (Extreme)** | 트리플 `9x9` **3판 ㄱ자 연결** *(모서리 `3x3` 공유)* | `15x15` | 약 42% |
            | **위대한 도전 (Grand)** | 쿼드 사무라이 `9x9` **4판 사각 연결** *(빈틈없이 결합)* | `15x15` | 약 44% |

            ---
            ### 3️⃣ 🏃 스테이지 릴레이 모드 (`9x9` 연속 클리어)
            - **핵심 개념:** 한 화면에 표준 `9x9` 보드 1판만 깔끔하게 풀어나가되, 목표 스테이지 수만큼 연속으로 클리어하는 모드입니다.
            - **목숨 공유 규칙:** 모든 스테이지를 클리어할 때까지 **목숨 3개(`❤️❤️❤️`)를 공유**합니다.

            | 난이도 | 목표 스테이지 수 | 판당 빈칸 수 |
            | :--- | :---: | :---: |
            | **이지 (Easy)** | 총 **1판** | 25개 |
            | **노말 (Normal)** | 총 **1판** | 40개 |
            | **하드 (Hard)** | 총 **2판** 연속 | 42개 |
            | **익스트림 (Extreme)** | 총 **3판** 연속 | 45개 |
            | **위대한 도전 (Grand)** | 총 **5판** 연속 | 48개 |

            ---
            ### 4️⃣ 🎮 조작 방법 및 편의 기능
            - **숫자 입력:** 흰색 정사각형 빈칸을 클릭해 `1~9` 숫자를 입력하고 `Enter`를 누르거나 다른 칸을 누르면 즉시 정답을 검사합니다.
            - **색상 안내:** **회색 칸**은 초기 고정 힌트, **노란색 칸**은 보드가 겹치는 공유 `3x3` 박스, **초록색 칸**은 내가 맞힌 정답입니다.
            - **오답 및 힌트:** 틀린 숫자를 입력하면 즉시 목숨이 1개 줄어들며(총 3목숨), 판당 최대 **2회**까지 `💡 힌트` 버튼을 사용할 수 있습니다.
            """
        )


def render_cell_box_html(
    value: int,
    is_fixed: bool,
    is_overlap: bool,
    is_lost_reveal: bool = False,
    is_placeholder: bool = False,
):
    """
    고정 힌트, 정답 완료, 노란색 공유 모서리, 게임 오버 공개, 바깥 투명 여백 칸을
    입력 위젯과 동일한 1:1 정사각형(.sudoku-cell)으로 렌더링하는 보조 함수입니다.
    """
    if is_placeholder:
        # 하드(2판)·익스트림(3판)에서 보드가 없는 바깥 3x3 구역을 투명 정사각형으로 채워 정렬을 유지합니다.
        st.markdown(
            '<div class="sudoku-cell" style="visibility: hidden;">0</div>',
            unsafe_allow_html=True,
        )
        return

    if is_lost_reveal:
        bg_color, text_color, border_color = "#fee2e2", "#991b1b", "#fca5a5"
    elif is_overlap:
        # 2개 이상 보드가 겹치는 3x3 공유 박스는 노란색 계열 배경으로 강조합니다.
        bg_color, text_color, border_color = "#fef3c7", "#92400e", "#f59e0b"
    elif is_fixed:
        bg_color, text_color, border_color = "#F0F2F6", "#0f172a", "#94a3b8"
    else:
        bg_color, text_color, border_color = "#dcfce7", "#166534", "#22c55e"

    st.markdown(
        f"""
        <div class="sudoku-cell" style="
            background-color: {bg_color};
            color: {text_color};
            border: 1.5px solid {border_color};
        ">{value}</div>
        """,
        unsafe_allow_html=True,
    )


def render_sudoku_board():
    """
    전체 격자 크기(9x9 또는 15x15)에 맞춰 3x3 박스 단위로 컨테이너를 구성하고
    공유 모서리 강조 및 바깥 여백 투명 플레이스홀더를 정렬해 보드를 출력하는 함수입니다.
    """
    mode = st.session_state["sudoku_mode"]
    board = st.session_state["sudoku_board"]
    solution = st.session_state["sudoku_solution"]
    fixed_cells = st.session_state["sudoku_fixed_cells"]
    status = st.session_state["sudoku_status"]
    game_id = st.session_state["sudoku_game_id"]
    size = st.session_state["sudoku_size"]

    active_set = set(st.session_state["sudoku_active_cells"])
    box_overlaps = st.session_state["sudoku_box_overlaps"]
    macro_count = size // 3  # 9x9는 3x3 박스 그리드, 15x15는 5x5 박스 그리드

    for br in range(macro_count):
        box_cols = st.columns(macro_count)
        for bc in range(macro_count):
            with box_cols[bc]:
                r_start, c_start = br * 3, bc * 3
                if (r_start, c_start) not in active_set:
                    # 보드가 존재하지 않는 바깥 3x3 여백은 동일한 크기의 투명 정사각형 9칸으로 채웁니다.
                    with st.container():
                        for _ in range(3):
                            empty_cols = st.columns(3)
                            for dc in range(3):
                                with empty_cols[dc]:
                                    render_cell_box_html(
                                        value=0,
                                        is_fixed=False,
                                        is_overlap=False,
                                        is_placeholder=True,
                                    )
                    continue

                # 사무라이 모드에서 2개 이상의 보드가 겹치는 3x3 박스인지 판별합니다.
                is_overlap_box = mode.startswith("🔗") and (box_overlaps.get((br, bc), 1) >= 2)
                with st.container(border=True):
                    for dr in range(3):
                        cell_cols = st.columns(3)
                        for dc in range(3):
                            r, c = r_start + dr, c_start + dc
                            with cell_cols[dc]:
                                val = board[r][c]
                                if val != 0:
                                    render_cell_box_html(
                                        value=val,
                                        is_fixed=((r, c) in fixed_cells),
                                        is_overlap=is_overlap_box,
                                    )
                                elif status == "lost":
                                    render_cell_box_html(
                                        value=solution[r][c],
                                        is_fixed=False,
                                        is_overlap=False,
                                        is_lost_reveal=True,
                                    )
                                else:
                                    w_key = f"sudoku_cell_{game_id}_{r}_{c}"
                                    st.text_input(
                                        label=f"{r}_{c}",
                                        key=w_key,
                                        max_chars=1,
                                        label_visibility="collapsed",
                                        disabled=(status != "playing"),
                                        on_change=handle_cell_input,
                                        args=(r, c, w_key),
                                    )


def run():
    """
    main.py에서 스도쿠 게임을 선택했을 때 호출되는 메인 진입점 함수입니다.
    """
    init_sudoku_state()

    # 사이드바 하단에 기말 발표 시연용 정답 자동 채우기 치트 버튼을 배치합니다.
    with st.sidebar:
        st.divider()
        st.caption("스도쿠 발표 시연용 치트")
        if st.button(
            "🛠️ [시연용] 현재 보드 정답 자동 채우기",
            key="sudoku_cheat_solve",
            disabled=(st.session_state["sudoku_status"] != "playing"),
            use_container_width=True,
        ):
            cheat_solve_current_board()
            st.rerun()

    # [와이드 폭 유지 구역] 상단 제목, 규칙 안내 접이식 박스, 모드/난이도 선택창
    st.header("🧩 스도쿠 아케이드 (9x9 & 15x15 사무라이)")
    st.caption("모든 보드가 표준 9x9(3x3 박스, 숫자 1~9)로 구성된 사무라이 & 릴레이 스도쿠에 도전하세요!")

    # 1. 초보자를 위한 상세 규칙 안내 접이식 박스 (와이드 폭 유지)
    render_rules_guide()

    # 2. 상단 게임 모드 및 난이도 선택 컨트롤 패널 (와이드 폭 유지)
    with st.container(border=True):
        sel_col1, sel_col2, btn_col = st.columns([2.2, 1.8, 1.2])
        with sel_col1:
            selected_mode = st.radio(
                "게임 모드 선택",
                [
                    "🔗 사무라이 스도쿠 모드 (9x9 겹치는 다중 보드)",
                    "🏃 스테이지 릴레이 모드 (9x9 연속 클리어)",
                ],
                index=0 if st.session_state["sudoku_mode"].startswith("🔗") else 1,
                horizontal=True,
                key="sudoku_ui_mode_select",
            )
        with sel_col2:
            selected_diff = st.selectbox(
                "난이도 선택 (5단계)",
                DIFFICULTIES,
                index=DIFFICULTIES.index(st.session_state["sudoku_difficulty"]),
                key="sudoku_ui_diff_select",
            )
        with btn_col:
            st.write("")
            if st.button("🔄 새 게임 시작", key="sudoku_start_btn", type="primary", use_container_width=True):
                start_new_game(selected_mode, selected_diff)
                st.rerun()

        if selected_mode.startswith("🔗"):
            st.caption(f"📌 선택된 구성: **9x9 사무라이 스도쿠** | {SAMURAI_CONFIG[selected_diff]['desc']}")
        else:
            st.caption(f"📌 선택된 구성: **9x9 스테이지 릴레이** | {RELAY_CONFIG[selected_diff]['desc']}")

    # 아직 게임을 시작하지 않은 대기 상태라면 안내 문구만 표시합니다.
    status = st.session_state["sudoku_status"]
    if status == "idle" or st.session_state["sudoku_board"] is None:
        st.info("👆 위에서 **게임 모드**와 **난이도**를 선택한 뒤 **`[🔄 새 게임 시작]`** 버튼을 눌러 퍼즐을 시작하세요!")
        return

    # ==========================================================================
    # 3. 상태 표시줄 (상단 게임 모드 선택 바로 아래에 와이드 폭 그대로 배치해 줄어들지 않게 유지)
    # ==========================================================================
    active_mode = st.session_state["sudoku_mode"]
    active_diff = st.session_state["sudoku_difficulty"]
    board = st.session_state["sudoku_board"]
    active_cells = st.session_state["sudoku_active_cells"]
    remaining_blanks = sum(1 for r, c in active_cells if board[r][c] == 0)

    if status == "playing":
        elapsed_sec = time.time() - st.session_state["sudoku_start_time"]
    elif st.session_state["sudoku_end_time"] is not None:
        elapsed_sec = st.session_state["sudoku_end_time"] - st.session_state["sudoku_start_time"]
    else:
        elapsed_sec = 0.0

    # 난이도/스테이지, 남은 빈칸, 남은 목숨, 경과 시간 메트릭을 넉넉한 전체 폭으로 출력합니다.
    m1, m2, m3, m4 = st.columns(4)
    with m1:
        if active_mode.startswith("🏃"):
            st.metric(
                "🏃 현재 스테이지",
                f"Stage {st.session_state['sudoku_stage']} / {st.session_state['sudoku_total_stages']}",
            )
        else:
            st.metric("🔗 난이도", active_diff.split(" ")[0])
    with m2:
        st.metric("⬜ 남은 빈칸", f"{remaining_blanks} 칸")
    with m3:
        lives = st.session_state["sudoku_lives"]
        hearts = "❤️" * lives + "🖤" * (3 - lives)
        st.metric("❤️ 남은 목숨", hearts)
    with m4:
        st.metric("⏱️ 경과 시간", f"{elapsed_sec:.1f} 초")

    # 힌트 버튼과 색상 안내 문구도 전체 폭에서 나란히 깔끔하게 배치합니다.
    act_col1, act_col2 = st.columns([1.6, 3.4])
    with act_col1:
        hints_left = st.session_state["sudoku_hints_left"]
        if st.button(
            f"💡 힌트 (빈칸 1개 자동 정답) [{hints_left}/2]",
            key="sudoku_hint_btn",
            disabled=(status != "playing" or hints_left <= 0 or remaining_blanks == 0),
            use_container_width=True,
        ):
            use_hint()
            st.rerun()
    with act_col2:
        st.write("")
        st.caption(
            "🎨 색상 안내: ⬜ 빈칸(직접 입력) | 🔲 회색(고정 힌트) | "
            "🟨 노란색(공유 3x3 모서리) | 🟩 초록색(정답)"
        )

    # 직전 입력 피드백 메시지 출력 (와이드 폭 유지)
    feedback = st.session_state["sudoku_feedback"]
    if feedback is not None:
        fb_type, fb_msg = feedback
        if fb_type == "success":
            st.success(fb_msg)
        elif fb_type == "error":
            st.error(fb_msg)
        elif fb_type == "warning":
            st.warning(fb_msg)
        else:
            st.info(fb_msg)

    # 클리어 축하 풍선 효과 (1회만 실행)
    if st.session_state["sudoku_just_won"]:
        st.balloons()
        st.session_state["sudoku_just_won"] = False

    st.divider()

    # ==========================================================================
    # 4. 보드 전용 컴팩트 중앙 정렬 영역 (.st-key-sudoku_compact_zone)
    # 오직 스도쿠 게임 보드만 이 컨테이너 안에 넣어 정사각형 비율로 중앙에 집중시킵니다.
    # ==========================================================================
    board_size = st.session_state["sudoku_size"]
    if board_size == 15:
        board_max_width = 740
        cell_px = 44
        font_rem = 1.1
    else:
        board_max_width = 500
        cell_px = 48
        font_rem = 1.25

    inject_compact_zone_css(
        board_max_width=board_max_width,
        cell_px=cell_px,
        font_rem=font_rem,
    )

    with st.container(key="sudoku_compact_zone"):
        render_sudoku_board()
