from collections import deque
import random
import time
import data_manager as dm
import streamlit as st

rows, cols = 20, 10  # 표준 20행 x 10열 테트리스 보드 크기
win_score = 1000     # 솔로 플레이 승리 기준 점수

# 7종 테트로미노: (보드 숫자 ID, 블록 색상 HEX, 기준점 대비 4칸 상대 좌표)
shapes = {
  "I": (1, "#00F0F0", [(1, 0), (1, 1), (1, 2), (1, 3)]),
  "O": (2, "#F0F000", [(0, 1), (0, 2), (1, 1), (1, 2)]),
  "T": (3, "#A000F0", [(0, 1), (1, 0), (1, 1), (1, 2)]),
  "S": (4, "#00F000", [(0, 1), (0, 2), (1, 0), (1, 1)]),
  "Z": (5, "#F00000", [(0, 0), (0, 1), (1, 1), (1, 2)]),
  "J": (6, "#0000F0", [(0, 0), (1, 0), (1, 1), (1, 2)]),
  "L": (7, "#F0A000", [(0, 2), (1, 0), (1, 1), (1, 2)]),
}
colors = {info[0]: info[1] for info in shapes.values()}  # ID(1~7) -> HEX 색상 매핑
points = {1: 100, 2: 300, 3: 500, 4: 800}               # 동시 삭제 줄 수별 기본 배점


# 7-Bag 랜덤 방식: 7종 블록을 한 가방에 담아 섞은 뒤 대기열이 7개 미만일 때 보충
def refill_bag(q: deque):
  while len(q) < 7:
    bag = list(shapes.keys())
    random.shuffle(bag)
    q.extend(bag)


# 블록의 4개 칸이 벽/바닥/기존 고정 블록과 충돌하지 않는지 검사
def is_valid_position(bd: list[list[int]], cells: list[tuple[int, int]], row: int, col: int) -> bool:
  for dr, dc in cells:
    r, c = row + dr, col + dc
    # 좌우 벽(0~9)과 바닥(20 미만) 경계 이탈 확인
    if c < 0 or c >= cols or r >= rows:
      return False
    # 보드 내부(r >= 0)에 이미 고정된 블록 숫자(1~7)가 있으면 충돌
    if r >= 0 and bd[r][c] != 0:
      return False
  return True


# 게임 오버 확정 및 JSON 전적 기록
def end_tetris_game():
  st.session_state.tet_cur = None
  st.session_state.tet_over = True
  score = st.session_state.tet_score
  dm.record_game_result("tetris", is_win=(score >= win_score), score=score, lower_is_better=False)


# 테트리스 세션 상태 최초 초기화
def init_tetris_state():
  if "game_data" not in st.session_state:
    st.session_state.game_data = dm.load_data()
  if "tet_board" not in st.session_state or "tet_cur" not in st.session_state:
    reset_tetris_game()


# 새 게임 시작 시 보드·대기열·점수·레벨·Hold 상태 전체 초기화
def reset_tetris_game():
  st.session_state.tet_board = [[0] * cols for _ in range(rows)]
  st.session_state.tet_q = deque()
  refill_bag(st.session_state.tet_q)
  st.session_state.tet_hold = None
  st.session_state.tet_held = False
  st.session_state.tet_score = 0
  st.session_state.tet_lines = 0
  st.session_state.tet_lv = 1
  st.session_state.tet_pause = False
  st.session_state.tet_over = False
  st.session_state.tet_drop_t = time.time()
  spawn_piece()


# 대기열에서 다음 블록을 상단 중앙 (0, 3)에 스폰하고, 자리가 없으면 게임 오버 처리
def spawn_piece():
  refill_bag(st.session_state.tet_q)
  ptype = st.session_state.tet_q.popleft()
  cells = list(shapes[ptype][2])
  sr, sc = 0, 3
  if not is_valid_position(st.session_state.tet_board, cells, sr, sc):
    end_tetris_game()
    return
  st.session_state.tet_cur = {"type": ptype, "cells": cells, "row": sr, "col": sc}


