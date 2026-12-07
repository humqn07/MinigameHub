from datetime import datetime
import importlib
import data_manager as dm
import streamlit as st


# 모듈 존재 여부와 run() 함수 구현 여부 확인
def is_module_ready(mod_name: str) -> bool:
  try:
    mod = importlib.import_module(mod_name)
    importlib.reload(mod)
    return hasattr(mod, "run") and callable(getattr(mod, "run"))
  except Exception:
    return False


# 준비된 모듈의 run() 또는 임시 안내 화면 함수 반환
def load_module_runner(mod_name: str, title: str):
  if is_module_ready(mod_name):
    return importlib.import_module(mod_name).run
  return lambda: render_placeholder(title, f"{mod_name}.py")


# JSON 전적 데이터와 현재 화면 상태 초기화
def init_session_state():
  if "game_data" not in st.session_state:
    st.session_state.game_data = dm.load_data()
  if "current_menu" not in st.session_state:
    st.session_state.current_menu = "🏠 메인 로비"


# 선택한 메뉴로 화면 전환
def navigate_to(menu_name: str):
  st.session_state.current_menu = menu_name
  st.rerun()


# 사이드바에 닉네임, 요약 전적, 이동 버튼 렌더링
def render_sidebar():
  data = st.session_state.game_data
  with st.sidebar:
    st.title("🎮 Mini-Game Hub")
    st.caption(f"접속 시간: {datetime.now().strftime('%H:%M')} | JSON 자동 저장")
    st.divider()

    # 닉네임 변경 시 JSON 즉시 동기화
    name_in = st.text_input("플레이어 닉네임", value=data["player_name"])
    if name_in.strip() and name_in.strip() != data["player_name"]:
      dm.update_player_name(name_in.strip())

    st.divider()
    summary = data["summary"]
    tot_p = sum(g["played"] for g in summary.values())
    tot_w = sum(g["wins"] for g in summary.values())
    rate = (tot_w / tot_p * 100) if tot_p > 0 else 0.0
    st.info(f"👤 **{data['player_name']}**님\n\n총 플레이: **{tot_p}회** | 종합 승률: **{rate:.1f}%**")

    st.divider()
    if st.button("🏠 메인 로비", use_container_width=True):
      navigate_to("🏠 메인 로비")
    if st.button("📊 통합 통계 대시보드", use_container_width=True):
      navigate_to("📊 통합 통계 대시보드")


# 메인 로비 게임 카드 및 최근 기록 렌더링
def render_home():
  data = st.session_state.game_data
  summary = data["summary"]

  c_title, c_dash = st.columns([3.5, 1])
  with c_title:
    st.title(f"🎉 환영합니다, {data['player_name']}님! 미니게임 아케이드 허브")
    st.markdown(
      "플레이할 게임을 아래 목록에서 **직접 클릭**해 바로 시작해 보세요! "
      "(모든 기록은 **`game_records.json`**에 자동 저장됩니다)"
    )
  with c_dash:
    st.write("")
    if st.button("📊 통합 통계 대시보드 보기", use_container_width=True):
      navigate_to("📊 통합 통계 대시보드")

  st.divider()

  # 게임 목록 (화면 제목, 게임 키, 모듈명, 한 줄 설명)
  games = [
    ("⚾ 숫자 야구 게임", "baseball", "game_baseball", "중복 없는 3자리 숫자 추리 게임"),
    ("⭕ 틱택토", "tictactoe", "game_tictactoe", "3x3 보드판 AI 대전 3목 게임"),
    ("💣 지뢰찾기", "minesweeper", "game_minesweeper", "힌트 숫자를 통한 지뢰 탐색 퍼즐"),
    ("🔢 업 앤 다운", "updown", "game_updown", "1~100 사이 숫자를 UP/DOWN 힌트로 맞히기"),
    ("✊ 가위바위보", "rps", "game_rps", "AI와의 가위바위보 심리전 대결"),
    ("➕ 주사위 합 연속 맞추기", "relay_math", "game_relay_math", "제한 시간 안에 주사위 눈 합계 연속 맞히기"),
    ("🎲 홀짝 맞추기", "oddeven", "game_oddeven", "랜덤 숫자의 홀수/짝수 여부를 맞히는 게임"),
    ("🪙 동전 던지기", "coin", "game_coin", "동전의 앞면과 뒷면을 예측하는 게임"),
    ("🏆 야추 다이스", "yacht", "game_yacht", "주사위 5개 조합으로 12종 족보를 완성하는 고득점 게임"),
    ("🧩 스도쿠 (사무라이 & 릴레이)", "sudoku", "game_sudoku", "5단계 난이도의 겹침·연속 스도쿠 퍼즐"),
    ("🧱 테트리스", "tetris", "game_tetris", "떨어지는 블록을 회전·배치해 줄을 지우는 퍼즐"),
  ]

  # 4열 그리드 카드 출력
  for i in range(0, len(games), 4):
    cols = st.columns(4)
    for idx, (title, key, mod_name, desc) in enumerate(games[i : i + 4]):
      with cols[idx]:
        with st.container(border=True):
          st.subheader(title)
          st.write(desc)

          ready = is_module_ready(mod_name)
          st.caption("✅ 플레이 가능" if ready else "🚧 구현 중")

          rec = summary.get(key, {"played": 0, "wins": 0, "best_score": None})
          best = f" | 최고: {rec['best_score']}" if rec["best_score"] is not None else ""
          st.caption(f"전적: {rec['played']}전 {rec['wins']}승{best}")

          lbl = "▶️ 게임 시작" if ready else "🚧 구현 중"
          kind = "primary" if ready else "secondary"
          if st.button(lbl, key=f"launch_{key}", type=kind, use_container_width=True):
            navigate_to(title)

  render_recent_logs(data.get("logs", []), games)


