import base64  # 다운로드한 주사위 이미지를 HTML 카드 안에 깔끔하게 렌더링하기 위한 기본 모듈
import os  # 주사위 이미지 폴더 및 파일 경로 확인을 위한 기본 모듈
import random  # 주사위 5개(1~6) 무작위 굴림을 위한 파이썬 기본 모듈
import data_manager as dm  # 향후 메인 허브 전적(game_records.json) 연동을 위한 공용 모듈
import streamlit as st  # 웹 UI 구성 및 상태 관리를 위한 Streamlit 라이브러리

# 주사위 개수, 라운드당 최대 굴림 횟수, 전체 라운드 수, 상단 보너스 기준 상수
NUM_DICE = 5
MAX_ROLLS = 3
TOTAL_ROUNDS = 12
BONUS_THRESHOLD = 63
BONUS_SCORE = 35

# 주사위 이미지 탐색 폴더 목록
# (Git 공유를 위해 프로젝트 루트의 dices/ 폴더에도 복사해 두었으며, .venv/dices/ 도 함께 지원)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DICE_IMG_DIRS = [
    os.path.join(BASE_DIR, "dices"),
    os.path.join(BASE_DIR, ".venv", "dices"),
]

# 주사위 눈(1~6)별 실제 이미지 파일명 매핑
DICE_IMAGE_FILES = {
    1: "dice1.png",
    2: "dice2.png",
    3: "dice3.png",
    4: "dice4.png",
    5: "dice5.png",
    6: "dice6.png",
}

# 상단 점수판 항목 (1~6 눈금 합계, 합이 63점 이상이면 +35점 보너스)
UPPER_CATEGORIES = [
    ("aces", "1️⃣ Aces (1의 합)", "주사위 중 1이 나온 눈의 합"),
    ("deuces", "2️⃣ Deuces (2의 합)", "주사위 중 2가 나온 눈의 합"),
    ("threes", "3️⃣ Threes (3의 합)", "주사위 중 3이 나온 눈의 합"),
    ("fours", "4️⃣ Fours (4의 합)", "주사위 중 4가 나온 눈의 합"),
    ("fives", "5️⃣ Fives (5의 합)", "주사위 중 5가 나온 눈의 합"),
    ("sixes", "6️⃣ Sixes (6의 합)", "주사위 중 6이 나온 눈의 합"),
]

# 하단 특수 족보 항목 (야추 다이스 표준 6종 족보)
LOWER_CATEGORIES = [
    ("choice", "🎯 Choice (초이스)", "조건 없이 주사위 5개 눈의 총합"),
    ("four_kind", "🃏 4 of a Kind (포카드)", "같은 눈 4개 이상일 때 주사위 5개 총합"),
    ("full_house", "🏠 Full House (풀하우스)", "같은 눈 3개 + 2개 조합일 때 주사위 5개 총합"),
    ("small_straight", "📏 S. Straight (스몰 스트레이트)", "연속되는 눈 4개 이상일 때 고정 15점"),
    ("large_straight", "📐 L. Straight (라지 스트레이트)", "연속되는 눈 5개일 때 고정 30점"),
    ("yacht", "🏆 Yacht (야추)", "주사위 5개 눈이 모두 같을 때 고정 50점"),
]

ALL_CATEGORIES = UPPER_CATEGORIES + LOWER_CATEGORIES


def get_dice_image_path(face_value: int) -> str | None:
  """주사위 눈(1~6)에 해당하는 dice1.png ~ dice6.png 파일 경로를 찾아 반환하는 함수"""
  if face_value not in DICE_IMAGE_FILES:
    return None

  filename = DICE_IMAGE_FILES[face_value]
  for folder in DICE_IMG_DIRS:
    candidate = os.path.join(folder, filename)
    if os.path.isfile(candidate):
      return candidate

  return None


@st.cache_data
def get_image_data_uri(img_path: str) -> str:
  """이미지 파일을 읽어 재실행 시에도 빠르게 표시되도록 Base64 URI로 변환·캐싱하는 함수"""
  with open(img_path, "rb") as f:
    encoded = base64.b64encode(f.read()).decode("ascii")
  return f"data:image/png;base64,{encoded}"


