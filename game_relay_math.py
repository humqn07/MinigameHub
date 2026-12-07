import random
import time
import numpy as np
import pandas as pd
import streamlit as st
import data_manager as dm


# 주사위 합 연속 맞추기 전용 세션 상태 초기화
def init_dice_session_state():
  defaults = {
    "dice_streak": 0,
    "dice_values": [],
    "dice_start_time": 0.0,
    "dice_playing": False,
    "dice_history": [],
    "dice_game_over": False,
    "dice_last_message": "",
    "dice_last_status": "",
    "dice_count": 2,
    "dice_sides": 6,
    "dice_time_limit": 10,
  }
  for k, v in defaults.items():
    if k not in st.session_state:
      st.session_state[k] = v


# 지정한 개수와 면체 수에 맞춰 무작위 주사위 눈 생성
def roll_new_dice(dice_count, dice_sides):
  return [random.randint(1, dice_sides) for _ in range(dice_count)]


# 규칙 설정 후 새 도전 시작 및 타이머 초기화
def start_new_challenge(dice_count, dice_sides, time_limit):
  st.session_state.dice_count = dice_count
  st.session_state.dice_sides = dice_sides
  st.session_state.dice_time_limit = time_limit
  st.session_state.dice_streak = 0
  st.session_state.dice_history = []
  st.session_state.dice_game_over = False
  st.session_state.dice_last_message = ""
  st.session_state.dice_last_status = ""
  st.session_state.dice_values = roll_new_dice(dice_count, dice_sides)
  st.session_state.dice_playing = True
  st.session_state.dice_start_time = time.time()


# 오답·시간 초과로 도전 종료 후 JSON 전적 저장
def finish_challenge_and_record(status_label, feedback_message):
  st.session_state.dice_playing = False
  st.session_state.dice_game_over = True
  st.session_state.dice_last_status = status_label
  st.session_state.dice_last_message = feedback_message

  streak = st.session_state.dice_streak
  dm.record_game_result(
    game_key="relay_math",
    is_win=streak >= 1,
    score=streak,
    lower_is_better=False,
  )


# 공용 저장소의 누적 전적 지표 3개 출력
def render_cumulative_stats():
  summary = st.session_state.get("game_data", {}).get("summary", {})
  stat = summary.get("relay_math", {"played": 0, "wins": 0, "best_score": 0})

  c1, c2, c3 = st.columns(3)
  with c1:
    st.metric(label="🎯 누적 도전 횟수", value=f"{stat.get('played', 0)}회")
  with c2:
    st.metric(label="🏆 성공 횟수 (1연속 이상)", value=f"{stat.get('wins', 0)}회")
  with c3:
    st.metric(label="🔥 최고 연속 정답 기록", value=f"{stat.get('best_score') or 0}연속")


# 게임 규칙 설정 UI 및 시작 버튼 렌더링
def render_game_settings():
  with st.container(border=True):
    st.subheader("⚙️ 게임 규칙 설정")
    side_map = {"6면체(D6)": 6, "8면체(D8)": 8, "12면체(D12)": 12, "20면체(D20)": 20}
    labels = list(side_map.keys())
    def_idx = next(
      (i for i, lbl in enumerate(labels) if side_map[lbl] == st.session_state.dice_sides),
      0,
    )

    c1, c2 = st.columns(2)
    with c1:
      cnt = st.radio(
        label="주사위 개수 선택",
        options=[2, 3, 4],
        index=[2, 3, 4].index(st.session_state.dice_count),
        format_func=lambda n: f"{n}개",
        horizontal=True,
      )
    with c2:
      s_lbl = st.selectbox(label="주사위 면체 선택", options=labels, index=def_idx)
      sides = side_map[s_lbl]

    limit = st.slider(
      label="제한 시간(초)",
      min_value=5,
      max_value=20,
      value=st.session_state.dice_time_limit,
    )

    if st.button("🎲 게임 시작", type="primary", use_container_width=True):
      start_new_challenge(cnt, sides, limit)
      st.rerun()


