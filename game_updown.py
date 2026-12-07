import random
import data_manager as dm
import streamlit as st

lim_min, lim_max = 0, 1000
def_min, def_max = 0, 100
min_span = 10  # 최소 허용 구간 크기


# 구간 크기에 비례한 최대 입력 기회(이진 탐색 기준) 계산
def calculate_max_attempts(lo_lim: int, hi_lim: int) -> int:
  span = max(min_span, hi_lim - lo_lim + 1)
  return max(4, span.bit_length())


# 슬라이더 범위가 최소 구간 미만이면 10개 이상이 되도록 보정
def clamp_range(s_min: int, s_max: int) -> tuple[int, int]:
  if s_max - s_min + 1 >= min_span:
    return s_min, s_max
  a_max = min(lim_max, s_min + min_span - 1)
  a_min = max(lim_min, a_max - min_span + 1)
  return a_min, a_max


# 새 게임 또는 범위 변경 시 정답·기회·추리 구간 재설정
def reset_updown_game(n_min: int = None, n_max: int = None):
  if n_min is not None and n_max is not None:
    st.session_state.ud_min_num, st.session_state.ud_max_num = clamp_range(n_min, n_max)

  lo_lim = st.session_state.ud_min_num
  hi_lim = st.session_state.ud_max_num
  st.session_state.ud_max_attempts = calculate_max_attempts(lo_lim, hi_lim)
  st.session_state.ud_secret = random.randint(lo_lim, hi_lim)
  st.session_state.ud_low = lo_lim
  st.session_state.ud_high = hi_lim
  st.session_state.ud_history = []
  st.session_state.ud_last_hint = None
  st.session_state.ud_game_over = False
  st.session_state.ud_is_win = False


# 세션에 업 앤 다운 상태 최초 초기화
def init_updown_state():
  if "game_data" not in st.session_state:
    st.session_state.game_data = dm.load_data()
  if "ud_secret" not in st.session_state:
    st.session_state.ud_min_num = def_min
    st.session_state.ud_max_num = def_max
    reset_updown_game()


# 입력값이 정수이며 현재 좁혀진 구간 내부인지 검증
def validate_input(u_in: str) -> tuple[bool, str]:
  lo_lim, hi_lim = st.session_state.ud_min_num, st.session_state.ud_max_num
  low, high = st.session_state.ud_low, st.session_state.ud_high

  if not u_in.isdigit():
    return False, f"⚠️ {lo_lim}~{hi_lim} 사이의 정수를 정확히 입력해 주세요!"

  guess = int(u_in)
  if not (lo_lim <= guess <= hi_lim):
    return False, f"⚠️ 설정된 전체 범위({lo_lim} ~ {hi_lim})를 벗어났습니다!"
  if not (low <= guess <= high):
    return False, f"⚠️ 이미 힌트로 좁혀진 구간({low} ~ {high}) 안의 숫자를 입력해 주세요! (기회 차감 없음)"
  return True, ""


# 정답과의 거리 비율에 따른 온도 힌트 태그 반환
def get_proximity_tag(secret: int, guess: int, span: int) -> str:
  diff = abs(secret - guess)
  if diff == 0:
    return "🎯 정확히 일치!"
  if diff <= max(2, round(span * 0.02)):
    return "🔥 초근접!"
  if diff <= max(5, round(span * 0.08)):
    return "♨️ 꽤 가까움"
  if diff <= max(15, round(span * 0.25)):
    return "🌬️ 보통 거리"
  return "🧊 아주 멈"


# 정답과 추측값 비교 결과 반환
def judge_updown(secret: int, guess: int) -> str:
  if guess < secret:
    return "UP"
  if guess > secret:
    return "DOWN"
  return "CORRECT"


# 추측 입력 처리, 범위 축소, 승패 및 JSON 기록 저장
def handle_guess(guess: int):
  secret = st.session_state.ud_secret
  max_try = st.session_state.ud_max_attempts
  span = st.session_state.ud_max_num - st.session_state.ud_min_num + 1

  res = judge_updown(secret, guess)
  tag = get_proximity_tag(secret, guess, span)
  cnt = len(st.session_state.ud_history) + 1

  if res == "UP":
    st.session_state.ud_low = max(st.session_state.ud_low, guess + 1)
    r_txt = f"🔼 UP (더 큰 숫자) · {tag}"
  elif res == "DOWN":
    st.session_state.ud_high = min(st.session_state.ud_high, guess - 1)
    r_txt = f"🔽 DOWN (더 작은 숫자) · {tag}"
  else:
    r_txt = "🎯 정답!"

  st.session_state.ud_last_hint = r_txt
  st.session_state.ud_history.append({
    "시도": f"{cnt} / {max_try}회",
    "입력 숫자": guess,
    "판정 결과": r_txt,
    "남은 범위": "정답 확인!" if res == "CORRECT" else f"{st.session_state.ud_low} ~ {st.session_state.ud_high}",
  })

  if res == "CORRECT":
    st.session_state.ud_game_over = True
    st.session_state.ud_is_win = True
    dm.record_game_result("updown", is_win=True, score=cnt, lower_is_better=True)
  elif cnt >= max_try:
    st.session_state.ud_game_over = True
    st.session_state.ud_is_win = False
    dm.record_game_result("updown", is_win=False)