def render_single_die_visual(face_value: int, is_kept: bool, idx: int):
  """개별 주사위 이미지 카드(굴림 전 대기 박스 또는 dice1~6.png)를 렌더링하는 함수"""
  img_path = get_dice_image_path(face_value)
  border_style = (
      "2px solid #3b82f6; background: rgba(59, 130, 246, 0.12);"
      if is_kept
      else "1px solid rgba(128, 128, 128, 0.25); background: transparent;"
  )

  if img_path is not None:
    data_uri = get_image_data_uri(img_path)
    inner_html = (
        f"<img src='{data_uri}' alt='dice {face_value}' "
        f"style='width:84px; height:84px; object-fit:contain; display:block; margin:0 auto;' />"
    )
  else:
    # 아직 첫 주사위를 굴리기 전(face_value == 0) 대기 상태 표시
    fallback_text = "READY" if face_value == 0 else str(face_value)
    inner_html = (
        f"<div style='width:84px; height:84px; margin:0 auto; border:1.5px dashed rgba(128,128,128,0.45); "
        f"border-radius:12px; display:flex; align-items:center; justify-content:center;'>"
        f"<span style='font-size:0.95rem; font-weight:700; opacity:0.65;'>{fallback_text}</span>"
        f"</div>"
    )

  status_badge = f"🔒 고정됨 ({face_value})" if is_kept else f"주사위 {idx + 1}"
  st.markdown(
      f"<div style='padding:12px 8px; border-radius:12px; text-align:center; {border_style} margin-bottom:8px;'>"
      f"{inner_html}"
      f"<div style='margin-top:6px; font-size:0.82rem; font-weight:600; opacity:0.85;'>{status_badge}</div>"
      f"</div>",
      unsafe_allow_html=True,
  )


def init_yacht_state():
  """야추 다이스 게임에 필요한 세션 상태 변수(yt_*)를 처음 한 번 초기화하는 함수"""
  if "game_data" not in st.session_state:
    st.session_state.game_data = dm.load_data()

  if "yt_dice" not in st.session_state:
    st.session_state.yt_dice = [0] * NUM_DICE
  if "yt_kept" not in st.session_state:
    st.session_state.yt_kept = [False] * NUM_DICE
  if "yt_rolls_left" not in st.session_state:
    st.session_state.yt_rolls_left = MAX_ROLLS
  if "yt_round" not in st.session_state:
    st.session_state.yt_round = 1
  if "yt_scorecard" not in st.session_state:
    st.session_state.yt_scorecard = {
        key: None for key, _, _ in ALL_CATEGORIES
    }
  if "yt_game_over" not in st.session_state:
    st.session_state.yt_game_over = False


def reset_yacht_game():
  """'새 게임 시작' 버튼을 눌렀을 때 점수판과 주사위 상태를 처음부터 초기화하는 함수"""
  st.session_state.yt_dice = [0] * NUM_DICE
  st.session_state.yt_kept = [False] * NUM_DICE
  st.session_state.yt_rolls_left = MAX_ROLLS
  st.session_state.yt_round = 1
  st.session_state.yt_scorecard = {key: None for key, _, _ in ALL_CATEGORIES}
  st.session_state.yt_game_over = False


def roll_dice():
  """고정(Keep)하지 않은 주사위들만 1~6 사이로 굴리고 남은 굴림 횟수를 1 차감하는 함수"""
  if st.session_state.yt_game_over or st.session_state.yt_rolls_left <= 0:
    return

  # TODO 1: 필요 시 굴림 연출이나 주사위 잠금 검증 로직 보강
  for idx in range(NUM_DICE):
    if not st.session_state.yt_kept[idx]:
      st.session_state.yt_dice[idx] = random.randint(1, 6)

  st.session_state.yt_rolls_left -= 1


def toggle_keep(idx: int):
  """특정 주사위(idx)를 다음 굴림에서 유지할지(Keep) 해제할지 전환하는 함수"""
  if (
      st.session_state.yt_game_over
      or st.session_state.yt_rolls_left == MAX_ROLLS
      or st.session_state.yt_rolls_left <= 0
  ):
    return

  # TODO 2: 주사위 고정 상태 반전
  st.session_state.yt_kept[idx] = not st.session_state.yt_kept[idx]


