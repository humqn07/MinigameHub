import random
import time
import numpy as np
import pandas as pd
import streamlit as st
import data_manager as dm


# 홀짝 맞추기 전용 세션 상태 초기화
def init_oddeven_session_state():
  defaults = {
    "oddeven_mode": "🎲 운으로 맞추기",
    "oddeven_streak": 0,
    "oddeven_dice_list": [],
    "oddeven_start_time": 0.0,
    "oddeven_active": False,
    "oddeven_history": [],
    "oddeven_last_result": None,
    "oddeven_time_limit": 5,
  }
  for k, v in defaults.items():
    if k not in st.session_state:
      st.session_state[k] = v


# 지정한 개수와 면체 수로 무작위 주사위 눈 목록 생성
def roll_dice_set(dice_count, dice_sides):
  return [random.randint(1, dice_sides) for _ in range(dice_count)]


# 주사위 합계의 홀짝 및 제한 시간 판정 후 세션·JSON에 저장
def judge_parity_and_save(mode_name, dice_list, user_choice, elapsed_time=None, time_limit=None):
  total = sum(dice_list)
  parity = "홀수" if total % 2 != 0 else "짝수"
  timeout = elapsed_time is not None and time_limit is not None and elapsed_time > time_limit

  if timeout:
    is_win = False
    st.session_state.oddeven_streak = 0
    badge, status = "⏰ 시간 초과!", "시간초과"
    msg = (
      f"⏰ 시간 초과! (제한 시간 {time_limit}초 / 소요 시간 {elapsed_time:.2f}초) "
      f"— 실제 합계는 {total}({parity})였습니다."
    )
  elif user_choice == parity:
    is_win = True
    st.session_state.oddeven_streak += 1
    badge, status = "🎉 정답!", "승리"
    t_txt = f"소요 시간: {elapsed_time:.2f}초 / " if elapsed_time is not None else ""
    msg = f"🎉 정답! 합계 {total}은(는) '{parity}'입니다. ({t_txt}현재 {st.session_state.oddeven_streak}연승)"
  else:
    is_win = False
    st.session_state.oddeven_streak = 0
    badge, status = "❌ 오답!", "오답"
    t_txt = f" (소요 시간: {elapsed_time:.2f}초)" if elapsed_time is not None else ""
    msg = f"❌ 오답! 합계 {total}은(는) '{parity}'입니다.{t_txt}"

  streak = st.session_state.oddeven_streak
  dm.record_game_result(game_key="oddeven", is_win=is_win, score=streak, lower_is_better=False)

  dt_str = f"{elapsed_time:.2f}" if elapsed_time is not None else "-"
  dt_val = float(elapsed_time) if elapsed_time is not None else None
  rnd = len(st.session_state.oddeven_history) + 1

  st.session_state.oddeven_history.append({
    "회차": rnd,
    "선택 모드": mode_name,
    "나온 주사위 값(및 합계)": f"{dice_list} (합계: {total})",
    "내 선택": user_choice,
    "소요 시간(초)": dt_str,
    "결과": badge,
    "당시 연승 기록": streak,
    "_승리여부": is_win,
    "_실제홀짝": parity,
    "_소요시간_수치": dt_val,
  })
  st.session_state.oddeven_last_result = {
    "상태": status,
    "배지": badge,
    "메시지": msg,
    "주사위": dice_list,
    "합계": total,
    "실제_홀짝": parity,
    "모드": mode_name,
  }
  return is_win


# 공용 저장소의 누적 전적 지표 3개 출력
def render_cumulative_summary():
  summary = st.session_state.get("game_data", {}).get("summary", {})
  stat = summary.get("oddeven", {"played": 0, "wins": 0, "best_score": 0})

  c1, c2, c3 = st.columns(3)
  with c1:
    st.metric(label="🎮 누적 플레이 수", value=f"{stat.get('played', 0)}회")
  with c2:
    st.metric(label="🏆 누적 승리 수", value=f"{stat.get('wins', 0)}회")
  with c3:
    st.metric(label="🔥 최고 연승 기록", value=f"{stat.get('best_score') or 0}연승")


