from collections import deque
import random
import data_manager as dm
import streamlit as st

mine_val = -1
trials = 12  # 공짜 연쇄 개방 억제를 위해 비교할 후보 보드 수

# 난이도별 (행, 열, 지뢰 수, 최대 안개[?] 수, 첫 클릭 안전 반경 모드)
diffs = {
  "초급 (8×8 · 64칸 · 지뢰 5개)": (8, 8, 5, 0, "cross"),
  "중급 (11×11 · 121칸 · 지뢰 11개)": (11, 11, 11, 0, "tight"),
  "고급 (14×14 · 196칸 · 지뢰 19개)": (14, 14, 19, 9, "single"),
}
def_diff = "중급 (11×11 · 121칸 · 지뢰 11개)"

dirs8 = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]


# 0으로 채워진 빈 2차원 보드판 생성
def create_empty_board(rows: int, cols: int) -> list[list[int]]:
  return [[0] * cols for _ in range(rows)]


# 난이도 모드별 첫 클릭 안전 구역 좌표 집합 생성
def build_safe_zone(rows: int, cols: int, safe_r: int, safe_c: int, safe_mode: str) -> set[tuple[int, int]]:
  if safe_mode == "single":
    return {(safe_r, safe_c)}
  ortho = [
    (safe_r + dr, safe_c + dc)
    for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]
    if 0 <= safe_r + dr < rows and 0 <= safe_c + dc < cols
  ]
  if safe_mode == "tight":
    return {(safe_r, safe_c), *random.sample(ortho, min(2, len(ortho)))}
  return {(safe_r, safe_c), *ortho}


# 첫 클릭 개방 칸 수와 전체 빈칸(0) 수 측정 (낮을수록 고난도 보드)
def measure_board_easiness(bd: list[list[int]], sr: int, sc: int) -> tuple[int, int]:
  rows, cols = len(bd), len(bd[0])
  vis = {(sr, sc)}
  if bd[sr][sc] == 0:
    q = deque([(sr, sc)])
    while q:
      cr, cc = q.popleft()
      if bd[cr][cc] == 0:
        for dr, dc in dirs8:
          nr, nc = cr + dr, cc + dc
          if 0 <= nr < rows and 0 <= nc < cols and (nr, nc) not in vis and bd[nr][nc] != mine_val:
            vis.add((nr, nc))
            if bd[nr][nc] == 0:
              q.append((nr, nc))
  zero_c = sum(1 for row in bd for cell in row if cell == 0)
  return len(vis), zero_c


# 서로 인접하지 않도록 이격 배치된 안개('?') 타일 좌표 선정
def select_fog_cells(bd: list[list[int]], fog_c: int, sr: int, sc: int) -> set[tuple[int, int]]:
  rows, cols = len(bd), len(bd[0])
  cands = [(r, c) for r in range(rows) for c in range(cols) if bd[r][c] >= 1 and (r, c) != (sr, sc)]
  random.shuffle(cands)

  fogs: set[tuple[int, int]] = set()
  for r, c in cands:
    if len(fogs) >= fog_c:
      break
    if all(abs(r - fr) > 1 or abs(c - fc) > 1 for fr, fc in fogs):
      fogs.add((r, c))
  return fogs


# 다수 후보 보드를 시뮬레이션해 가장 까다로운 보드와 안개 좌표 생성
def generate_challenging_board(
  rows: int, cols: int, n_mines: int, fog_c: int, s_mode: str, sr: int, sc: int
) -> tuple[list[list[int]], set[tuple[int, int]]]:
  safe_z = build_safe_zone(rows, cols, sr, sc, s_mode)
  cands = [(r, c) for r in range(rows) for c in range(cols) if (r, c) not in safe_z]
  if len(cands) < n_mines:
    cands = [(r, c) for r in range(rows) for c in range(cols) if (r, c) != (sr, sc)]

  best_bd, best_sc = None, None
  for _ in range(trials):
    bd = create_empty_board(rows, cols)
    for mr, mc in random.sample(cands, n_mines):
      bd[mr][mc] = mine_val

    for r in range(rows):
      for c in range(cols):
        if bd[r][c] != mine_val:
          bd[r][c] = sum(
            1
            for dr, dc in dirs8
            if 0 <= r + dr < rows and 0 <= c + dc < cols and bd[r + dr][c + dc] == mine_val
          )

    ease = measure_board_easiness(bd, sr, sc)
    if best_sc is None or ease < best_sc:
      best_sc, best_bd = ease, bd

  return best_bd, select_fog_cells(best_bd, fog_c, sr, sc)