# 로비 하단 최근 플레이 기록 표 출력
def render_recent_logs(logs: list, games: list, limit: int = 5):
  st.divider()
  st.subheader(f"🕒 최근 플레이 기록 (최근 {limit}판)")

  if not logs:
    st.caption("아직 플레이 기록이 없습니다. 위의 게임 카드를 눌러 첫 판을 시작해 보세요!")
    return

  t_map = {key: title for title, key, _, _ in games}
  rows = []
  for entry in logs[-limit:][::-1]:
    gk = entry.get("game", "")
    res = entry.get("result", "")
    val = entry.get("score")
    rows.append({
      "플레이 시각": entry.get("timestamp", "-"),
      "플레이어": entry.get("player", "-"),
      "게임": t_map.get(gk, gk),
      "결과": "🏆 승리" if res == "WIN" else "💥 패배",
      "기록": str(val) if val is not None else "-",
    })

  st.table(rows)
  if len(logs) > limit:
    st.caption(
      f"전체 {len(logs)}판 중 최근 {limit}판만 표시 중입니다. "
      "전체 기록은 '📊 통합 통계 대시보드'에서 확인할 수 있습니다."
    )


# 미구현 모듈 선택 시 임시 안내 화면 출력
def render_placeholder(title: str, filename: str):
  st.header(f"🎮 {title}")
  st.warning(f"🚧 `{filename}` 모듈이 아직 구현되지 않았습니다.")
  st.info(
    f"💡 같은 폴더에 `{filename}` 파일을 만들고 안에 `def run():` 함수를"
    " 작성하면 자동으로 연결됩니다!"
  )


# 앱 전체 실행 흐름 제어
def main():
  st.set_page_config(page_title="파이썬 미니게임 허브 (11종)", page_icon="🎮", layout="wide")
  init_session_state()

  menus = {
    "🏠 메인 로비": render_home,
    "⚾ 숫자 야구 게임": load_module_runner("game_baseball", "숫자 야구 게임"),
    "⭕ 틱택토": load_module_runner("game_tictactoe", "틱택토"),
    "💣 지뢰찾기": load_module_runner("game_minesweeper", "지뢰찾기"),
    "🔢 업 앤 다운": load_module_runner("game_updown", "업 앤 다운"),
    "✊ 가위바위보": load_module_runner("game_rps", "가위바위보"),
    "➕ 주사위 합 연속 맞추기": load_module_runner("game_relay_math", "주사위 합 연속 맞추기"),
    "🎲 홀짝 맞추기": load_module_runner("game_oddeven", "홀짝 맞추기"),
    "🪙 동전 던지기": load_module_runner("game_coin", "동전 던지기"),
    "🏆 야추 다이스": load_module_runner("game_yacht", "야추 다이스"),
    "🧩 스도쿠 (사무라이 & 릴레이)": load_module_runner("game_sudoku", "스도쿠"),
    "🧱 테트리스": load_module_runner("game_tetris", "테트리스"),
    "📊 통합 통계 대시보드": load_module_runner("dashboard", "통합 통계 대시보드"),
  }

  render_sidebar()

  cur = st.session_state.current_menu
  if cur not in menus:
    cur = "🏠 메인 로비"
    st.session_state.current_menu = cur

  if cur != "🏠 메인 로비":
    c_back, _ = st.columns([1.2, 4.8])
    with c_back:
      if st.button("⬅️ 메인 로비로 돌아가기", use_container_width=True):
        navigate_to("🏠 메인 로비")
    st.divider()

  menus[cur]()


if __name__ == "__main__":
  main()
