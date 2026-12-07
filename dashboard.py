import datetime
import altair as alt
import numpy as np
import pandas as pd
import streamlit as st
import data_manager as dm


# 전체 11종 게임의 아이콘·표시명·차트 색상·마커 메타데이터 반환
def get_game_metadata():
  return {
    "baseball": {"아이콘": "⚾", "이름": "숫자 야구 게임", "표시명": "⚾ 숫자 야구 게임", "짧은이름": "숫자야구", "색상": "#E63946", "마커": "circle"},
    "tictactoe": {"아이콘": "⭕", "이름": "틱택토", "표시명": "⭕ 틱택토", "짧은이름": "틱택토", "색상": "#457B9D", "마커": "square"},
    "minesweeper": {"아이콘": "💣", "이름": "지뢰찾기", "표시명": "💣 지뢰찾기", "짧은이름": "지뢰찾기", "색상": "#2A9D8F", "마커": "triangle-up"},
    "updown": {"아이콘": "🔢", "이름": "업 앤 다운", "표시명": "🔢 업 앤 다운", "짧은이름": "업앤다운", "색상": "#F4A261", "마커": "diamond"},
    "rps": {"아이콘": "✊", "이름": "가위바위보", "표시명": "✊ 가위바위보", "짧은이름": "가위바위보", "색상": "#9B5DE5", "마커": "triangle-down"},
    "relay_math": {"아이콘": "➕", "이름": "주사위 합 연속 맞추기", "표시명": "➕ 주사위 합 연속 맞추기", "짧은이름": "주사위합", "색상": "#00BBF9", "마커": "cross"},
    "oddeven": {"아이콘": "🎲", "이름": "홀짝 맞추기", "표시명": "🎲 홀짝 맞추기", "짧은이름": "홀짝맞추기", "색상": "#F15BB5", "마커": "triangle-right"},
    "coin": {"아이콘": "🪙", "이름": "동전 던지기", "표시명": "🪙 동전 던지기", "짧은이름": "동전던지기", "색상": "#FFB703", "마커": "triangle-left"},
    "yacht": {"아이콘": "🏆", "이름": "야추 다이스", "표시명": "🏆 야추 다이스", "짧은이름": "야추다이스", "색상": "#06D6A0", "마커": "wedge"},
    "sudoku": {"아이콘": "🧩", "이름": "스도쿠", "표시명": "🧩 스도쿠", "짧은이름": "스도쿠", "색상": "#8338EC", "마커": "triangle"},
    "tetris": {"아이콘": "🧱", "이름": "테트리스", "표시명": "🧱 테트리스", "짧은이름": "테트리스", "색상": "#3A86FF", "마커": "arrow"},
  }


# 대시보드 전용 세션 상태 초기화
def init_dashboard_session_state():
  if "dash_last_synced" not in st.session_state:
    st.session_state.dash_last_synced = ""


# 최신 JSON 전적 데이터를 불러와 세션 상태에 동기화
def sync_latest_game_data():
  data = dm.load_data()
  st.session_state.game_data = data
  st.session_state.dash_last_synced = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
  return data


# 최고 기록 수치(정수/실수/None)를 표시용 문자열로 포맷
def format_best_score(score):
  if score is None:
    return "기록 없음"
  if isinstance(score, (int, float)):
    val = float(score)
    return f"{int(val)}" if val.is_integer() else f"{val:.2f}"
  return str(score)


# 게임별 요약 전적 딕셔너리를 대시보드용 레코드 리스트로 정제
def build_summary_records(summary, meta):
  keys = getattr(dm, "GAME_KEYS", list(meta.keys()))
  recs = []
  for k in keys:
    if k not in meta:
      continue
    m = meta[k]
    stat = summary.get(k, {})
    played = int(stat.get("played", 0) or 0)
    wins = int(stat.get("wins", 0) or 0)
    best = stat.get("best_score", None)
    rate = (wins / played) * 100.0 if played > 0 else 0.0

    recs.append({
      "게임키": k,
      "아이콘": m["아이콘"],
      "게임명": m["이름"],
      "표시명": m["표시명"],
      "짧은이름": m["짧은이름"],
      "색상": m["색상"],
      "마커": m["마커"],
      "시도 횟수": played,
      "승리 횟수": wins,
      "패배 횟수": max(played - wins, 0),
      "승률": round(rate, 1),
      "승률_라벨": f"{rate:.1f}%",
      "최고 기록_원본": best,
      "최고 기록": format_best_score(best),
    })
  return recs


# 상단 제목, 플레이어명, 새로고침 버튼 렌더링
def render_header(name):
  c_title, c_btn = st.columns([4, 1])
  with c_title:
    st.title("📊 통합 통계 대시보드")
    st.markdown(f"👤 현재 플레이어: **{name}**  |  🕒 최근 동기화: `{st.session_state.dash_last_synced}`")
  with c_btn:
    st.write("")
    if st.button("🔄 최신 기록 새로고침", type="primary", use_container_width=True):
      sync_latest_game_data()
      st.rerun()