# 지뢰찾기 세션 상태 최초 초기화 및 난이도 불일치 보정
def init_minesweeper_state():
  if "game_data" not in st.session_state:
    st.session_state.game_data = dm.load_data()
  st.session_state.setdefault("ms_fog_enabled", True)
  st.session_state.setdefault("ms_mode", "reveal")

  if st.session_state.get("ms_difficulty") not in diffs:
    reset_minesweeper_game(def_diff)
    return

  rows, cols, mines, max_fog, _ = diffs[st.session_state.ms_difficulty]
  act_fog = max_fog if (max_fog > 0 and st.session_state.ms_fog_enabled) else 0
  if (
    "ms_board" not in st.session_state
    or st.session_state.get("ms_rows") != rows
    or st.session_state.get("ms_cols") != cols
    or st.session_state.get("ms_mines") != mines
    or st.session_state.get("ms_fog_count") != act_fog
  ):
    reset_minesweeper_game(st.session_state.ms_difficulty)
    return

  defaults = {
    "ms_board_ready": False,
    "ms_fog_cells": set(),
    "ms_revealed": [[False] * cols for _ in range(rows)],
    "ms_flagged": [[False] * cols for _ in range(rows)],
    "ms_hint_used": False,
    "ms_flag_warning": False,
    "ms_game_over": False,
    "ms_is_win": False,
    "ms_exploded_pos": None,
  }
  for k, v in defaults.items():
    st.session_state.setdefault(k, v)


# 새 게임 또는 난이도·안개 설정 변경 시 보드와 상태 초기화
def reset_minesweeper_game(diff_name: str = None):
  if diff_name is not None:
    st.session_state.ms_difficulty = diff_name
  st.session_state.setdefault("ms_fog_enabled", True)
  st.session_state.setdefault("ms_mode", "reveal")

  rows, cols, mines, max_fog, s_mode = diffs[st.session_state.ms_difficulty]
  act_fog = max_fog if (max_fog > 0 and st.session_state.ms_fog_enabled) else 0

  st.session_state.ms_rows = rows
  st.session_state.ms_cols = cols
  st.session_state.ms_mines = mines
  st.session_state.ms_fog_count = act_fog
  st.session_state.ms_safe_mode = s_mode
  st.session_state.ms_board = create_empty_board(rows, cols)
  st.session_state.ms_board_ready = False
  st.session_state.ms_fog_cells = set()
  st.session_state.ms_revealed = [[False] * cols for _ in range(rows)]
  st.session_state.ms_flagged = [[False] * cols for _ in range(rows)]
  st.session_state.ms_hint_used = False
  st.session_state.ms_flag_warning = False
  st.session_state.ms_game_over = False
  st.session_state.ms_is_win = False
  st.session_state.ms_exploded_pos = None


# 정사각형 격자 보드가 화면 폭에 맞게 정렬되도록 CSS 스타일 적용
def apply_board_style(cols: int):
  c_px, s_px, f_rem = (34, 42, "0.92rem") if cols >= 14 else ((38, 46, "0.98rem") if cols >= 11 else (44, 52, "1.05rem"))
  st.markdown(
    f"""
    <style>
    .st-key-ms_board_box {{ max-width: {cols * s_px}px; margin: 0 auto; }}
    .st-key-ms_board_box [data-testid="stHorizontalBlock"] {{
      gap: 0.2rem !important; margin-bottom: 0.2rem !important; flex-wrap: nowrap !important;
    }}
    .st-key-ms_board_box [data-testid="stColumn"] {{ min-width: 0 !important; flex: 1 1 0 !important; }}
    .st-key-ms_board_box button {{
      aspect-ratio: 1 / 1; width: 100%; min-height: {c_px}px; padding: 0 !important; border-radius: 6px;
    }}
    .st-key-ms_board_box button p {{ font-size: {f_rem}; font-weight: 800; line-height: 1; margin: 0; }}
    .st-key-ms_board_box button:disabled {{
      background-color: rgba(128, 128, 128, 0.15) !important;
      border-color: rgba(128, 128, 128, 0.2) !important;
      opacity: 0.94 !important;
    }}
    </style>
    """,
    unsafe_allow_html=True,
  )