# 현재 생존한 추리 구간 위치와 비율을 막대 바로 시각화
def render_narrowed_range_bar():
  lo_lim, hi_lim = st.session_state.ud_min_num, st.session_state.ud_max_num
  low, high = st.session_state.ud_low, st.session_state.ud_high

  span = max(1, hi_lim - lo_lim)
  l_pct = ((low - lo_lim) / span) * 100
  w_pct = max(2.0, ((high - low) / span) * 100)
  c_left = high - low + 1
  c_tot = hi_lim - lo_lim + 1

  st.markdown(
    f"""
    <div style="margin: 4px 0 14px 0;">
      <div style="display:flex; justify-content:space-between; font-size:0.86rem; margin-bottom:4px; opacity:0.85;">
        <span>최소 <b>{lo_lim}</b></span>
        <span>🔎 현재 생존 구간: <b>{low} ~ {high}</b> (후보 <b>{c_left}개</b> / 총 {c_tot}개)</span>
        <span>최대 <b>{hi_lim}</b></span>
      </div>
      <div style="width:100%; height:14px; background:rgba(128,128,128,0.18); border-radius:7px; position:relative; overflow:hidden;">
        <div style="position:absolute; left:{l_pct:.2f}%; width:{w_pct:.2f}%; height:100%; background:linear-gradient(90deg, #3b82f6, #2563eb); border-radius:7px;"></div>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
  )


# 업 앤 다운 게임 메인 UI 및 진행 루프
def run():
  init_updown_state()

  st.header("🔢 4. 업 앤 다운")
  st.markdown(
    "**0 ~ 1000** 사이에서 원하는 숫자 범위를 바(Bar)로 자유롭게 설정해 보세요! "
    "설정한 범위 크기에 따라 **최대 입력 횟수가 유동적으로 자동 조절**됩니다."
  )

  # 상단 범위 설정 슬라이더 및 새 게임 버튼
  with st.container(border=True):
    c_sl, c_rst = st.columns([3.5, 1])
    with c_sl:
      s_min, s_max = st.slider(
        "🎚️ 추리할 숫자 범위 설정 (0 ~ 1000)",
        min_value=lim_min,
        max_value=lim_max,
        value=(st.session_state.ud_min_num, st.session_state.ud_max_num),
        step=1,
      )
    with c_rst:
      st.write("")
      if st.button("🔄 새 게임 시작", use_container_width=True):
        reset_updown_game()
        st.rerun()

    a_min, a_max = clamp_range(s_min, s_max)
    if a_min != st.session_state.ud_min_num or a_max != st.session_state.ud_max_num:
      reset_updown_game(a_min, a_max)
      st.rerun()

  max_try = st.session_state.ud_max_attempts
  used = len(st.session_state.ud_history)
  left = max_try - used
  tot_c = st.session_state.ud_max_num - st.session_state.ud_min_num + 1

  c_try, c_sp = st.columns(2)
  with c_try:
    st.info(f"🎯 남은 입력 기회: **{left}회** / 총 **{max_try}회** *(범위 {tot_c}개 기준 자동 산출)*")
  with c_sp:
    st.info(f"📏 현재 추리 범위: **{st.session_state.ud_low} ~ {st.session_state.ud_high}**")

  render_narrowed_range_bar()
  st.divider()

  # 게임 진행 중 숫자 입력 폼
  if not st.session_state.ud_game_over:
    if st.session_state.ud_last_hint:
      st.warning(f"💡 직전 판정: **{st.session_state.ud_last_hint}**")

    mid = (st.session_state.ud_low + st.session_state.ud_high) // 2
    with st.form(key="updown_form", clear_on_submit=True):
      u_in = st.text_input(
        f"숫자 입력 ({st.session_state.ud_low} ~ {st.session_state.ud_high})",
        placeholder=f"정수 입력 후 Enter (현재 중앙값: {mid})",
      )
      sub = st.form_submit_button("확인 (제출)", use_container_width=True)

    if sub:
      val = u_in.strip()
      ok, err = validate_input(val)
      if not ok:
        st.error(err)
      else:
        handle_guess(int(val))
        st.rerun()

  # 게임 종료 시 결과 배너 출력
  if st.session_state.ud_game_over:
    secret = st.session_state.ud_secret
    rng = f"{st.session_state.ud_min_num}~{st.session_state.ud_max_num}"
    if st.session_state.ud_is_win:
      st.balloons()
      st.success(
        f"🎉 정답입니다! `{rng}` 범위에서 **{used}번** 만에 "
        f"비밀 숫자 **{secret}**을(를) 맞혔습니다! (JSON 기록 완료)"
      )
    else:
      st.error(
        f"💥 아쉽습니다! 주어진 **{max_try}번**의 기회를 모두 사용했습니다. "
        f"정답은 **{secret}**이었습니다."
      )

  # 시도 기록 보드 출력
  if st.session_state.ud_history:
    st.subheader("📋 추리 기록 보드")
    st.table(st.session_state.ud_history[::-1])


if __name__ == "__main__":
  run()