# 게임별 상세 성적을 4열 카드 그리드로 출력
def render_game_cards_grid(recs):
  st.subheader(f"🎮 {len(recs)}종 게임별 상세 성적 카드")
  for i in range(0, len(recs), 4):
    cols = st.columns(4)
    for j, g in enumerate(recs[i : i + 4]):
      with cols[j]:
        with st.container(border=True):
          st.markdown(f"#### {g['표시명']}")
          st.write(f"**시도 횟수:** {g['시도 횟수']}회")
          st.write(f"**승리 / 승률:** {g['승리 횟수']}승 (`{g['승률']:.1f}%`)")
          st.write(f"**최고 기록:** {g['최고 기록']}")
          st.progress(min(max(g["승률"] / 100.0, 0.0), 1.0))


# 현재 Streamlit 테마(다크/라이트)에 맞는 차트 텍스트 색상 반환
def get_chart_text_color():
  theme = getattr(st.context, "theme", None)
  t_type = getattr(theme, "type", None) if theme is not None else None
  if t_type is None:
    t_type = st.get_option("theme.base")
  return "#F8FAFC" if t_type == "dark" else "#1E293B"


# 게임별 시도 횟수와 승률을 2열 Altair 막대 차트로 렌더링
def render_bar_charts(recs):
  df = pd.DataFrame(recs)
  order = [g["짧은이름"] for g in recs]
  txt_col = get_chart_text_color()
  tip = [
    alt.Tooltip("표시명:N", title="게임"),
    alt.Tooltip("시도 횟수:Q", title="시도 횟수"),
    alt.Tooltip("승리 횟수:Q", title="승리 횟수"),
    alt.Tooltip("패배 횟수:Q", title="패배 횟수"),
    alt.Tooltip("승률:Q", title="승률(%)", format=".1f"),
    alt.Tooltip("최고 기록:N", title="최고 기록"),
  ]

  max_p = max((g["시도 횟수"] for g in recs), default=0)
  y_max = max(5, int(max_p * 1.2) + 1)

  specs = [
    ("##### 🎯 게임별 시도 횟수", "시도 횟수:Q", "시도 횟수 (회)", [0, y_max], alt.Axis(tickMinStep=1), "#4C78A8", alt.Text("시도 횟수:Q", format="d")),
    ("##### 🏆 게임별 승률 (%)", "승률:Q", "승률 (%)", [0, 112], alt.Undefined, "#54A24B", alt.Text("승률_라벨:N")),
  ]

  for col, (title, y_field, y_title, dom, y_ax, bar_col, txt_enc) in zip(st.columns(2), specs):
    with col:
      with st.container(border=True):
        st.markdown(title)
        bar = (
          alt.Chart(df)
          .mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6, color=bar_col)
          .encode(
            x=alt.X("짧은이름:N", sort=order, title=None, axis=alt.Axis(labelAngle=-25)),
            y=alt.Y(y_field, title=y_title, scale=alt.Scale(domain=dom), axis=y_ax),
            tooltip=tip,
          )
        )
        txt = (
          alt.Chart(df)
          .mark_text(dy=-9, fontSize=12, fontWeight="bold", color=txt_col)
          .encode(x=alt.X("짧은이름:N", sort=order), y=alt.Y(y_field), text=txt_enc)
        )
        chart = (bar + txt).properties(height=310).configure_view(stroke=None)
        st.altair_chart(chart, use_container_width=True, theme="streamlit")


# 시도 횟수 x 승률 통합 선·산점도 차트 렌더링
def render_combined_scatter_line_chart(recs):
  s_recs = sorted(recs, key=lambda g: (g["시도 횟수"], g["승률"]))
  l_df = pd.DataFrame([{**g, "연결순서": idx} for idx, g in enumerate(s_recs)])
  p_df = pd.DataFrame(recs)

  names = [g["게임명"] for g in recs]
  cols_hex = [g["색상"] for g in recs]
  markers = [g["마커"] for g in recs]

  max_p = max((g["시도 횟수"] for g in recs), default=0)
  pad = max(0.5, max_p * 0.12)
  x_dom = [-0.5, 5.0] if max_p == 0 else [-pad, max_p + pad]

  with st.container(border=True):
    st.markdown("##### 🔗 시도 횟수 × 승률 통합 그래프 (게임별 점 및 추세선)")
    st.caption("💡 각 점에 마우스를 올리면 게임별 상세 전적과 최고 기록을 바로 확인할 수 있습니다.")

    line = (
      alt.Chart(l_df)
      .mark_line(strokeDash=[6, 4], color="#8D99AE", strokeWidth=2, opacity=0.75)
      .encode(
        x=alt.X("시도 횟수:Q", title="시도 횟수 (회)", scale=alt.Scale(domain=x_dom), axis=alt.Axis(tickMinStep=1)),
        y=alt.Y("승률:Q", title="승률 (%)", scale=alt.Scale(domain=[-6, 108])),
        order="연결순서:Q",
      )
    )
    pts = (
      alt.Chart(p_df)
      .mark_point(filled=True, size=220, opacity=0.95)
      .encode(
        x=alt.X("시도 횟수:Q", scale=alt.Scale(domain=x_dom)),
        y=alt.Y("승률:Q", scale=alt.Scale(domain=[-6, 108])),
        color=alt.Color("게임명:N", scale=alt.Scale(domain=names, range=cols_hex), legend=alt.Legend(title="게임 목록", orient="right")),
        shape=alt.Shape("게임명:N", scale=alt.Scale(domain=names, range=markers), legend=alt.Legend(title="게임 목록", orient="right")),
        tooltip=[
          alt.Tooltip("표시명:N", title="게임"),
          alt.Tooltip("시도 횟수:Q", title="시도 횟수"),
          alt.Tooltip("승리 횟수:Q", title="승리 횟수"),
          alt.Tooltip("패배 횟수:Q", title="패배 횟수"),
          alt.Tooltip("승률:Q", title="승률(%)", format=".1f"),
          alt.Tooltip("최고 기록:N", title="최고 기록"),
        ],
      )
    )
    chart = (line + pts).properties(height=360).configure_view(stroke=None)
    st.altair_chart(chart, use_container_width=True, theme="streamlit")