# 주사위 눈 목록을 카드 형태로 출력하고 선택 시 합계 표시
def render_dice_cards(dice_list, show_sum=True):
  if not dice_list:
    return

  cols = st.columns(len(dice_list))
  for i, val in enumerate(dice_list, start=1):
    with cols[i - 1]:
      with st.container(border=True):
        st.markdown(
          f"<div style='text-align: center; font-size: 14px; color: gray;'>주사위 {i}</div>"
          f"<div style='text-align: center; font-size: 38px; font-weight: bold; margin: 6px 0;'>{val}</div>",
          unsafe_allow_html=True,
        )

  if show_sum:
    total = sum(dice_list)
    parity = "홀수" if total % 2 != 0 else "짝수"
    st.caption(f"🎲 나온 주사위 눈 합계: **{total}** ({parity})")


# 직전 라운드 판정 결과 배너 출력
def render_last_result_banner():
  last = st.session_state.oddeven_last_result
  if not last:
    return

  status, msg = last["상태"], last["메시지"]
  if status == "승리":
    st.success(msg)
  elif status == "시간초과":
    st.warning(msg)
  else:
    st.error(msg)


# 운으로 맞추기 모드(예측 우선) UI 및 판정 처리
def render_luck_mode():
  with st.container(border=True):
    st.subheader("🎲 운으로 맞추기 (예측 우선)")
    st.write(
      "주사위가 굴려지기 전에 먼저 **홀수** 또는 **짝수**를 예측해 보세요! "
      "버튼을 누르는 즉시 6면체 주사위 2개가 굴려져 승패가 결정됩니다."
    )
    st.info(f"🔥 현재 진행 중인 연승: **{st.session_state.oddeven_streak}연승**")

    c1, c2 = st.columns(2)
    with c1:
      odd_clk = st.button("🔴 홀수 예측 (주사위 굴리기)", type="primary", use_container_width=True, key="oddeven_luck_odd_btn")
    with c2:
      even_clk = st.button("🔵 짝수 예측 (주사위 굴리기)", type="primary", use_container_width=True, key="oddeven_luck_even_btn")

    if odd_clk or even_clk:
      dice = roll_dice_set(dice_count=2, dice_sides=6)
      st.session_state.oddeven_dice_list = dice
      judge_parity_and_save(
        mode_name="🎲 운으로 맞추기",
        dice_list=dice,
        user_choice="홀수" if odd_clk else "짝수",
      )
      st.rerun()

  last = st.session_state.oddeven_last_result
  if last and last["모드"] == "🎲 운으로 맞추기":
    st.markdown("#### 🎯 직전 라운드 결과")
    render_dice_cards(last["주사위"], show_sum=True)
    render_last_result_banner()


# 머리로 맞추기 모드(순발력 암산 + 시간 제한) UI 및 판정 처리
def render_brain_mode():
  active = st.session_state.oddeven_active
  last = st.session_state.oddeven_last_result

  with st.container(border=True):
    st.subheader("🧠 머리로 맞추기 (순발력 암산 + 시간 제한)")
    st.write(
      "문제 출제 버튼을 한 번 누르면 게임이 끝나기 전까지 연속으로 문제가 나옵니다! "
      "제한 시간 안에 주사위 눈 총합의 **홀수/짝수**를 빠르게 맞혀보세요."
    )
    st.info(f"🔥 현재 진행 중인 연승: **{st.session_state.oddeven_streak}연승**")

    limit = st.slider(
      label="제한 시간(초)",
      min_value=5,
      max_value=10,
      value=5,
      disabled=active,
      key="oddeven_brain_time_slider",
    )

    if not active:
      if st.button("▶️ 문제 출제 (주사위 굴리기)", type="primary", use_container_width=True, key="oddeven_brain_start_btn"):
        dice = roll_dice_set(random.choice([3, 4]), random.choice([6, 8, 10, 12]))
        st.session_state.oddeven_dice_list = dice
        st.session_state.oddeven_time_limit = limit
        st.session_state.oddeven_active = True
        st.session_state.oddeven_last_result = None
        st.session_state.oddeven_start_time = time.time()
        st.rerun()
    else:
      if last and last["모드"] == "🧠 머리로 맞추기" and last["상태"] == "승리":
        render_last_result_banner()

      st.warning(f"⏱️ 제한 시간 **{st.session_state.oddeven_time_limit}초** 안에 아래 주사위 눈 총합의 홀짝을 맞히세요!")
      render_dice_cards(st.session_state.oddeven_dice_list, show_sum=False)

      c1, c2 = st.columns(2)
      with c1:
        odd_clk = st.button("🔴 홀수", type="primary", use_container_width=True, key="oddeven_brain_odd_btn")
      with c2:
        even_clk = st.button("🔵 짝수", type="primary", use_container_width=True, key="oddeven_brain_even_btn")

      if odd_clk or even_clk:
        dt = time.time() - st.session_state.oddeven_start_time
        is_win = judge_parity_and_save(
          mode_name="🧠 머리로 맞추기",
          dice_list=st.session_state.oddeven_dice_list,
          user_choice="홀수" if odd_clk else "짝수",
          elapsed_time=dt,
          time_limit=st.session_state.oddeven_time_limit,
        )
        if is_win:
          st.session_state.oddeven_dice_list = roll_dice_set(random.choice([3, 4]), random.choice([6, 8, 10, 12]))
          st.session_state.oddeven_active = True
          st.session_state.oddeven_start_time = time.time()
        else:
          st.session_state.oddeven_active = False
        st.rerun()

  if (not active) and last and last["모드"] == "🧠 머리로 맞추기":
    st.markdown("#### 🎯 직전 종료 라운드 결과")
    render_dice_cards(last["주사위"], show_sum=True)
    render_last_result_banner()