# 현재 보드에 꽂힌 전체 깃발 개수 반환
def count_total_flags() -> int:
  return sum(sum(1 for cell in row if cell) for row in st.session_state.ms_flagged)


# 열린 숫자 칸이 코드 열기(Chording) 조건을 만족하는지 확인
def is_chord_ready(r: int, c: int) -> bool:
  if st.session_state.ms_game_over or st.session_state.ms_mode != "reveal":
    return False
  if not st.session_state.ms_revealed[r][c] or (r, c) in st.session_state.ms_fog_cells:
    return False
  val = st.session_state.ms_board[r][c]
  if val <= 0:
    return False

  rows, cols = st.session_state.ms_rows, st.session_state.ms_cols
  adj_f = unflag_c = 0
  for dr, dc in dirs8:
    nr, nc = r + dr, c + dc
    if 0 <= nr < rows and 0 <= nc < cols:
      if st.session_state.ms_flagged[nr][nc]:
        adj_f += 1
      elif not st.session_state.ms_revealed[nr][nc]:
        unflag_c += 1
  return adj_f == val and unflag_c > 0


# 지정 칸을 열고 값이 0이면 BFS로 인접 안전 영역 연쇄 개방
def reveal_cell(r: int, c: int):
  rows, cols = st.session_state.ms_rows, st.session_state.ms_cols
  bd, rev, flg = st.session_state.ms_board, st.session_state.ms_revealed, st.session_state.ms_flagged
  if rev[r][c] or flg[r][c]:
    return

  q = deque([(r, c)])
  rev[r][c] = True
  while q:
    cr, cc = q.popleft()
    if bd[cr][cc] == 0:
      for dr, dc in dirs8:
        nr, nc = cr + dr, cc + dc
        if 0 <= nr < rows and 0 <= nc < cols and not rev[nr][nc] and not flg[nr][nc] and bd[nr][nc] != mine_val:
          rev[nr][nc] = True
          if bd[nr][nc] == 0:
            q.append((nr, nc))


# 열린 숫자 칸 재클릭 시 주변 미깃발 칸을 일괄 개방 (오답 깃발 시 폭발)
def chord_reveal(r: int, c: int):
  rows, cols = st.session_state.ms_rows, st.session_state.ms_cols
  for dr, dc in dirs8:
    nr, nc = r + dr, c + dc
    if 0 <= nr < rows and 0 <= nc < cols:
      if not st.session_state.ms_revealed[nr][nc] and not st.session_state.ms_flagged[nr][nc]:
        if st.session_state.ms_board[nr][nc] == mine_val:
          st.session_state.ms_exploded_pos = (nr, nc)
          finish_game(is_win=False)
          return
        reveal_cell(nr, nc)
  if check_win():
    finish_game(is_win=True)


# 지뢰 제외 모든 안전 칸 개방 여부 확인
def check_win() -> bool:
  rows, cols = st.session_state.ms_rows, st.session_state.ms_cols
  opened = sum(
    1
    for r in range(rows)
    for c in range(cols)
    if st.session_state.ms_revealed[r][c] and st.session_state.ms_board[r][c] != mine_val
  )
  return opened == (rows * cols - st.session_state.ms_mines)


# 게임 종료 시 지뢰 위치 표시/깃발 정리 및 JSON 전적 기록
def finish_game(is_win: bool):
  st.session_state.ms_game_over = True
  st.session_state.ms_is_win = is_win
  target = st.session_state.ms_flagged if is_win else st.session_state.ms_revealed
  for r in range(st.session_state.ms_rows):
    for c in range(st.session_state.ms_cols):
      if st.session_state.ms_board[r][c] == mine_val:
        target[r][c] = True
  dm.record_game_result("minesweeper", is_win=is_win)