def calculate_category_score(dice: list[int], category_key: str) -> int:
  """
  현재 주사위 5개(dice)를 지정한 족보(category_key)에 기록할 때 얻는 점수를 계산하는 함수
  """
  if 0 in dice:
    return 0

  # TODO 3: 각 족보별 실제 점수 계산 알고리즘 구현하기
  # ------------------------------------------------------------------
  # [구현 가이드]
  # 1) 상단 항목 (aces ~ sixes): 해당 숫자의 개수 * 숫자
  # 2) choice: sum(dice)
  # 3) four_kind: collections.Counter(dice)로 같은 눈이 4개 이상이면 sum(dice), 아니면 0
  # 4) full_house: 눈 개수 분포가 {3, 2} (또는 야추 5개 동일 포함 여부 규칙 결정)이면 sum(dice), 아니면 0
  # 5) small_straight: {1,2,3,4}, {2,3,4,5}, {3,4,5,6} 중 부분집합 포함 시 15, 아니면 0
  # 6) large_straight: set(dice)가 {1,2,3,4,5} 또는 {2,3,4,5,6}이면 30, 아니면 0
  # 7) yacht: len(set(dice)) == 1 이면 50, 아니면 0
  # ------------------------------------------------------------------
  return 0


def calculate_totals(scorecard: dict) -> tuple[int, int, int]:
  """현재 점수판을 기준으로 (상단 합계, 상단 보너스, 전체 총점)을 계산해 반환하는 함수"""
  # TODO 4: 상단 6개 항목 합산 -> 63점 이상이면 보너스 35점 부여 -> 하단 항목과 합산
  upper_sum = sum(scorecard[key] or 0 for key, _, _ in UPPER_CATEGORIES)
  bonus = BONUS_SCORE if upper_sum >= BONUS_THRESHOLD else 0
  lower_sum = sum(scorecard[key] or 0 for key, _, _ in LOWER_CATEGORIES)
  total_score = upper_sum + bonus + lower_sum
  return upper_sum, bonus, total_score


def select_category(category_key: str):
  """플레이어가 선택한 족보 칸에 점수를 확정 기입하고 다음 라운드로 넘어가는 함수"""
  if (
      st.session_state.yt_game_over
      or st.session_state.yt_scorecard[category_key] is not None
      or st.session_state.yt_rolls_left == MAX_ROLLS
  ):
    return

  score = calculate_category_score(st.session_state.yt_dice, category_key)
  st.session_state.yt_scorecard[category_key] = score

  all_filled = all(
      val is not None for val in st.session_state.yt_scorecard.values()
  )
  if all_filled:
    st.session_state.yt_game_over = True
    _, _, final_total = calculate_totals(st.session_state.yt_scorecard)

    # TODO 5: 추후 main.py 및 data_manager.py의 GAME_KEYS에 "yacht" 등록 시 자동 기록됨
    if "yacht" in st.session_state.game_data.get("summary", {}):
      dm.record_game_result(
          "yacht", is_win=True, score=final_total, lower_is_better=False
      )
    return

  st.session_state.yt_round += 1
  st.session_state.yt_dice = [0] * NUM_DICE
  st.session_state.yt_kept = [False] * NUM_DICE
  st.session_state.yt_rolls_left = MAX_ROLLS