# 현재 블록을 수직 낙하시켰을 때 닿기 직전의 최하단 착지 행(고스트 피스) 탐색
def get_ghost_row() -> int:
  cur = st.session_state.tet_cur
  if cur is None:
    return 0
  g_row = cur["row"]
  while is_valid_position(st.session_state.tet_board, cur["cells"], g_row + 1, cur["col"]):
    g_row += 1
  return g_row


# 현재 블록을 (dr, dc)만큼 이동 시도하고 성공 여부 반환
def try_move(dr: int, dc: int) -> bool:
  cur = st.session_state.tet_cur
  if cur is None or st.session_state.tet_over or st.session_state.tet_pause:
    return False
  nr, nc = cur["row"] + dr, cur["col"] + dc
  if is_valid_position(st.session_state.tet_board, cur["cells"], nr, nc):
    cur["row"], cur["col"] = nr, nc
    return True
  return False


# 시계 방향 90도 회전 및 벽·바닥 충돌 시 Wall Kick 보정 적용
def try_rotate():
  cur = st.session_state.tet_cur
  if cur is None or st.session_state.tet_over or st.session_state.tet_pause:
    return
  ptype = cur["type"]
  if ptype == "O":  # O 블록은 대칭 정사각형이라 회전 불필요
    return

  # I 블록은 4x4 박스(n=4), 나머지는 3x3 박스(n=3) 기준으로 (r, c) -> (c, n-1-r) 회전
  n = 4 if ptype == "I" else 3
  rot = [(c, n - 1 - r) for r, c in cur["cells"]]

  # 제자리 실패 시 좌우 1~2칸·위 1칸 오프셋을 순서대로 시험해 첫 유효 위치 채택
  for kr, kc in [(0, 0), (0, -1), (0, 1), (0, -2), (0, 2), (-1, 0)]:
    if is_valid_position(st.session_state.tet_board, rot, cur["row"] + kr, cur["col"] + kc):
      cur["cells"] = rot
      cur["row"] += kr
      cur["col"] += kc
      return