# 셀 클릭 시 열기·깃발·코드 열기·첫 수 보드 생성 처리
def handle_cell_click(r: int, c: int):
  if st.session_state.ms_game_over:
    return
  st.session_state.ms_flag_warning = False

  if st.session_state.ms_revealed[r][c]:
    if is_chord_ready(r, c):
      chord_reveal(r, c)
    return

  if st.session_state.ms_mode == "flag":
    if st.session_state.ms_flagged[r][c]:
      st.session_state.ms_flagged[r][c] = False
    elif count_total_flags() >= st.session_state.ms_mines:
      st.session_state.ms_flag_warning = True
    else:
      st.session_state.ms_flagged[r][c] = True
    return

  if st.session_state.ms_flagged[r][c]:
    return

  if not st.session_state.ms_board_ready:
    bd, fogs = generate_challenging_board(
      st.session_state.ms_rows,
      st.session_state.ms_cols,
      st.session_state.ms_mines,
      st.session_state.ms_fog_count,
      st.session_state.ms_safe_mode,
      r,
      c,
    )
    st.session_state.ms_board = bd
    st.session_state.ms_fog_cells = fogs
    st.session_state.ms_board_ready = True

  if st.session_state.ms_board[r][c] == mine_val:
    st.session_state.ms_exploded_pos = (r, c)
    finish_game(is_win=False)
    return

  reveal_cell(r, c)
  if check_win():
    finish_game(is_win=True)


# 안개('?')·고위험 경계 우선으로 안전한 미개방 칸 1개 열기 (판당 1회)
def use_hint():
  if st.session_state.ms_game_over or st.session_state.ms_hint_used:
    return
  rows, cols = st.session_state.ms_rows, st.session_state.ms_cols
  st.session_state.ms_flag_warning = False

  if not st.session_state.ms_board_ready:
    tr, tc = rows // 2, cols // 2
    bd, fogs = generate_challenging_board(
      rows, cols, st.session_state.ms_mines, st.session_state.ms_fog_count, st.session_state.ms_safe_mode, tr, tc
    )
    st.session_state.ms_board = bd
    st.session_state.ms_fog_cells = fogs
    st.session_state.ms_board_ready = True
  else:
    hard_f, norm_f, safe_all = [], [], []
    for r in range(rows):
      for c in range(cols):
        if not st.session_state.ms_revealed[r][c] and st.session_state.ms_board[r][c] != mine_val:
          safe_all.append((r, c))
          open_nb = [
            (r + dr, c + dc)
            for dr, dc in dirs8
            if 0 <= r + dr < rows and 0 <= c + dc < cols and st.session_state.ms_revealed[r + dr][c + dc]
          ]
          if open_nb:
            norm_f.append((r, c))
            if any(nb in st.session_state.ms_fog_cells or st.session_state.ms_board[nb[0]][nb[1]] >= 3 for nb in open_nb):
              hard_f.append((r, c))
    if not safe_all:
      return
    tr, tc = random.choice(hard_f or norm_f or safe_all)

  st.session_state.ms_fog_cells.discard((tr, tc))
  st.session_state.ms_flagged[tr][tc] = False
  st.session_state.ms_hint_used = True
  reveal_cell(tr, tc)
  if check_win():
    finish_game(is_win=True)


# 칸 상태(깃발, 폭발/지뢰, 안개 '?', 숫자)에 따른 버튼 텍스트 반환
def get_cell_label(r: int, c: int) -> str:
  rev = st.session_state.ms_revealed[r][c]
  flg = st.session_state.ms_flagged[r][c]
  val = st.session_state.ms_board[r][c]

  if st.session_state.ms_game_over and flg and val != mine_val:
    return "❌"
  if not rev:
    return "🚩" if flg else " "
  if val == mine_val:
    return "💥" if st.session_state.ms_exploded_pos == (r, c) else "💣"
  if val == 0:
    return "·"
  if (r, c) in st.session_state.ms_fog_cells and not st.session_state.ms_game_over:
    return "❓"
  return str(val)


