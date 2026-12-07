import random
import numpy as np
import pandas as pd
import streamlit as st
import data_manager as dm


# 동전 던지기 전용 세션 상태 초기화
def init_coin_session_state():
  defaults = {
    "coin_streak": 0,
    "coin_history": [],
    "coin_last_result": None,
  }
  for k, v in defaults.items():
    if k not in st.session_state:
      st.session_state[k] = v


# 공용 저장소에서 누적 전적 3개 지표 출력
def render_cumulative_summary():
  summary = st.session_state.get("game_data", {}).get("summary", {})
  stat = summary.get("coin", {"played": 0, "wins": 0, "best_score": 0})

  c1, c2, c3 = st.columns(3)
  with c1:
    st.metric(label="🎮 누적 플레이 수", value=f"{stat.get('played', 0)}회")
  with c2:
    st.metric(label="🏆 누적 승리 수", value=f"{stat.get('wins', 0)}회")
  with c3:
    st.metric(label="🔥 최고 연승 기록", value=f"{stat.get('best_score') or 0}연승")


# 동전 투척 후 연승·기록 갱신 및 JSON 저장
def toss_coin_and_record(user_choice):
  res = random.choice(["앞면", "뒷면"])
  is_win = user_choice == res

  if is_win:
    st.session_state.coin_streak += 1
    judge = "성공"
  else:
    st.session_state.coin_streak = 0
    judge = "실패"

  streak = st.session_state.coin_streak
  dm.record_game_result(game_key="coin", is_win=is_win, score=streak, lower_is_better=False)

  rnd = len(st.session_state.coin_history) + 1
  st.session_state.coin_history.append({
    "회차": rnd,
    "내 선택": user_choice,
    "동전 결과": res,
    "판정": judge,
    "당시 연승 기록": streak,
  })
  st.session_state.coin_last_result = {
    "회차": rnd,
    "내 선택": user_choice,
    "동전 결과": res,
    "성공 여부": is_win,
    "현재 연승": streak,
  }


# 앞면/뒷면 선택 버튼과 직전 투척 결과 렌더링
def render_gameplay_area():
  with st.container(border=True):
    st.subheader("🎯 동전 면 예측하기")
    st.info(f"🔥 현재 진행 중인 연승: **{st.session_state.coin_streak}연승**")

    c1, c2 = st.columns(2)
    with c1:
      h_clk = st.button("🟡 앞면 (Heads)", type="primary", use_container_width=True, key="coin_choose_heads_btn")
    with c2:
      t_clk = st.button("⚪ 뒷면 (Tails)", type="primary", use_container_width=True, key="coin_choose_tails_btn")

    if h_clk:
      toss_coin_and_record("앞면")
      st.rerun()
    elif t_clk:
      toss_coin_and_record("뒷면")
      st.rerun()

  last = st.session_state.coin_last_result
  if last is not None:
    res, choice = last["동전 결과"], last["내 선택"]
    is_win, streak = last["성공 여부"], last["현재 연승"]
    icon = "🟡" if res == "앞면" else "⚪"

    with st.container(border=True):
      st.markdown(f"#### {icon} 제 {last['회차']}회차 투척 결과")
      r1, r2, r3 = st.columns(3)
      with r1:
        st.metric(label="내 선택", value=choice)
      with r2:
        st.metric(label="실제 나온 면", value=f"{icon} {res}")
      with r3:
        st.metric(label="현재 연승 상태", value=f"{streak}연승")

    if is_win:
      st.success(f"🎉 예측 성공! '{res}'이(가) 나왔습니다. (현재 **{streak}연승** 달성 중!)")
    else:
      st.error(f"❌ 예측 실패! 내 선택은 '{choice}'이었지만 실제 동전은 '{res}'이(가) 나왔습니다. (연승이 0으로 초기화되었습니다.)")


# 넘파이 통계 요약 및 판다스 상세 투척 기록표 렌더링
def render_bottom_dashboard():
  st.subheader("📊 이번 세션 미니 대시보드")
  hist = st.session_state.coin_history
  if not hist:
    st.info("아직 이번 세션에서 동전을 던진 기록이 없습니다. 위에서 앞면 또는 뒷면을 선택해 보세요!")
    return

  win_r = float(np.mean([1.0 if r["판정"] == "성공" else 0.0 for r in hist]) * 100.0)
  h_rate = float(np.mean([1.0 if r["동전 결과"] == "앞면" else 0.0 for r in hist]) * 100.0)
  t_rate = 100.0 - h_rate
  max_s = int(np.max([r["당시 연승 기록"] for r in hist]))

  c1, c2, c3, c4 = st.columns(4)
  with c1:
    st.metric(label="📈 현재 세션 승률", value=f"{win_r:.1f}%")
  with c2:
    st.metric(label="🟡 앞면 출현 비율", value=f"{h_rate:.1f}%")
  with c3:
    st.metric(label="⚪ 뒷면 출현 비율", value=f"{t_rate:.1f}%")
  with c4:
    st.metric(label="👑 세션 최대 연승", value=f"{max_s}연승")

  df = pd.DataFrame(hist).sort_values(by="회차", ascending=False)
  st.dataframe(df, use_container_width=True, hide_index=True)


# 동전 던지기 메인 UI 및 실행 진입점
def run():
  init_coin_session_state()
  st.title("🪙 8. 동전 던지기")
  st.caption("동전을 던져 앞면과 뒷면 중 어느 쪽이 나올지 예측해 보세요! 오직 운에 맡기는 50:50 순수 확률 게임입니다.")

  render_cumulative_summary()
  st.divider()
  render_gameplay_area()
  st.divider()
  render_bottom_dashboard()
