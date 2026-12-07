import random
import data_manager as dm
import streamlit as st


# 숫자 야구 게임 상태를 새 판 기준으로 초기화
def reset_baseball_game():
  st.session_state.bb_secret = random.sample(range(1, 10), 3)
  st.session_state.bb_history = []
  st.session_state.bb_game_over = False
  st.session_state.bb_is_win = False


# 세션에 상태 키가 없을 때만 최초 초기화 수행
def init_baseball_state():
  if "bb_secret" not in st.session_state:
    reset_baseball_game()


# 입력값이 중복 없는 1~9 사이의 3자리 숫자인지 검증
def validate_input(u_in: str) -> tuple[bool, str]:
  if not u_in.isdigit() or len(u_in) != 3:
    return False, "⚠️ 1~9 사이의 숫자 3자리를 정확히 입력해 주세요! (예: 482)"
  if "0" in u_in:
    return False, "⚠️ 숫자 0은 사용할 수 없습니다. 1~9 사이의 숫자를 입력해 주세요!"
  if len(set(u_in)) != 3:
    return False, "⚠️ 중복되지 않는 서로 다른 숫자 3개를 입력해 주세요! (예: 123)"
  return True, ""


# 정답과 입력값을 비교해 스트라이크/볼 개수 계산
def judge_strike_ball(secret: list, g_str: str) -> tuple[int, int]:
  guess = [int(ch) for ch in g_str]
  s = sum(1 for i, n in enumerate(guess) if n == secret[i])
  b = sum(1 for i, n in enumerate(guess) if n != secret[i] and n in secret)
  return s, b


# 숫자 야구 게임 메인 UI 및 진행 루프
def run():
  init_baseball_state()

  st.header("⚾ 1. 숫자 야구 게임")
  st.markdown("컴퓨터가 생각한 **1~9 사이의 중복 없는 3자리 숫자**를 **최대 9번** 안에 맞혀보세요!")

  c_inf, c_btn = st.columns([3, 1])
  with c_inf:
    left = 9 - len(st.session_state.bb_history)
    st.info(f"🎯 남은 기회: **{left}회** / 총 9회")
  with c_btn:
    if st.button("🔄 새 게임 시작", use_container_width=True):
      reset_baseball_game()
      st.rerun()

  st.divider()

  # 게임 진행 중일 때만 입력 폼 표시
  if not st.session_state.bb_game_over:
    with st.form(key="baseball_form", clear_on_submit=True):
      guess = st.text_input("3자리 숫자 입력 (예: 381)", max_chars=3, placeholder="숫자 3자리 입력")
      sub = st.form_submit_button("투구하기 (제출)", use_container_width=True)

    if sub:
      val = guess.strip()
      ok, err = validate_input(val)
      if not ok:
        st.error(err)
      else:
        s, b = judge_strike_ball(st.session_state.bb_secret, val)
        cnt = len(st.session_state.bb_history) + 1
        r_txt = "🚫 OUT" if (s == 0 and b == 0) else f"🟡 {s}S {b}B"
        st.session_state.bb_history.append({
          "시도": f"{cnt}회차",
          "입력 숫자": val,
          "판정 결과": r_txt,
        })

        # 3스트라이크 승리 또는 9회 소진 패배 판정
        if s == 3:
          st.session_state.bb_game_over = True
          st.session_state.bb_is_win = True
          dm.record_game_result("baseball", is_win=True, score=cnt, lower_is_better=True)
        elif cnt >= 9:
          st.session_state.bb_game_over = True
          st.session_state.bb_is_win = False
          dm.record_game_result("baseball", is_win=False)
        st.rerun()

  # 게임 종료 시 결과 배너 출력
  if st.session_state.bb_game_over:
    ans = "".join(map(str, st.session_state.bb_secret))
    if st.session_state.bb_is_win:
      tries = len(st.session_state.bb_history)
      st.balloons()
      st.success(f"🎉 정답입니다! **{tries}번** 만에 비밀 숫자 **{ans}**을(를) 맞혔습니다! (JSON 기록 완료)")
    else:
      st.error(f"💥 아쉽습니다! 9번의 기회를 모두 사용했습니다. 정답은 **{ans}**이었습니다.")

  # 추리 기록 표 출력 (최신순)
  if st.session_state.bb_history:
    st.subheader("📋 추리 기록 보드")
    st.table(st.session_state.bb_history[::-1])