# 지뢰찾기 메인 UI 및 컨트롤 렌더링
def run():
  init_minesweeper_state()
  is_adv = diffs[st.session_state.ms_difficulty][3] > 0

  st.header("💣 3. 지뢰찾기")
  st.markdown(
    "넓어진 보드와 촘촘한 지뢰밭에서 **모든 안전한 칸**을 열어보세요!\n"
    "- **⚡ 코드 열기**: 열린 숫자 주변에 숫자만큼 `🚩`을 꽂은 뒤 **그 숫자를 다시 클릭**하면 주변 칸이 한 번에 열립니다. *(오답 깃발이면 즉시 폭발!)*\n"
    "- **🌫️ 안개 타일 (`❓` · 고급 전용 토글)**: 활성화 시 일부 숫자가 숨겨져 **주변 숫자들을 교차 비교**해야 합니다."
  )

  # 1단 컨트롤 바: 난이도, 남은 깃발, 새 게임
  c_diff, c_mine, c_rst = st.columns([1.6, 1.4, 1])
  with c_diff:
    d_keys = list(diffs.keys())
    sel_diff = st.selectbox("난이도 선택", options=d_keys, index=d_keys.index(st.session_state.ms_difficulty), label_visibility="collapsed")
    if sel_diff != st.session_state.ms_difficulty:
      reset_minesweeper_game(sel_diff)
      st.rerun()
  with c_mine:
    rem_m = st.session_state.ms_mines - count_total_flags()
    fog_txt = f" · ❓안개 {st.session_state.ms_fog_count}칸" if st.session_state.ms_fog_count > 0 else ""
    st.info(f"🚩 남은 깃발: **{rem_m}개** / 지뢰 {st.session_state.ms_mines}개{fog_txt}")
  with c_rst:
    if st.button("🔄 새 게임 시작", use_container_width=True):
      reset_minesweeper_game()
      st.rerun()

  # 2단 컨트롤 바: 클릭 모드, 안개 토글, 돌파 힌트
  c_mode, c_fog, c_hint = st.columns([2.2, 1.1, 1])
  with c_mode:
    st.session_state.ms_mode = st.radio(
      "클릭 모드",
      options=["reveal", "flag"],
      index=0 if st.session_state.ms_mode == "reveal" else 1,
      format_func=lambda x: "🔍 칸 열기 (코드 열기)" if x == "reveal" else "🚩 깃발 꽂기 / 해제",
      horizontal=True,
      label_visibility="collapsed",
    )
  with c_fog:
    if is_adv:
      fog_on = st.toggle(
        "🌫️ 안개(❓) 모드",
        value=st.session_state.ms_fog_enabled,
        help="고급 전용 기믹: 켜면 9개의 숫자 칸이 '❓'로 숨겨집니다. (변경 시 새 보드로 시작)",
      )
      if fog_on != st.session_state.ms_fog_enabled:
        st.session_state.ms_fog_enabled = fog_on
        reset_minesweeper_game()
        st.rerun()
    else:
      st.toggle("🌫️ 안개 (고급 전용)", value=False, disabled=True, help="안개(❓) 기믹은 '고급' 난이도에서만 켜고 끌 수 있습니다.")
  with c_hint:
    h_lbl = "💡 힌트 사용 완료" if st.session_state.ms_hint_used else "💡 돌파 힌트 (1회)"
    if st.button(h_lbl, disabled=st.session_state.ms_hint_used or st.session_state.ms_game_over, use_container_width=True):
      use_hint()
      st.rerun()

  if st.session_state.ms_flag_warning:
    st.warning("⚠️ 깃발은 총 지뢰 개수만큼만 꽂을 수 있습니다! 기존 깃발을 먼저 해제해 주세요.")

  st.divider()

  rows, cols = st.session_state.ms_rows, st.session_state.ms_cols
  apply_board_style(cols)
  with st.container(key="ms_board_box"):
    for r in range(rows):
      g_cols = st.columns(cols)
      for c in range(cols):
        with g_cols[c]:
          chord = is_chord_ready(r, c)
          dis = st.session_state.ms_game_over or (st.session_state.ms_revealed[r][c] and not chord)
          if st.button(
            get_cell_label(r, c),
            key=f"ms_cell_{r}_{c}",
            disabled=dis,
            help="주변 닫힌 칸 한 번에 열기 (코드 열기)" if chord else None,
            use_container_width=True,
          ):
            handle_cell_click(r, c)
            st.rerun()

  st.divider()
  if st.session_state.ms_game_over:
    if st.session_state.ms_is_win:
      st.balloons()
      st.success("🎉 대단합니다! 모든 지뢰를 완벽히 피하고 보드를 클리어했습니다! (JSON 기록 완료)")
    else:
      st.error("💥 지뢰(💥)가 폭발했습니다! 숨겨진 지뢰(💣)와 오답 깃발(❌)을 확인하고 다시 도전해 보세요.")


if __name__ == "__main__":
  run()