def render_dice_panel():
  """dice1.png ~ dice6.png 이미지 5개, 고정(Keep) 토글 버튼, 굴리기 버튼을 렌더링하는 함수"""
  with st.container(border=True):
    col_title, col_roll_btn = st.columns([2.5, 1.5])
    with col_title:
      st.subheader(
          f"🎲 주사위 보드 (남은 굴림: {st.session_state.yt_rolls_left} / {MAX_ROLLS}회)"
      )
    with col_roll_btn:
      can_roll = (
          not st.session_state.yt_game_over
          and st.session_state.yt_rolls_left > 0
      )
      if st.button(
          f"🎲 주사위 굴리기 ({st.session_state.yt_rolls_left}회 남음)",
          type="primary",
          disabled=not can_roll,
          use_container_width=True,
      ):
        roll_dice()
        st.rerun()

    dice_cols = st.columns(NUM_DICE)
    has_rolled = st.session_state.yt_rolls_left < MAX_ROLLS

    for idx in range(NUM_DICE):
      val = st.session_state.yt_dice[idx]
      is_kept = st.session_state.yt_kept[idx]

      with dice_cols[idx]:
        render_single_die_visual(val, is_kept, idx)
        keep_label = "🔒 고정 해제" if is_kept else "🔓 고정하기"
        can_keep = (
            has_rolled
            and st.session_state.yt_rolls_left > 0
            and not st.session_state.yt_game_over
        )
        if st.button(
            keep_label,
            key=f"yt_keep_{idx}",
            disabled=not can_keep,
            use_container_width=True,
        ):
          toggle_keep(idx)
          st.rerun()


def render_category_section(title: str, categories: list):
  """점수판의 한 섹션(상단 또는 하단 6개 족보)을 렌더링하는 함수"""
  st.markdown(f"#### {title}")
  has_rolled = st.session_state.yt_rolls_left < MAX_ROLLS

  for key, name, desc in categories:
    recorded = st.session_state.yt_scorecard[key]
    preview = calculate_category_score(st.session_state.yt_dice, key)

    col_name, col_action = st.columns([2.4, 1.2])
    with col_name:
      st.markdown(f"**{name}**")
      st.caption(desc)
    with col_action:
      if recorded is not None:
        st.button(
            f"✅ {recorded}점",
            key=f"yt_done_{key}",
            disabled=True,
            use_container_width=True,
        )
      else:
        btn_text = f"📝 {preview}점 기록" if has_rolled else "굴림 대기"
        if st.button(
            btn_text,
            key=f"yt_pick_{key}",
            disabled=(not has_rolled or st.session_state.yt_game_over),
            use_container_width=True,
        ):
          select_category(key)
          st.rerun()


def render_scoreboard():
  """상단·하단 12개 족보 점수판과 보너스·총점 현황을 렌더링하는 함수"""
  upper_sum, bonus, total_score = calculate_totals(st.session_state.yt_scorecard)

  col_r, col_u, col_b, col_t = st.columns(4)
  with col_r:
    st.metric("⏳ 진행 라운드", f"{st.session_state.yt_round} / {TOTAL_ROUNDS}")
  with col_u:
    st.metric("🔢 상단 합계", f"{upper_sum} / {BONUS_THRESHOLD}점")
  with col_b:
    st.metric("🎁 상단 보너스", f"+{bonus}점")
  with col_t:
    st.metric("🏅 현재 총점", f"{total_score}점")

  st.write("")

  col_upper, col_lower = st.columns(2)
  with col_upper:
    with st.container(border=True):
      render_category_section("🔼 상단 항목 (63점 이상 시 +35점)", UPPER_CATEGORIES)
  with col_lower:
    with st.container(border=True):
      render_category_section("🔽 하단 특수 족보", LOWER_CATEGORIES)


def run():
  """향후 main.py 연결 또는 단독 실행 시 호출되는 야추 다이스 메인 진입점 함수"""
  init_yacht_state()

  col_header, col_reset = st.columns([3.5, 1])
  with col_header:
    st.header("🎲 야추 다이스 (Yacht Dice)")
    st.markdown(
        "주사위 5개를 라운드당 **최대 3번** 굴려 원하는 눈을 고정(Keep)하고, "
        "**12개의 족보 칸**을 채워 최고 총점에 도전해 보세요!"
    )
  with col_reset:
    st.write("")
    if st.button("🔄 새 게임 시작", use_container_width=True):
      reset_yacht_game()
      st.rerun()

  st.divider()

  render_dice_panel()

  st.write("")

  if st.session_state.yt_game_over:
    _, _, final_total = calculate_totals(st.session_state.yt_scorecard)
    st.balloons()
    st.success(
        f"🎉 12라운드 종료! 최종 총점 **{final_total}점**을 달성했습니다!"
    )

  render_scoreboard()


if __name__ == "__main__":
  st.set_page_config(page_title="야추 다이스 (Yacht Dice)", page_icon="🎲", layout="wide")
  run()