# 진행 중인 라운드의 주사위 표시, 답안 제출, 시간·정답 판정 처리
def render_active_gameplay():
  dice = st.session_state.dice_values
  streak = st.session_state.dice_streak
  limit = st.session_state.dice_time_limit
  cnt = st.session_state.dice_count
  sides = st.session_state.dice_sides

  st.info(
    f"📌 현재 설정: **주사위 {cnt}개** | **{sides}면체** | **제한 시간 {limit}초**  "
    f"—  🔥 현재 연속 성공: **{streak}회** (라운드 {streak + 1})"
  )

  if st.session_state.dice_last_message:
    if st.session_state.dice_last_status == "정답":
      st.success(st.session_state.dice_last_message)
    elif st.session_state.dice_last_status == "경고":
      st.warning(st.session_state.dice_last_message)

  st.markdown("### 🎲 굴려진 주사위")
  cols = st.columns(len(dice))
  for i, val in enumerate(dice, start=1):
    with cols[i - 1]:
      with st.container(border=True):
        st.markdown(
          f"<div style='text-align: center; font-size: 16px; color: gray;'>주사위 {i}</div>"
          f"<div style='text-align: center; font-size: 42px; font-weight: bold; margin: 8px 0;'>{val}</div>",
          unsafe_allow_html=True,
        )

  # 연속 횟수별 고유 키로 다음 라운드 진입 시 입력창 자동 초기화
  with st.form(key=f"dice_answer_form_{streak}"):
    ans = st.number_input(
      label="주사위 눈의 합계를 입력하세요 (입력 후 엔터 키로 바로 제출)",
      min_value=0,
      max_value=cnt * sides * 2,
      value=None,
      step=1,
      placeholder="합계 숫자를 입력하세요",
      key=f"dice_number_input_{streak}",
    )
    sub = st.form_submit_button(label="✅ 정답 제출", type="primary", use_container_width=True)

  if not sub:
    return

  dt = time.time() - st.session_state.dice_start_time
  total = sum(dice)
  dice_str = ", ".join(str(v) for v in dice)
  rnd = streak + 1

  # 제한 시간 내 미입력 시 경고만 표시하고 재입력 유도
  if dt <= limit and ans is None:
    st.session_state.dice_last_status = "경고"
    st.session_state.dice_last_message = "⚠️ 정답 숫자를 입력한 뒤 제출해 주세요!"
    st.rerun()
    return

  ans_str = str(int(ans)) if ans is not None else "미입력"
  is_timeout = dt > limit
  is_correct = (not is_timeout) and int(ans) == total
  judge_lbl = "⏰ 시간 초과" if is_timeout else ("✅ 정답" if is_correct else "❌ 오답")

  st.session_state.dice_history.append({
    "라운드": rnd,
    "나온 주사위 눈": dice_str,
    "실제 합계": total,
    "내 입력값": ans_str,
    "소요 시간(초)": round(dt, 2),
    "판정 결과": judge_lbl,
  })

  if is_timeout:
    finish_challenge_and_record("시간초과", f"⏰ 시간 초과! (제한 시간 {limit}초 / 소요 시간 {dt:.2f}초)")
  elif is_correct:
    st.session_state.dice_streak += 1
    st.session_state.dice_last_status = "정답"
    st.session_state.dice_last_message = f"정답입니다! (소요 시간: {dt:.2f}초)"
    st.session_state.dice_values = roll_new_dice(cnt, sides)
    st.session_state.dice_start_time = time.time()
  else:
    finish_challenge_and_record("오답", f"❌ 오답입니다! (정답: {total})")
  st.rerun()


# 도전 종료 직후 결과 알림 배너 출력
def render_challenge_feedback():
  st.error(st.session_state.dice_last_message)
  streak = st.session_state.dice_streak
  if streak >= 1:
    st.success(f"🎉 도전 종료! 최종 **{streak}연속 정답**을 달성하여 승리 전적으로 기록되었습니다.")
  else:
    st.warning("😢 아쉽게도 첫 라운드를 넘기지 못해 0연속으로 기록되었습니다. 다시 도전해 보세요!")


# 도전 종료 후 풀이 시간 통계 및 상세 기록표 출력
def render_challenge_data():
  hist = st.session_state.dice_history
  streak = st.session_state.dice_streak
  if not hist:
    return

  st.subheader("📊 이번 도전 풀이 통계 및 기록")
  df = pd.DataFrame(hist)
  t_arr = np.array(df["소요 시간(초)"], dtype=float)

  c1, c2, c3 = st.columns(3)
  with c1:
    st.metric(label="🔥 최종 연속 성공", value=f"{streak}회")
  with c2:
    st.metric(label="⏱️ 평균 풀이 시간", value=f"{float(np.mean(t_arr)):.2f}초")
  with c3:
    st.metric(label="⚡ 최단 풀이 시간", value=f"{float(np.min(t_arr)):.2f}초")

  st.dataframe(df, use_container_width=True, hide_index=True)


# 주사위 합 연속 맞추기 메인 UI 진입점
def run():
  init_dice_session_state()
  st.title("➕ 6. 주사위 합 연속 맞추기")
  st.caption("제한 시간 안에 굴려진 주사위 눈의 합계를 빠르고 정확하게 맞혀 연속 기록을 세워보세요!")

  render_cumulative_stats()
  st.divider()

  if st.session_state.dice_playing:
    render_active_gameplay()
  else:
    if st.session_state.dice_game_over:
      render_challenge_feedback()
    render_game_settings()
    if st.session_state.dice_game_over:
      st.divider()
      render_challenge_data()
