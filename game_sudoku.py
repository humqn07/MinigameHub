import random
import time
import streamlit as st
import data_manager as dm

# 비트마스크 고속 후보 탐색용 상수 (1~9 비트 ON 및 켜진 비트 수 테이블)
all_mask = 0b1111111110
bit_cnt = tuple(bin(i).count("1") for i in range(1024))

diffs = ["이지 (Easy)", "노말 (Normal)", "하드 (Hard)", "익스트림 (Extreme)", "위대한 도전 (Grand Challenge)"]

# 모드 1: 사무라이 스도쿠 난이도별 설정 (최대 15x15)
sam_cfg = {
  "이지 (Easy)": {"boards": [(0, 0)], "size": 9, "blank_ratio": 0.32, "desc": "단일 9x9 보드 (1판) / 전체 격자 9x9 / 빈칸 약 32%"},
  "노말 (Normal)": {"boards": [(0, 0)], "size": 9, "blank_ratio": 0.48, "desc": "단일 9x9 보드 (1판) / 전체 격자 9x9 / 빈칸 약 48%"},
  "하드 (Hard)": {"boards": [(0, 0), (6, 6)], "size": 15, "blank_ratio": 0.40, "desc": "트윈 9x9 스도쿠 (2판 대각선 연결, 중앙 3x3 박스 1곳 공유) / 전체 15x15 / 빈칸 약 40%"},
  "익스트림 (Extreme)": {"boards": [(0, 6), (0, 0), (6, 6)], "size": 15, "blank_ratio": 0.42, "desc": "트리플 9x9 스도쿠 (3판 ㄱ자 연결, 모서리 3x3 박스 공유) / 전체 15x15 / 빈칸 약 42%"},
  "위대한 도전 (Grand Challenge)": {"boards": [(0, 0), (0, 6), (6, 0), (6, 6)], "size": 15, "blank_ratio": 0.44, "desc": "쿼드 사무라이 9x9 스도쿠 (4판 사각 연결, 15x15 빈틈없이 결합) / 빈칸 약 44%"},
}

# 모드 2: 스테이지 릴레이 스도쿠 난이도별 설정 (9x9 연속 클리어)
rel_cfg = {
  "이지 (Easy)": {"stages": 1, "blanks": 25, "desc": "총 1판 클리어 / 판당 빈칸 25개"},
  "노말 (Normal)": {"stages": 1, "blanks": 40, "desc": "총 1판 클리어 / 판당 빈칸 40개"},
  "하드 (Hard)": {"stages": 2, "blanks": 42, "desc": "총 2판 연속 클리어 / 판당 빈칸 42개"},
  "익스트림 (Extreme)": {"stages": 3, "blanks": 45, "desc": "총 3판 연속 클리어 / 판당 빈칸 45개"},
  "위대한 도전 (Grand Challenge)": {"stages": 5, "blanks": 48, "desc": "총 5판 연속 클리어 / 판당 빈칸 48개"},
}


# 클리어 여부와 경과 시간을 data_manager 전적에 저장
def record_sudoku_result(ok: bool, sec: float = None):
  data = dm.load_data()
  if "sudoku" not in data.get("summary", {}):
    data.setdefault("summary", {})["sudoku"] = {"played": 0, "wins": 0, "best_score": None}
    dm.save_data(data)
  score = round(sec, 1) if (ok and sec is not None) else None
  dm.record_game_result(game_key="sudoku", is_win=ok, score=score, lower_is_better=True)


