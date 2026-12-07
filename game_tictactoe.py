import random
import time
import data_manager as dm
import streamlit as st

ai_delay = 0.6  # 플레이어 착수 후 AI 응수 대기 시간(초)


# 틱택토 보드 및 상태 변수 초기화
def reset_tictactoe_game():
  st.session_state.ttt_board = [""] * 9
  st.session_state.ttt_game_over = False
  st.session_state.ttt_winner = None
  st.session_state.ttt_moves = 0
  st.session_state.ttt_ai_thinking = False


# 세션에 보드 상태가 없을 때만 최초 초기화
def init_tictactoe_state():
  if "ttt_board" not in st.session_state:
    reset_tictactoe_game()


# 3x3 보드판과 버튼을 정사각형으로 유지하는 CSS 적용
def apply_square_board_style():
  st.markdown(
    """
    <style>
    .st-key-ttt_board_box {
      max-width: 360px;
      margin: 0 auto;
    }
    .st-key-ttt_board_box button {
      aspect-ratio: 1 / 1;
      width: 100%;
      height: auto;
      min-height: 96px;
      border-radius: 12px;
    }
    .st-key-ttt_board_box button p {
      font-size: 2rem;
      font-weight: 700;
      line-height: 1;
    }
    </style>
    """,
    unsafe_allow_html=True,
  )


# 가로·세로·대각선 승리 또는 무승부 판정
def check_winner(board: list):
  lines = (
    (0, 1, 2), (3, 4, 5), (6, 7, 8),
    (0, 3, 6), (1, 4, 7), (2, 5, 8),
    (0, 4, 8), (2, 4, 6),
  )
  for a, b, c in lines:
    if board[a] != "" and board[a] == board[b] == board[c]:
      return board[a]
  return "DRAW" if "" not in board else None


# AI("X")의 공격·수비·무작위 착수 위치 결정
def get_ai_move(board: list):
  empties = [i for i, cell in enumerate(board) if cell == ""]
  if not empties:
    return None

  # 즉시 승리("X") -> 상대 3목 방어("O") 순으로 탐색
  for mark in ("X", "O"):
    for idx in empties:
      tmp = board.copy()
      tmp[idx] = mark
      if check_winner(tmp) == mark:
        return idx

  return random.choice(empties)


# 플레이어("O") 착수 처리 및 AI 턴 전환
def handle_player_move(idx: int):
  if (
    st.session_state.ttt_game_over
    or st.session_state.ttt_ai_thinking
    or st.session_state.ttt_board[idx] != ""
  ):
    return

  st.session_state.ttt_board[idx] = "O"
  st.session_state.ttt_moves += 1

  res = check_winner(st.session_state.ttt_board)
  if res in ("O", "DRAW"):
    st.session_state.ttt_game_over = True
    st.session_state.ttt_winner = res
    if res == "O":
      dm.record_game_result(
        "tictactoe", is_win=True, score=st.session_state.ttt_moves, lower_is_better=True
      )
    else:
      dm.record_game_result("tictactoe", is_win=False)
  else:
    st.session_state.ttt_ai_thinking = True


# AI("X") 착수 실행 및 승패 판정
def handle_ai_move():
  ai_i = get_ai_move(st.session_state.ttt_board)
  if ai_i is not None:
    st.session_state.ttt_board[ai_i] = "X"

  res = check_winner(st.session_state.ttt_board)
  if res in ("X", "DRAW"):
    st.session_state.ttt_game_over = True
    st.session_state.ttt_winner = res
    dm.record_game_result("tictactoe", is_win=False)

  st.session_state.ttt_ai_thinking = False


# 틱택토 게임 메인 UI 및 진행 루프
def run():
  init_tictactoe_state()
  apply_square_board_style()

  st.header("⭕ 2. 틱택토")
  st.markdown("3×3 정사각형 보드판에서 가로·세로·대각선 **3목**을 먼저 완성해 보세요!")

  c_p, c_ai = st.columns(2)
  with c_p:
    st.info("👤 **플레이어 (나): 🔵 파란 동그라미**")
  with c_ai:
    st.error("🤖 **AI (컴퓨터): ❌ 빨간 엑스**")

  c_inf, c_btn = st.columns([3, 1])
  with c_inf:
    if st.session_state.ttt_game_over:
      st.info("🏁 게임이 종료되었습니다. 새 게임을 시작해 보세요!")
    elif st.session_state.ttt_ai_thinking:
      st.warning("🤖 AI(❌)가 다음 수를 고민하고 있습니다...")
    else:
      st.info(
        f"🎯 현재 진행 턴: **{st.session_state.ttt_moves}수** | 👤 **플레이어(🔵)** 차례입니다!"
      )
  with c_btn:
    if st.button("🔄 새 게임 시작", use_container_width=True):
      reset_tictactoe_game()
      st.rerun()

  st.divider()

  # 3x3 보드 버튼 격자 렌더링
  board = st.session_state.ttt_board
  marks = {"O": "🔵", "X": "❌"}
  with st.container(key="ttt_board_box"):
    for row in range(3):
      cols = st.columns(3)
      for col in range(3):
        idx = row * 3 + col
        val = board[idx]
        lbl = marks.get(val, " ")
        dis = (val != "") or st.session_state.ttt_game_over or st.session_state.ttt_ai_thinking
        with cols[col]:
          if st.button(lbl, key=f"ttt_cell_{idx}", disabled=dis, use_container_width=True):
            handle_player_move(idx)
            st.rerun()

  # 플레이어 착수 표시 후 AI 차례 실행
  if st.session_state.ttt_ai_thinking and not st.session_state.ttt_game_over:
    time.sleep(ai_delay)
    handle_ai_move()
    st.rerun()

  st.divider()

  # 게임 종료 시 결과 배너 출력
  if st.session_state.ttt_game_over:
    if st.session_state.ttt_winner == "O":
      moves = st.session_state.ttt_moves
      st.balloons()
      st.success(f"🎉 축하합니다! 플레이어(🔵)가 **{moves}수** 만에 AI(❌)를 이겼습니다! (JSON 기록 완료)")
    elif st.session_state.ttt_winner == "X":
      st.error("💥 아쉽습니다! AI(❌)가 먼저 3목을 완성했습니다.")
    else:
      st.warning("🤝 무승부입니다! 팽팽한 승부였네요.")