# 현재 블록을 보드에 고정한 뒤 꽉 찬 행 제거, 점수·레벨 갱신, 다음 블록 스폰
def lock_and_clear():
  cur = st.session_state.tet_cur
  if cur is None:
    return

  bd = st.session_state.tet_board
  pid = shapes[cur["type"]][0]
  for dr, dc in cur["cells"]:
    r, c = cur["row"] + dr, cur["col"] + dc
    if 0 <= r < rows and 0 <= c < cols:
      bd[r][c] = pid

  # 빈 칸(0)이 하나라도 남아 있는 행만 남기고 꽉 찬 행 제거
  rem = [row for row in bd if any(cell == 0 for cell in row)]
  clr = rows - len(rem)
  if clr > 0:
    # 지운 줄 수만큼 상단에 빈 행을 채워 위쪽 블록을 아래로 이동
    st.session_state.tet_board = [[0] * cols for _ in range(clr)] + rem
    st.session_state.tet_lines += clr
    st.session_state.tet_score += points.get(clr, 0) * st.session_state.tet_lv
    # 누적 10줄 삭제마다 레벨 +1 상승
    st.session_state.tet_lv = 1 + (st.session_state.tet_lines // 10)

  st.session_state.tet_held = False
  st.session_state.tet_drop_t = time.time()
  spawn_piece()


# 고스트 피스 행까지 즉시 낙하 후 거리×2 보너스 지급 및 블록 고정
def hard_drop():
  cur = st.session_state.tet_cur
  if cur is None or st.session_state.tet_over or st.session_state.tet_pause:
    return
  g_row = get_ghost_row()
  st.session_state.tet_score += max(0, g_row - cur["row"]) * 2
  cur["row"] = g_row
  lock_and_clear()


# 현재 블록을 보관함(Hold)에 저장하거나 기존 보관 블록과 턴당 1회 교체
def hold_piece():
  cur = st.session_state.tet_cur
  if cur is None or st.session_state.tet_held or st.session_state.tet_over or st.session_state.tet_pause:
    return

  cur_t, hold_t = cur["type"], st.session_state.tet_hold
  if hold_t is None:
    st.session_state.tet_hold = cur_t
    spawn_piece()
  else:
    st.session_state.tet_hold = cur_t
    cells = list(shapes[hold_t][2])
    if is_valid_position(st.session_state.tet_board, cells, 0, 3):
      st.session_state.tet_cur = {"type": hold_t, "cells": cells, "row": 0, "col": 3}
    else:
      end_tetris_game()

  st.session_state.tet_held = True


# 20x10 보드(현재 블록 > 고정 블록 > 고스트 피스 > 빈 칸 순)를 CSS Grid HTML로 변환
def render_board_html() -> str:
  bd, cur = st.session_state.tet_board, st.session_state.tet_cur
  act, gh, acol = set(), set(), "#FFFFFF"
  if cur is not None:
    acol = shapes[cur["type"]][1]
    g_row = get_ghost_row()
    for dr, dc in cur["cells"]:
      act.add((cur["row"] + dr, cur["col"] + dc))
      gh.add((g_row + dr, cur["col"] + dc))

  html = []
  for r in range(rows):
    for c in range(cols):
      if (r, c) in act:
        style = f"background:{acol}; border:1px solid rgba(255,255,255,0.45);"
      elif bd[r][c] != 0:
        col = colors.get(bd[r][c], "#888888")
        style = f"background:{col}; border:1px solid rgba(255,255,255,0.28);"
      elif (r, c) in gh:
        style = f"background:rgba(255,255,255,0.06); border:1.5px dashed {acol};"
      else:
        style = "background:#111827; border:1px solid #1F2937;"
      html.append(f"<div style='width:24px; height:24px; box-sizing:border-box; border-radius:3px; {style}'></div>")

  return (
    "<div style='display:grid; grid-template-columns:repeat(10, 24px); "
    "gap:2px; padding:8px; background:#0B1120; border:2px solid #334155; "
    "border-radius:10px; width:max-content; margin:0 auto;'>"
    + "".join(html)
    + "</div>"
  )


# NEXT / HOLD 미리보기용 3x4 미니 격자 HTML 생성
def render_preview_html(ptype: str | None) -> str:
  act, col = set(), "#FFFFFF"
  if ptype and ptype in shapes:
    col = shapes[ptype][1]
    act = set(shapes[ptype][2])

  html = []
  for r in range(3):
    for c in range(4):
      style = (
        f"background:{col}; border:1px solid rgba(255,255,255,0.4);"
        if (r, c) in act
        else "background:#111827; border:1px solid #1F2937;"
      )
      html.append(f"<div style='width:18px; height:18px; box-sizing:border-box; border-radius:3px; {style}'></div>")

  return (
    "<div style='display:grid; grid-template-columns:repeat(4, 18px); "
    "gap:2px; padding:6px; background:#0B1120; border:1px solid #334155; "
    "border-radius:8px; width:max-content;'>"
    + "".join(html)
    + "</div>"
  )


# 0.8초 주기 자동 낙하 중력 처리 및 보드·조작 버튼·점수판 부분 렌더링
@st.fragment(run_every=0.8)
def render_tetris_playfield():
  # 레벨에 따라 낙하 주기(0.8초 -> 최소 0.25초)를 계산해 경과 시에만 1칸 낙하
  if not st.session_state.tet_over and not st.session_state.tet_pause:
    dt = max(0.25, 0.8 - (st.session_state.tet_lv - 1) * 0.06)
    if time.time() - st.session_state.tet_drop_t >= dt:
      st.session_state.tet_drop_t = time.time()
      if not try_move(1, 0):
        lock_and_clear()

  c_bd, c_side = st.columns([1.4, 1])

  with c_bd:
    st.markdown(render_board_html(), unsafe_allow_html=True)
    st.write("")

    dis = st.session_state.tet_over or st.session_state.tet_pause
    c1, c2, c3, c4 = st.columns(4)
    with c1:
      if st.button("⬅️ 좌", key="tet_btn_left", disabled=dis, use_container_width=True):
        try_move(0, -1)
        st.rerun()
    with c2:
      if st.button("🔄 회전", key="tet_btn_rot", disabled=dis, use_container_width=True):
        try_rotate()
        st.rerun()
    with c3:
      if st.button("⬇️ 아래", key="tet_btn_down", disabled=dis, use_container_width=True):
        if not try_move(1, 0):
          lock_and_clear()
        st.rerun()
    with c4:
      if st.button("➡️ 우", key="tet_btn_right", disabled=dis, use_container_width=True):
        try_move(0, 1)
        st.rerun()

    c_drop, c_hold = st.columns(2)
    with c_drop:
      if st.button("⏬ 하드 드롭", key="tet_btn_drop", type="primary", disabled=dis, use_container_width=True):
        hard_drop()
        st.rerun()
    with c_hold:
      h_dis = dis or st.session_state.tet_held
      if st.button("📦 홀드 (Hold)", key="tet_btn_hold", disabled=h_dis, use_container_width=True):
        hold_piece()
        st.rerun()

  with c_side:
    m1, m2, m3 = st.columns(3)
    m1.metric("점수", f"{st.session_state.tet_score}점")
    m2.metric("삭제 줄", f"{st.session_state.tet_lines}줄")
    m3.metric("레벨", f"Lv.{st.session_state.tet_lv}")

    st.divider()
    c_nxt, c_hld = st.columns(2)
    with c_nxt:
      nxt = st.session_state.tet_q[0] if st.session_state.tet_q else None
      st.caption("⏭️ NEXT 블록")
      st.markdown(render_preview_html(nxt), unsafe_allow_html=True)
    with c_hld:
      st.caption("📦 HOLD 블록")
      st.markdown(render_preview_html(st.session_state.tet_hold), unsafe_allow_html=True)

    st.divider()
    if st.session_state.tet_over:
      score = st.session_state.tet_score
      if score >= win_score:
        st.balloons()
        st.success(f"🎉 목표 달성 승리! 최종 점수: **{score}점** (JSON 기록 완료)")
      else:
        st.error(f"💥 게임 오버! 최종 점수: **{score}점** (목표 {win_score}점)")
    elif st.session_state.tet_pause:
      st.warning("⏸️ 일시정지 상태입니다. '재개' 버튼을 누르면 계속 진행됩니다.")
    else:
      st.info(f"🎯 목표 점수: **{win_score}점** 이상 달성 시 승리!")


# 테트리스 메인 UI 및 상단 제어 버튼 렌더링
def run():
  init_tetris_state()

  st.header("🧱 11. 테트리스 (Tetris)")
  st.markdown(
    "7종 테트로미노를 이동·회전해 가로 줄을 완성하세요! "
    f"**{win_score}점** 이상 달성 후 종료되면 승리 전적으로 기록됩니다."
  )

  c_inf, c_pau, c_rst = st.columns([2.5, 1, 1])
  with c_inf:
    st.caption("💡 고스트 피스(점선)로 착지 위치를 미리 보고, 아래 버튼으로 빠르게 조작할 수 있습니다.")
  with c_pau:
    p_lbl = "▶️ 재개" if st.session_state.tet_pause else "⏸️ 일시정지"
    if st.button(p_lbl, key="tet_btn_pause", disabled=st.session_state.tet_over, use_container_width=True):
      st.session_state.tet_pause = not st.session_state.tet_pause
      st.session_state.tet_drop_t = time.time()
      st.rerun()
  with c_rst:
    if st.button("🔄 새 게임 시작", key="tet_btn_reset", use_container_width=True):
      reset_tetris_game()
      st.rerun()

  st.divider()
  render_tetris_playfield()


if __name__ == "__main__":
  run()