# 다중 9x9 보드의 유효 좌표, 소속 (행/열/박스) 매핑, 3x3 박스 겹침 수 계산
def get_samurai_metadata(boards: list):
  act_set, refs, overlaps = set(), {}, {}
  for b_idx, (r0, c0) in enumerate(boards):
    for br in range(3):
      for bc in range(3):
        mc = ((r0 // 3) + br, (c0 // 3) + bc)
        overlaps[mc] = overlaps.get(mc, 0) + 1
    for lr in range(9):
      for lc in range(9):
        gr, gc = r0 + lr, c0 + lc
        lb = (lr // 3) * 3 + (lc // 3)
        act_set.add((gr, gc))
        refs.setdefault((gr, gc), []).append((b_idx, lr, lc, lb))
  return sorted(act_set), refs, overlaps


# 단일 9x9 보드를 비트마스크 + MRV 백트래킹으로 무작위 완성
def solve_9x9_subgrid_random(sub: list, budget: list = None) -> bool:
  if budget is None:
    budget = [4000]
  rm, cm, bm, empties = [0] * 9, [0] * 9, [0] * 9, []

  for r in range(9):
    for c in range(9):
      val, b = sub[r][c], (r // 3) * 3 + (c // 3)
      if val != 0:
        bit = 1 << val
        if (rm[r] & bit) or (cm[c] & bit) or (bm[b] & bit):
          return False
        rm[r] |= bit
        cm[c] |= bit
        bm[b] |= bit
      else:
        empties.append((r, c, b))

  # 후보 개수가 가장 적은 빈칸(MRV)부터 재귀 탐색
  def backtrack() -> bool:
    if budget[0] <= 0:
      return False
    budget[0] -= 1

    bi, ba, bcnt = -1, 0, 10
    for idx, (r, c, b) in enumerate(empties):
      if sub[r][c] == 0:
        avail = all_mask & ~(rm[r] | cm[c] | bm[b])
        cnt = bit_cnt[avail]
        if cnt == 0:
          return False
        if cnt < bcnt:
          bcnt, bi, ba = cnt, idx, avail
          if cnt == 1:
            break
    if bi == -1:
      return True

    r, c, b = empties[bi]
    cands = [n for n in range(1, 10) if ba & (1 << n)]
    random.shuffle(cands)
    for num in cands:
      bit = 1 << num
      sub[r][c] = num
      rm[r] |= bit
      cm[c] |= bit
      bm[b] |= bit
      if backtrack():
        return True
      sub[r][c] = 0
      rm[r] ^= bit
      cm[c] ^= bit
      bm[b] ^= bit
    return False

  return backtrack()


# 4판 겹침 제약 지연 시 기본 9x9 보드 순환 확장으로 정답판 생성
def build_cyclic_quad_fallback(size: int) -> list:
  base = [[0] * 9 for _ in range(9)]
  solve_9x9_subgrid_random(base)
  return [[base[gr % 9][gc % 9] for gc in range(size)] for gr in range(size)]


# 선택된 보드 배치에 모순 없는 전체 정답판 생성
def generate_samurai_solution(boards: list, size: int) -> list:
  for _ in range(15):
    sol = [[0] * size for _ in range(size)]
    ok = True
    for r0, c0 in boards:
      sub = [sol[r0 + dr][c0 : c0 + 9] for dr in range(9)]
      if not solve_9x9_subgrid_random(sub, budget=[3500]):
        ok = False
        break
      for dr in range(9):
        for dc in range(9):
          sol[r0 + dr][c0 + dc] = sub[dr][dc]
    if ok:
      return sol
  return build_cyclic_quad_fallback(size)


# 비트마스크 + MRV로 사무라이 퍼즐의 해 개수를 최대 limit개까지 탐색
def count_samurai_solutions(
  grid: list, act: list, n_bd: int, refs: dict, limit: int = 2, budget: list = None
) -> int:
  if budget is None:
    budget = [900]
  rm = [[0] * 9 for _ in range(n_bd)]
  cm = [[0] * 9 for _ in range(n_bd)]
  bm = [[0] * 9 for _ in range(n_bd)]
  e_refs = []

  for gr, gc in act:
    val, c_refs = grid[gr][gc], refs[(gr, gc)]
    if val != 0:
      bit = 1 << val
      for b_idx, lr, lc, lb in c_refs:
        rm[b_idx][lr] |= bit
        cm[b_idx][lc] |= bit
        bm[b_idx][lb] |= bit
    else:
      e_refs.append((gr, gc, c_refs))

  # 유일해 검증을 위해 후보가 가장 적은 빈칸부터 탐색
  def backtrack(rem_lim: int) -> int:
    if budget[0] <= 0:
      return rem_lim
    budget[0] -= 1

    bi, ba, bcnt = -1, 0, 10
    for idx, (gr, gc, c_refs) in enumerate(e_refs):
      if grid[gr][gc] == 0:
        used = 0
        for b_idx, lr, lc, lb in c_refs:
          used |= rm[b_idx][lr] | cm[b_idx][lc] | bm[b_idx][lb]
        avail = all_mask & ~used
        cnt = bit_cnt[avail]
        if cnt == 0:
          return 0
        if cnt < bcnt:
          bcnt, bi, ba = cnt, idx, avail
          if cnt == 1:
            break
    if bi == -1:
      return 1

    gr, gc, c_refs = e_refs[bi]
    found = 0
    for num in range(1, 10):
      bit = 1 << num
      if ba & bit:
        grid[gr][gc] = num
        for b_idx, lr, lc, lb in c_refs:
          rm[b_idx][lr] |= bit
          cm[b_idx][lc] |= bit
          bm[b_idx][lb] |= bit
        found += backtrack(rem_lim - found)
        grid[gr][gc] = 0
        for b_idx, lr, lc, lb in c_refs:
          rm[b_idx][lr] ^= bit
          cm[b_idx][lc] ^= bit
          bm[b_idx][lb] ^= bit
        if found >= rem_lim:
          return found
    return found

  return backtrack(limit)


# 유일해를 유지하는 선에서 정답판에 목표 개수만큼 빈칸 생성
def carve_unique_holes(sol: list, act: list, n_bd: int, refs: dict, t_blk: int) -> tuple[list, int]:
  puz = [row[:] for row in sol]
  shuf = act[:]
  random.shuffle(shuf)
  made = 0
  for gr, gc in shuf:
    if made >= t_blk:
      break
    bak = puz[gr][gc]
    puz[gr][gc] = 0
    if count_samurai_solutions(puz, act, n_bd, refs, limit=2) == 1:
      made += 1
    else:
      puz[gr][gc] = bak
  return puz, made


# 사무라이 스도쿠 난이도에 맞춘 문제판·정답판 생성
def generate_samurai_puzzle(diff_k: str):
  cfg = sam_cfg[diff_k]
  boards, size = cfg["boards"], cfg["size"]
  act, refs, overlaps = get_samurai_metadata(boards)
  sol = generate_samurai_solution(boards, size)
  t_blk = int(round(len(act) * cfg["blank_ratio"]))
  puz, _ = carve_unique_holes(sol, act, len(boards), refs, t_blk)
  return puz, sol, act, overlaps


# 릴레이 모드용 표준 9x9 스도쿠 문제판·정답판 생성
def generate_9x9_puzzle(t_blk: int):
  act, refs, _ = get_samurai_metadata([(0, 0)])
  b_puz, b_sol, b_blk = None, None, -1
  for _ in range(3):
    sol = [[0] * 9 for _ in range(9)]
    solve_9x9_subgrid_random(sol)
    puz, made = carve_unique_holes(sol, act, 1, refs, t_blk)
    if made > b_blk:
      b_blk, b_puz, b_sol = made, puz, sol
    if made >= t_blk:
      break
  return b_puz, b_sol


# 스도쿠 전용 세션 상태 초기화
def init_sudoku_state():
  defaults = {
    "sudoku_mode": "🔗 사무라이 스도쿠 모드 (9x9 겹치는 다중 보드)",
    "sudoku_difficulty": "이지 (Easy)",
    "sudoku_status": "idle",
    "sudoku_game_id": 0,
    "sudoku_lives": 3,
    "sudoku_hints_left": 2,
    "sudoku_start_time": None,
    "sudoku_end_time": None,
    "sudoku_board": None,
    "sudoku_solution": None,
    "sudoku_fixed_cells": set(),
    "sudoku_solved_cells": set(),
    "sudoku_active_cells": [],
    "sudoku_box_overlaps": {},
    "sudoku_size": 9,
    "sudoku_stage": 1,
    "sudoku_total_stages": 1,
    "sudoku_feedback": None,
    "sudoku_just_won": False,
  }
  for k, v in defaults.items():
    st.session_state.setdefault(k, v)


# 현재 선택된 모드와 난이도에 맞는 새 보드 구성 및 세션 반영
def setup_board_for_current_state():
  mode, diff = st.session_state["sudoku_mode"], st.session_state["sudoku_difficulty"]
  st.session_state["sudoku_game_id"] += 1
  st.session_state["sudoku_hints_left"] = 2

  if mode.startswith("🔗"):
    puz, sol, act, overlaps = generate_samurai_puzzle(diff)
    st.session_state["sudoku_size"] = sam_cfg[diff]["size"]
    st.session_state["sudoku_active_cells"] = act
    st.session_state["sudoku_box_overlaps"] = overlaps
  else:
    puz, sol = generate_9x9_puzzle(rel_cfg[diff]["blanks"])
    st.session_state["sudoku_size"] = 9
    st.session_state["sudoku_active_cells"] = [(r, c) for r in range(9) for c in range(9)]
    st.session_state["sudoku_box_overlaps"] = {}

  st.session_state["sudoku_board"] = puz
  st.session_state["sudoku_solution"] = sol
  st.session_state["sudoku_fixed_cells"] = {(r, c) for r, c in st.session_state["sudoku_active_cells"] if puz[r][c] != 0}
  st.session_state["sudoku_solved_cells"] = set()


# 새 게임 시작 시 목숨·타이머·스테이지·보드 일괄 초기화
def start_new_game(mode: str, diff: str):
  st.session_state["sudoku_mode"] = mode
  st.session_state["sudoku_difficulty"] = diff
  st.session_state["sudoku_status"] = "playing"
  st.session_state["sudoku_lives"] = 3
  st.session_state["sudoku_start_time"] = time.time()
  st.session_state["sudoku_end_time"] = None
  st.session_state["sudoku_feedback"] = None
  st.session_state["sudoku_just_won"] = False
  st.session_state["sudoku_stage"] = 1
  st.session_state["sudoku_total_stages"] = 1 if mode.startswith("🔗") else rel_cfg[diff]["stages"]
  setup_board_for_current_state()


# 모든 빈칸 완성 시 다음 스테이지 진행 또는 최종 클리어 처리
def check_board_completion():
  bd, act = st.session_state["sudoku_board"], st.session_state["sudoku_active_cells"]
  if any(bd[r][c] == 0 for r, c in act):
    return

  mode, stage, tot_s = st.session_state["sudoku_mode"], st.session_state["sudoku_stage"], st.session_state["sudoku_total_stages"]
  if mode.startswith("🏃") and stage < tot_s:
    st.session_state["sudoku_stage"] = stage + 1
    setup_board_for_current_state()
    st.session_state["sudoku_feedback"] = ("success", f"🎉 Stage {stage} 클리어! 이어서 Stage {stage + 1} / {tot_s} 보드가 시작됩니다!")
    return

  st.session_state["sudoku_end_time"] = time.time()
  sec = st.session_state["sudoku_end_time"] - st.session_state["sudoku_start_time"]
  st.session_state["sudoku_status"] = "won"
  st.session_state["sudoku_just_won"] = True
  st.session_state["sudoku_feedback"] = ("success", f"🏆 축하합니다! {round(sec, 1)}초 만에 모든 퍼즐을 완벽히 클리어했습니다!")
  record_sudoku_result(ok=True, sec=sec)


# 빈칸 입력 콜백: 1~9 검증, 정답 반영, 오답 시 목숨 차감
def handle_cell_input(r: int, c: int, w_key: str):
  if st.session_state["sudoku_status"] != "playing":
    return
  raw = st.session_state.get(w_key, "").strip()
  if raw == "":
    return

  if not raw.isdigit() or not (1 <= int(raw) <= 9):
    st.session_state[w_key] = ""
    st.session_state["sudoku_feedback"] = ("warning", f"⚠️ ({r + 1}행 {c + 1}열) 1부터 9 사이의 숫자만 입력할 수 있습니다.")
    return

  val = int(raw)
  if val == st.session_state["sudoku_solution"][r][c]:
    st.session_state["sudoku_board"][r][c] = val
    st.session_state["sudoku_solved_cells"].add((r, c))
    st.session_state["sudoku_feedback"] = ("success", f"✅ ({r + 1}행 {c + 1}열) 숫자 {val} 정답입니다!")
    check_board_completion()
    return

  st.session_state[w_key] = ""
  st.session_state["sudoku_lives"] -= 1
  left = st.session_state["sudoku_lives"]
  if left <= 0:
    st.session_state["sudoku_end_time"] = time.time()
    st.session_state["sudoku_status"] = "lost"
    st.session_state["sudoku_feedback"] = ("error", f"💥 ({r + 1}행 {c + 1}열) '{val}'은(는) 오답입니다! 목숨 3회를 모두 소진해 게임이 종료되었습니다.")
    record_sudoku_result(ok=False, sec=None)
  else:
    st.session_state["sudoku_feedback"] = ("error", f"❌ ({r + 1}행 {c + 1}열) '{val}'은(는) 오답입니다! 목숨이 1개 차감되었습니다. (남은 목숨: {'❤️' * left})")


# 남은 빈칸 중 1곳을 무작위로 골라 정답 채우기 (판당 2회)
def use_hint():
  if st.session_state["sudoku_status"] != "playing" or st.session_state["sudoku_hints_left"] <= 0:
    return
  bd, sol = st.session_state["sudoku_board"], st.session_state["sudoku_solution"]
  empties = [(r, c) for r, c in st.session_state["sudoku_active_cells"] if bd[r][c] == 0]
  if not empties:
    return

  r, c = random.choice(empties)
  bd[r][c] = sol[r][c]
  st.session_state["sudoku_solved_cells"].add((r, c))
  st.session_state["sudoku_hints_left"] -= 1
  st.session_state["sudoku_feedback"] = ("info", f"💡 힌트 사용! ({r + 1}행 {c + 1}열)에 정답 숫자 **{sol[r][c]}**이(가) 채워졌습니다.")
  check_board_completion()


# 발표 시연용: 현재 보드의 모든 빈칸을 정답으로 즉시 채우기
def cheat_solve_current_board():
  if st.session_state["sudoku_status"] != "playing":
    return
  bd, sol = st.session_state["sudoku_board"], st.session_state["sudoku_solution"]
  for r, c in st.session_state["sudoku_active_cells"]:
    if bd[r][c] == 0:
      bd[r][c] = sol[r][c]
      st.session_state["sudoku_solved_cells"].add((r, c))
  check_board_completion()


# 스도쿠 보드 전용 1:1 정사각형 셀 및 중앙 정렬 CSS 주입
def inject_compact_zone_css(max_w: int, c_px: int, f_rem: float):
  st.markdown(
    f"""
    <style>
    .st-key-sudoku_compact_zone {{ max-width: {max_w}px !important; margin: 0 auto !important; }}
    .st-key-sudoku_compact_zone [data-testid="stHorizontalBlock"] {{
      gap: 2px !important; margin-bottom: 2px !important; flex-wrap: nowrap !important; align-items: flex-start !important;
    }}
    .st-key-sudoku_compact_zone [data-testid="stColumn"],
    .st-key-sudoku_compact_zone [data-testid="column"] {{
      min-width: 0 !important; flex: 1 1 0 !important; padding: 0 !important;
    }}
    .st-key-sudoku_compact_zone [data-testid="stVerticalBlock"] {{ gap: 2px !important; }}
    .st-key-sudoku_compact_zone [data-testid="stVerticalBlockBorderWrapper"] {{
      padding: 3px !important; border: 2px solid #475569 !important; border-radius: 6px !important;
      background-color: rgba(148, 163, 184, 0.06) !important;
    }}
    .st-key-sudoku_compact_zone [data-testid="stMarkdownContainer"] {{ width: 100% !important; margin: 0 !important; padding: 0 !important; }}
    .st-key-sudoku_compact_zone .sudoku-cell {{
      width: 100% !important; max-width: {c_px}px !important; aspect-ratio: 1 / 1 !important;
      margin: 0 auto !important; padding: 0 !important; display: flex !important;
      align-items: center !important; justify-content: center !important; border-radius: 5px !important;
      font-size: {f_rem}rem !important; font-weight: 700 !important; line-height: 1 !important;
      box-sizing: border-box !important; user-select: none !important;
    }}
    .st-key-sudoku_compact_zone div[data-testid="stTextInput"] {{
      width: 100% !important; max-width: {c_px}px !important; margin: 0 auto !important; padding: 0 !important;
    }}
    .st-key-sudoku_compact_zone div[data-testid="stTextInput"] label,
    .st-key-sudoku_compact_zone div[data-testid="InputInstructions"] {{ display: none !important; }}
    .st-key-sudoku_compact_zone div[data-testid="stTextInput"] div[data-baseweb="input"] {{
      width: 100% !important; max-width: {c_px}px !important; min-width: 0 !important;
      height: auto !important; min-height: 0 !important; aspect-ratio: 1 / 1 !important;
      padding: 0 !important; margin: 0 !important; border-radius: 5px !important;
      border: 1.5px solid #64748b !important; background-color: #ffffff !important; box-sizing: border-box !important;
    }}
    .st-key-sudoku_compact_zone div[data-testid="stTextInput"] div[data-baseweb="input"]:focus-within {{
      border: 2px solid #2563eb !important; box-shadow: 0 0 0 2px rgba(37, 99, 235, 0.25) !important;
    }}
    .st-key-sudoku_compact_zone div[data-testid="stTextInput"] div[data-baseweb="base-input"] {{
      width: 100% !important; height: 100% !important; min-height: 0 !important; min-width: 0 !important;
      padding: 0 !important; margin: 0 !important; background-color: transparent !important;
    }}
    .st-key-sudoku_compact_zone div[data-testid="stTextInput"] input {{
      width: 100% !important; height: 100% !important; min-height: 0 !important; min-width: 0 !important;
      padding: 0 !important; margin: 0 !important; text-align: center !important;
      font-size: {f_rem}rem !important; font-weight: 700 !important; line-height: 1 !important;
      color: #0f172a !important; background-color: transparent !important; caret-color: #2563eb !important;
    }}
    .st-key-sudoku_compact_zone input::-webkit-outer-spin-button,
    .st-key-sudoku_compact_zone input::-webkit-inner-spin-button {{ -webkit-appearance: none !important; display: none !important; margin: 0 !important; }}
    .st-key-sudoku_compact_zone input[type="number"] {{ -moz-appearance: textfield !important; }}
    </style>
    """,
    unsafe_allow_html=True,
  )


# 접이식 상세 게임 규칙 및 모드별 설명 렌더링
def render_rules_guide():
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


# 고정 힌트·정답·공유 영역·패배 공개·여백 셀 HTML 렌더링
def render_cell_box_html(val: int, fixed: bool, ovlp: bool, lost_rev: bool = False, ph: bool = False):
  if ph:
    st.markdown('<div class="sudoku-cell" style="visibility: hidden;">0</div>', unsafe_allow_html=True)
    return
  if lost_rev:
    bg, fg, bdr = "#fee2e2", "#991b1b", "#fca5a5"
  elif ovlp:
    bg, fg, bdr = "#fef3c7", "#92400e", "#f59e0b"
  elif fixed:
    bg, fg, bdr = "#F0F2F6", "#0f172a", "#94a3b8"
  else:
    bg, fg, bdr = "#dcfce7", "#166534", "#22c55e"

  st.markdown(
    f'<div class="sudoku-cell" style="background-color:{bg}; color:{fg}; border:1.5px solid {bdr};">{val}</div>',
    unsafe_allow_html=True,
  )


# 3x3 박스 단위 스도쿠 보드 격자 및 입력 위젯 렌더링
def render_sudoku_board():
  mode = st.session_state["sudoku_mode"]
  bd, sol = st.session_state["sudoku_board"], st.session_state["sudoku_solution"]
  fixed, status = st.session_state["sudoku_fixed_cells"], st.session_state["sudoku_status"]
  gid, size = st.session_state["sudoku_game_id"], st.session_state["sudoku_size"]
  act_set = set(st.session_state["sudoku_active_cells"])
  overlaps = st.session_state["sudoku_box_overlaps"]
  n_box = size // 3

  for br in range(n_box):
    b_cols = st.columns(n_box)
    for bc in range(n_box):
      with b_cols[bc]:
        rs, cs = br * 3, bc * 3
        if (rs, cs) not in act_set:
          # 보드가 없는 바깥 3x3 영역을 투명 정사각형 9칸으로 채워 정렬 유지
          with st.container():
            for _ in range(3):
              for col in st.columns(3):
                with col:
                  render_cell_box_html(val=0, fixed=False, ovlp=False, ph=True)
          continue

        is_ovlp = mode.startswith("🔗") and (overlaps.get((br, bc), 1) >= 2)
        with st.container(border=True):
          for dr in range(3):
            c_cols = st.columns(3)
            for dc in range(3):
              r, c = rs + dr, cs + dc
              with c_cols[dc]:
                val = bd[r][c]
                if val != 0:
                  render_cell_box_html(val=val, fixed=((r, c) in fixed), ovlp=is_ovlp)
                elif status == "lost":
                  render_cell_box_html(val=sol[r][c], fixed=False, ovlp=False, lost_rev=True)
                else:
                  w_key = f"sudoku_cell_{gid}_{r}_{c}"
                  st.text_input(
                    label=f"{r}_{c}",
                    key=w_key,
                    max_chars=1,
                    label_visibility="collapsed",
                    disabled=(status != "playing"),
                    on_change=handle_cell_input,
                    args=(r, c, w_key),
                  )


# 스도쿠 아케이드 메인 UI 및 게임 진행 제어
def run():
  init_sudoku_state()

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

  st.header("🧩 스도쿠 아케이드 (9x9 & 15x15 사무라이)")
  st.caption("모든 보드가 표준 9x9(3x3 박스, 숫자 1~9)로 구성된 사무라이 & 릴레이 스도쿠에 도전하세요!")
  render_rules_guide()

  with st.container(border=True):
    sc1, sc2, bc = st.columns([2.2, 1.8, 1.2])
    with sc1:
      sel_m = st.radio(
        "게임 모드 선택",
        ["🔗 사무라이 스도쿠 모드 (9x9 겹치는 다중 보드)", "🏃 스테이지 릴레이 모드 (9x9 연속 클리어)"],
        index=0 if st.session_state["sudoku_mode"].startswith("🔗") else 1,
        horizontal=True,
        key="sudoku_ui_mode_select",
      )
    with sc2:
      sel_d = st.selectbox(
        "난이도 선택 (5단계)",
        diffs,
        index=diffs.index(st.session_state["sudoku_difficulty"]),
        key="sudoku_ui_diff_select",
      )
    with bc:
      st.write("")
      if st.button("🔄 새 게임 시작", key="sudoku_start_btn", type="primary", use_container_width=True):
        start_new_game(sel_m, sel_d)
        st.rerun()

    desc = sam_cfg[sel_d]["desc"] if sel_m.startswith("🔗") else rel_cfg[sel_d]["desc"]
    m_lbl = "9x9 사무라이 스도쿠" if sel_m.startswith("🔗") else "9x9 스테이지 릴레이"
    st.caption(f"📌 선택된 구성: **{m_lbl}** | {desc}")

  status = st.session_state["sudoku_status"]
  if status == "idle" or st.session_state["sudoku_board"] is None:
    st.info("👆 위에서 **게임 모드**와 **난이도**를 선택한 뒤 **`[🔄 새 게임 시작]`** 버튼을 눌러 퍼즐을 시작하세요!")
    return

  act_m, act_d = st.session_state["sudoku_mode"], st.session_state["sudoku_difficulty"]
  bd, act = st.session_state["sudoku_board"], st.session_state["sudoku_active_cells"]
  rem_b = sum(1 for r, c in act if bd[r][c] == 0)

  if status == "playing":
    sec = time.time() - st.session_state["sudoku_start_time"]
  elif st.session_state["sudoku_end_time"] is not None:
    sec = st.session_state["sudoku_end_time"] - st.session_state["sudoku_start_time"]
  else:
    sec = 0.0

  m1, m2, m3, m4 = st.columns(4)
  with m1:
    if act_m.startswith("🏃"):
      st.metric("🏃 현재 스테이지", f"Stage {st.session_state['sudoku_stage']} / {st.session_state['sudoku_total_stages']}")
    else:
      st.metric("🔗 난이도", act_d.split(" ")[0])
  with m2:
    st.metric("⬜ 남은 빈칸", f"{rem_b} 칸")
  with m3:
    lives = st.session_state["sudoku_lives"]
    st.metric("❤️ 남은 목숨", "❤️" * lives + "🖤" * (3 - lives))
  with m4:
    st.metric("⏱️ 경과 시간", f"{sec:.1f} 초")

  ac1, ac2 = st.columns([1.6, 3.4])
  with ac1:
    h_left = st.session_state["sudoku_hints_left"]
    if st.button(
      f"💡 힌트 (빈칸 1개 자동 정답) [{h_left}/2]",
      key="sudoku_hint_btn",
      disabled=(status != "playing" or h_left <= 0 or rem_b == 0),
      use_container_width=True,
    ):
      use_hint()
      st.rerun()
  with ac2:
    st.write("")
    st.caption("🎨 색상 안내: ⬜ 빈칸(직접 입력) | 🔲 회색(고정 힌트) | 🟨 노란색(공유 3x3 모서리) | 🟩 초록색(정답)")

  fb = st.session_state["sudoku_feedback"]
  if fb is not None:
    f_type, f_msg = fb
    if f_type == "success":
      st.success(f_msg)
    elif f_type == "error":
      st.error(f_msg)
    elif f_type == "warning":
      st.warning(f_msg)
    else:
      st.info(f_msg)

  if st.session_state["sudoku_just_won"]:
    st.balloons()
    st.session_state["sudoku_just_won"] = False

  st.divider()
  max_w, c_px, f_rem = (740, 44, 1.1) if st.session_state["sudoku_size"] == 15 else (500, 48, 1.25)
  inject_compact_zone_css(max_w=max_w, c_px=c_px, f_rem=f_rem)
  with st.container(key="sudoku_compact_zone"):
    render_sudoku_board()