# 전체 게임 종합 지표, 비교표, 차트, 최근 로그 10건 렌더링
def render_overall_summary_section(recs, logs, meta):
  st.subheader("🏆 전체 게임 종합 통계 요약")

  p_arr = np.array([g["시도 횟수"] for g in recs], dtype=int)
  w_arr = np.array([g["승리 횟수"] for g in recs], dtype=int)
  r_arr = np.array([g["승률"] for g in recs], dtype=float)
  tot_p, tot_w = int(np.sum(p_arr)), int(np.sum(w_arr))

  if tot_p > 0:
    avg_r = (tot_w / tot_p) * 100.0
    top_i = int(np.argmax(p_arr))
    best_i = int(np.argmax(np.where(p_arr > 0, r_arr, -1.0)))
    top_val = recs[top_i]["표시명"]
    top_sub = f"최다 {int(p_arr[top_i])}회 | 최고 승률: {recs[best_i]['표시명']} ({float(r_arr[best_i]):.1f}%)"
  else:
    avg_r, top_val, top_sub = 0.0, "플레이 기록 없음", "게임을 1회 이상 플레이하면 집계됩니다"

  c1, c2, c3, c4 = st.columns(4)
  c1.metric(label="🎯 전체 총 시도 횟수", value=f"{tot_p}회")
  c2.metric(label="🏅 전체 총 승리 횟수", value=f"{tot_w}회")
  c3.metric(label="📈 전체 평균 승률", value=f"{avg_r:.1f}%")
  c4.metric(label="👑 최다 시도 / 최고 승률 게임", value=top_val, delta=top_sub, delta_color="off")

  st.write("")
  cmp_df = pd.DataFrame([
    {
      "게임명": g["표시명"],
      "시도 횟수": g["시도 횟수"],
      "승리 횟수": g["승리 횟수"],
      "패배 횟수": g["패배 횟수"],
      "승률(%)": round(g["승률"], 1),
      "최고 기록": g["최고 기록"],
    }
    for g in recs
  ])
  st.markdown(f"#### 📋 {len(recs)}종 게임 비교 요약표")
  st.dataframe(cmp_df, use_container_width=True, hide_index=True)

  st.markdown("#### 📈 게임별 시도 횟수 × 승률 통합 그래프")
  render_bar_charts(recs)
  render_combined_scatter_line_chart(recs)

  st.markdown("#### 🕒 최근 플레이 로그 (최신 10건)")
  if not logs:
    st.info("아직 저장된 플레이 로그가 없습니다. 미니 게임을 플레이하면 최근 기록 10건이 이곳에 표시됩니다.")
    return

  s_logs = sorted(enumerate(logs), key=lambda x: (str(x[1].get("timestamp", "")), x[0]), reverse=True)
  log_df = pd.DataFrame([
    {
      "플레이 시각": log.get("timestamp", "-"),
      "플레이어": log.get("player", "-"),
      "게임": meta.get(log.get("game", ""), {}).get("표시명", log.get("game", "")),
      "결과": "🏆 승리" if log.get("result", "") == "WIN" else "❌ 패배",
      "점수/기록": format_best_score(log.get("score", None)),
    }
    for _, log in s_logs[:10]
  ])
  st.dataframe(log_df, use_container_width=True, hide_index=True)


# 통합 통계 대시보드 메인 UI 진입점
def run():
  init_dashboard_session_state()
  data = sync_latest_game_data()
  meta = get_game_metadata()
  recs = build_summary_records(data.get("summary", {}), meta)

  render_header(data.get("player_name", "플레이어"))
  st.divider()
  render_game_cards_grid(recs)
  st.divider()
  render_overall_summary_section(recs, data.get("logs", []), meta)