# 넘파이 통계 요약 및 판다스 상세 플레이 기록표 렌더링
def render_bottom_dashboard():
  st.subheader("📊 이번 세션 미니 대시보드")
  hist = st.session_state.oddeven_history
  if not hist:
    st.info("아직 이번 세션에서 플레이한 기록이 없습니다. 위에서 게임을 진행하면 실시간 통계와 기록표가 표시됩니다.")
    return

  win_r = float(np.mean([1.0 if r["_승리여부"] else 0.0 for r in hist]) * 100.0)
  t_list = [r["_소요시간_수치"] for r in hist if r["_소요시간_수치"] is not None]
  avg_t = f"{float(np.mean(t_list)):.2f}초" if t_list else "-"
  odd_r = float(np.mean([1.0 if r["_실제홀짝"] == "홀수" else 0.0 for r in hist]) * 100.0)
  even_r = 100.0 - odd_r

  c1, c2, c3 = st.columns(3)
  with c1:
    st.metric(label="📈 현재 세션 승률", value=f"{win_r:.1f}%")
  with c2:
    st.metric(label="⚡ 머리로 맞추기 평균 반응 속도", value=avg_t)
  with c3:
    st.metric(label="⚖️ 홀수 / 짝수 출현 비율", value=f"홀 {odd_r:.1f}% / 짝 {even_r:.1f}%")

  show_cols = ["회차", "선택 모드", "나온 주사위 값(및 합계)", "내 선택", "소요 시간(초)", "결과", "당시 연승 기록"]
  df = pd.DataFrame(hist)[show_cols].sort_values(by="회차", ascending=False)
  st.dataframe(df, use_container_width=True, hide_index=True)


# 홀짝 맞추기 메인 UI 진입점
def run():
  init_oddeven_session_state()
  st.title("🎲 7. 홀짝 맞추기")
  st.caption("직관으로 맞히는 '운으로 맞추기'와 빠른 암산 승부 '머리로 맞추기' 두 가지 모드를 즐겨보세요!")

  render_cumulative_summary()
  st.divider()

  modes = ["🎲 운으로 맞추기", "🧠 머리로 맞추기"]
  mode = st.radio(
    label="플레이 모드를 선택하세요",
    options=modes,
    index=modes.index(st.session_state.oddeven_mode),
    horizontal=True,
    key="oddeven_mode_selector",
  )

  if mode != st.session_state.oddeven_mode:
    st.session_state.oddeven_mode = mode
    st.session_state.oddeven_active = False
    st.session_state.oddeven_last_result = None
    st.rerun()

  if st.session_state.oddeven_mode == "🎲 운으로 맞추기":
    render_luck_mode()
  else:
    render_brain_mode()

  st.divider()
  render_bottom_dashboard()
