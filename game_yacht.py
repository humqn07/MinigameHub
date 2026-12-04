import base64  # 다운로드한 주사위 이미지를 HTML 카드 안에 선명하게 렌더링하기 위한 기본 모듈
from collections import Counter  # 포카드·풀하우스 등 주사위 눈 빈도 분석을 위한 기본 모듈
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
WIN_TARGET_SCORE = 150  # 솔로 플레이 승리 인정 목표 총점

# 주사위 이미지 탐색 폴더 목록 (프로젝트 루트 dices/ 및 .venv/dices/ 모두 지원)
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

# 상단 항목 키와 주사위 눈금 매핑
UPPER_FACE_MAP = {
    "aces": 1,
    "deuces": 2,
    "threes": 3,
    "fours": 4,
    "fives": 5,
    "sixes": 6,
}

# 스몰 스트레이트 판정용 연속 4개 눈 부분집합 목록
SMALL_STRAIGHT_SETS = (
    {1, 2, 3, 4},
    {2, 3, 4, 5},
    {3, 4, 5, 6},
)

# 라지 스트레이트 판정용 연속 5개 눈 집합 목록
LARGE_STRAIGHT_SETS = (
    {1, 2, 3, 4, 5},
    {2, 3, 4, 5, 6},
)

# 상단 점수판 항목 (1~6 눈금 합계, 합이 63점 이상이면 +35점 보너스)
UPPER_CATEGORIES = [
    ("aces", "1️⃣ Aces (1의 합)", "1이 나온 주사위 눈의 합"),
    ("deuces", "2️⃣ Deuces (2의 합)", "2가 나온 주사위 눈의 합"),
    ("threes", "3️⃣ Threes (3의 합)", "3이 나온 주사위 눈의 합"),
    ("fours", "4️⃣ Fours (4의 합)", "4가 나온 주사위 눈의 합"),
    ("fives", "5️⃣ Fives (5의 합)", "5가 나온 주사위 눈의 합"),
    ("sixes", "6️⃣ Sixes (6의 합)", "6이 나온 주사위 눈의 합"),
]

# 하단 특수 족보 항목 (야추 다이스 표준 6종 족보)
LOWER_CATEGORIES = [
    ("choice", "🎯 Choice (초이스)", "조건 없이 주사위 5개 눈의 총합"),
    ("four_kind", "🃏 4 of a Kind (포카드)", "같은 눈 4개 이상일 때 5개 총합"),
    ("full_house", "🏠 Full House (풀하우스)", "같은 눈 3개+2개(또는 5개)일 때 총합"),
    ("small_straight", "📏 S. Straight (15점)", "연속되는 눈 4개 이상일 때 15점"),
    ("large_straight", "📐 L. Straight (30점)", "연속되는 눈 5개일 때 30점"),
    ("yacht", "🏆 Yacht (50점)", "5개 눈이 모두 같을 때 50점"),
]

ALL_CATEGORIES = UPPER_CATEGORIES + LOWER_CATEGORIES
CATEGORY_NAME_MAP = {key: name for key, name, _ in ALL_CATEGORIES}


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
  """이미지 파일을 읽어 재실행 시에도 즉시 렌더링되도록 Base64 URI로 변환·캐싱하는 함수"""
  with open(img_path, "rb") as f:
    encoded = base64.b64encode(f.read()).decode("ascii")
  return f"data:image/png;base64,{encoded}"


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
  if "yt_history" not in st.session_state:
    st.session_state.yt_history = []
  if "yt_game_over" not in st.session_state:
    st.session_state.yt_game_over = False


def reset_yacht_game():
  """'새 게임 시작' 버튼을 눌렀을 때 점수판과 주사위·기록 상태를 모두 초기화하는 함수"""
  st.session_state.yt_dice = [0] * NUM_DICE
  st.session_state.yt_kept = [False] * NUM_DICE
  st.session_state.yt_rolls_left = MAX_ROLLS
  st.session_state.yt_round = 1
  st.session_state.yt_scorecard = {key: None for key, _, _ in ALL_CATEGORIES}
  st.session_state.yt_history = []
  st.session_state.yt_game_over = False


def roll_dice():
  """고정(Keep)하지 않은 주사위들만 1~6 사이로 굴리고 남은 굴림 횟수를 1 차감하는 함수"""
  if (
      st.session_state.yt_game_over
      or st.session_state.yt_rolls_left <= 0
      or all(st.session_state.yt_kept)
  ):
    return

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

  st.session_state.yt_kept[idx] = not st.session_state.yt_kept[idx]


def unkeep_all():
  """고정된 모든 주사위를 한 번에 고정 해제하는 편의 함수"""
  st.session_state.yt_kept = [False] * NUM_DICE


def calculate_category_score(dice: list[int], category_key: str) -> int:
  """현재 주사위 5개(dice)를 지정한 족보(category_key)에 기록할 때 얻는 점수를 계산하는 함수"""
  if 0 in dice or len(dice) != NUM_DICE:
    return 0

  # 1. 상단 항목 (Aces ~ Sixes): 해당 눈금만 골라 합산
  if category_key in UPPER_FACE_MAP:
    target_face = UPPER_FACE_MAP[category_key]
    return dice.count(target_face) * target_face

  counts = Counter(dice)
  unique_faces = set(dice)
  dice_sum = sum(dice)

  # 2. 하단 특수 족보 판정
  if category_key == "choice":
    return dice_sum

  if category_key == "four_kind":
    return dice_sum if max(counts.values()) >= 4 else 0

  if category_key == "full_house":
    # 3개+2개 조합 또는 5개 모두 같은 눈(야추)일 때 성립
    freq = sorted(counts.values())
    return dice_sum if freq in ([2, 3], [5]) else 0

  if category_key == "small_straight":
    return (
        15
        if any(req.issubset(unique_faces) for req in SMALL_STRAIGHT_SETS)
        else 0
    )

  if category_key == "large_straight":
    return 30 if unique_faces in LARGE_STRAIGHT_SETS else 0

  if category_key == "yacht":
    return 50 if len(unique_faces) == 1 else 0

  return 0


def detect_special_hands(dice: list[int]) -> list[str]:
  """현재 굴려진 주사위에서 성립된 주요 특수 족보 이름을 높은 가치 순으로 반환하는 함수"""
  if 0 in dice:
    return []

  achieved = []
  if calculate_category_score(dice, "yacht") > 0:
    achieved.append("🏆 야추 (50점)")
  if calculate_category_score(dice, "large_straight") > 0:
    achieved.append("📐 라지 스트레이트 (30점)")
  elif calculate_category_score(dice, "small_straight") > 0:
    achieved.append("📏 스몰 스트레이트 (15점)")
  if calculate_category_score(dice, "full_house") > 0:
    achieved.append(f"🏠 풀하우스 ({sum(dice)}점)")
  if calculate_category_score(dice, "four_kind") > 0:
    achieved.append(f"🃏 포카드 ({sum(dice)}점)")
  return achieved


def calculate_totals(scorecard: dict) -> tuple[int, int, int, int]:
  """현재 점수판을 기준으로 (상단 합계, 상단 보너스, 하단 합계, 전체 총점)을 계산하는 함수"""
  upper_sum = sum(scorecard[key] or 0 for key, _, _ in UPPER_CATEGORIES)
  bonus = BONUS_SCORE if upper_sum >= BONUS_THRESHOLD else 0
  lower_sum = sum(scorecard[key] or 0 for key, _, _ in LOWER_CATEGORIES)
  total_score = upper_sum + bonus + lower_sum
  return upper_sum, bonus, lower_sum, total_score


def select_category(category_key: str):
  """플레이어가 선택한 족보 칸에 점수를 확정 기입하고 다음 라운드로 넘어가는 함수"""
  if (
      st.session_state.yt_game_over
      or st.session_state.yt_scorecard[category_key] is not None
      or st.session_state.yt_rolls_left == MAX_ROLLS
  ):
    return

  current_dice = st.session_state.yt_dice.copy()
  score = calculate_category_score(current_dice, category_key)
  st.session_state.yt_scorecard[category_key] = score

  st.session_state.yt_history.append({
      "라운드": f"{st.session_state.yt_round}R",
      "주사위 조합": " · ".join(map(str, sorted(current_dice))),
      "선택 족보": CATEGORY_NAME_MAP[category_key],
      "획득 점수": f"+{score}점" if score > 0 else "0점 (버림)",
  })

  all_filled = all(
      val is not None for val in st.session_state.yt_scorecard.values()
  )
  if all_filled:
    st.session_state.yt_game_over = True
    _, _, _, final_total = calculate_totals(st.session_state.yt_scorecard)
    is_win = final_total >= WIN_TARGET_SCORE
    dm.record_game_result(
        "yacht", is_win=is_win, score=final_total, lower_is_better=False
    )
    return

  st.session_state.yt_round += 1
  st.session_state.yt_dice = [0] * NUM_DICE
  st.session_state.yt_kept = [False] * NUM_DICE
  st.session_state.yt_rolls_left = MAX_ROLLS


def render_single_die_visual(face_value: int, is_kept: bool, idx: int):
  """
  밝은 흰색 계열 주사위(dice1~6.png)가 라이트/다크 모드 어디서든 또렷하게 보이도록
  진한 네이비 보드 타일 배경과 골드 KEEP 하이라이트를 입혀 렌더링하는 함수
  """
  img_path = get_dice_image_path(face_value)

  if is_kept:
    card_style = (
        "background: linear-gradient(145deg, #1e3a8a, #172554);"
        "border: 3px solid #f59e0b;"
        "box-shadow: 0 6px 16px rgba(245, 158, 11, 0.35);"
    )
    badge_html = (
        f"<span style='display:inline-block; padding:2px 10px; border-radius:999px;"
        f"background:#f59e0b; color:#111827; font-size:0.78rem; font-weight:800;'>"
        f"🔒 KEEP · {face_value}</span>"
    )
  else:
    card_style = (
        "background: linear-gradient(145deg, #1e293b, #0f172a);"
        "border: 2px solid #334155;"
        "box-shadow: 0 3px 8px rgba(0, 0, 0, 0.18);"
    )
    label_txt = (
        f"주사위 {idx + 1} · 눈금 {face_value}"
        if face_value > 0
        else f"주사위 {idx + 1}"
    )
    badge_html = (
        f"<span style='display:inline-block; padding:2px 10px; border-radius:999px;"
        f"background:rgba(255,255,255,0.12); color:#e2e8f0; font-size:0.78rem; font-weight:600;'>"
        f"{label_txt}</span>"
    )

  if img_path is not None:
    data_uri = get_image_data_uri(img_path)
    inner_html = (
        f"<img src='{data_uri}' alt='dice {face_value}' "
        f"style='width:92px; height:92px; object-fit:contain; display:block; margin:0 auto;' />"
    )
  else:
    inner_html = (
        "<div style='width:92px; height:92px; margin:0 auto; border:2px dashed #64748b; "
        "border-radius:14px; display:flex; flex-direction:column; align-items:center; justify-content:center;'>"
        "<span style='font-size:1.5rem;'>🎲</span>"
        "<span style='font-size:0.78rem; font-weight:700; color:#cbd5e1; margin-top:2px;'>굴리기 전</span>"
        "</div>"
    )

  st.markdown(
      f"<div style='padding:14px 8px 10px 8px; border-radius:14px; text-align:center; {card_style} margin-bottom:8px;'>"
      f"{inner_html}"
      f"<div style='margin-top:8px;'>{badge_html}</div>"
      f"</div>",
      unsafe_allow_html=True,
  )


def render_dice_panel():
  """주사위 5개 보드, 굴림 상태 표시등, 고정/전체해제 버튼, 성립 족보 알림을 렌더링하는 함수"""
  rolls_left = st.session_state.yt_rolls_left
  has_rolled = rolls_left < MAX_ROLLS
  all_kept = has_rolled and all(st.session_state.yt_kept)

  # 남은 굴림 횟수를 직관적인 원형 표시등으로 표현
  roll_dots = "🟢 " * rolls_left + "⚪ " * (MAX_ROLLS - rolls_left)

  with st.container(border=True):
    col_title, col_unkeep, col_roll_btn = st.columns([2.2, 0.9, 1.3])
    with col_title:
      st.subheader(f"🎲 라운드 {st.session_state.yt_round} 주사위 보드")
      st.caption(f"남은 굴림 기회: {roll_dots.strip()} ({rolls_left} / {MAX_ROLLS}회)")

    with col_unkeep:
      st.write("")
      any_kept = any(st.session_state.yt_kept)
      if st.button(
          "🔓 전체 해제",
          disabled=(not any_kept or rolls_left <= 0 or st.session_state.yt_game_over),
          use_container_width=True,
      ):
        unkeep_all()
        st.rerun()

    with col_roll_btn:
      st.write("")
      can_roll = (
          not st.session_state.yt_game_over
          and rolls_left > 0
          and not all_kept
      )
      roll_label = (
          "🔒 모두 고정됨"
          if all_kept
          else (
              "🎲 첫 주사위 굴리기!"
              if not has_rolled
              else f"🎲 다시 굴리기 ({rolls_left}회 남음)"
          )
      )
      if st.button(
          roll_label,
          type="primary",
          disabled=not can_roll,
          use_container_width=True,
      ):
        roll_dice()
        st.rerun()

    dice_cols = st.columns(NUM_DICE)
    for idx in range(NUM_DICE):
      val = st.session_state.yt_dice[idx]
      is_kept = st.session_state.yt_kept[idx]

      with dice_cols[idx]:
        render_single_die_visual(val, is_kept, idx)
        keep_label = "🔒 고정 해제" if is_kept else "📌 고정하기"
        can_keep = (
            has_rolled
            and rolls_left > 0
            and not st.session_state.yt_game_over
        )
        if st.button(
            keep_label,
            key=f"yt_keep_{idx}",
            type="primary" if is_kept else "secondary",
            disabled=not can_keep,
            use_container_width=True,
        ):
          toggle_keep(idx)
          st.rerun()

    # 주사위를 굴린 뒤 정렬된 눈 조합·총합·달성된 특수 족보를 한눈에 안내
    if has_rolled and not st.session_state.yt_game_over:
      sorted_str = " - ".join(map(str, sorted(st.session_state.yt_dice)))
      dice_sum = sum(st.session_state.yt_dice)
      specials = detect_special_hands(st.session_state.yt_dice)

      if specials:
        special_text = " · ".join(specials)
        st.success(
            f"✨ **성립된 특수 족보:** {special_text}  |  "
            f"정렬 눈금: **`[{sorted_str}]`** (눈금 합: **{dice_sum}**)"
        )
      elif rolls_left == 0:
        st.info(
            f"👇 3번의 굴림을 모두 마쳤습니다! 아래 점수판에서 기록할 칸을 선택하세요.  |  "
            f"정렬 눈금: **`[{sorted_str}]`** (눈금 합: **{dice_sum}**)"
        )
      else:
        st.info(
            f"🔎 정렬 눈금: **`[{sorted_str}]`** (눈금 합: **{dice_sum}**) — "
            "남길 주사위를 고정(📌)하고 다시 굴리거나, 바로 아래 점수판에 기록할 수 있습니다."
        )


def render_recorded_badge(score: int):
  """이미 기입 완료된 족보 칸을 미기입 버튼과 확실히 구분해 주는 고대비 확정 배지"""
  if score > 0:
    bg = "rgba(16, 185, 129, 0.16)"
    border = "1.5px solid #10b981"
    color = "#10b981"
    label = f"✅ {score}점 확정"
  else:
    bg = "rgba(148, 163, 184, 0.14)"
    border = "1px solid rgba(148, 163, 184, 0.4)"
    color = "#94a3b8"
    label = "➖ 0점 (버림)"

  st.markdown(
      f"<div style='height:38px; border-radius:8px; background:{bg}; border:{border}; color:{color};"
      f"display:flex; align-items:center; justify-content:center; font-weight:800; font-size:0.9rem;'>"
      f"{label}</div>",
      unsafe_allow_html=True,
  )


def render_category_section(categories: list, max_open_preview: int):
  """
  점수판의 각 행을 (1) 확정 완료 배지, (2) 득점 가능 강조 버튼, (3) 0점 버리기 버튼 3단계로
  명확하게 구분해 렌더링하는 함수
  """
  has_rolled = st.session_state.yt_rolls_left < MAX_ROLLS

  for idx, (key, name, desc) in enumerate(categories):
    if idx > 0:
      st.markdown(
          "<hr style='margin:6px 0; border:none; border-top:1px solid rgba(128,128,128,0.18);'/>",
          unsafe_allow_html=True,
      )

    recorded = st.session_state.yt_scorecard[key]
    preview = calculate_category_score(st.session_state.yt_dice, key)

    col_name, col_action = st.columns([2.2, 1.3])
    with col_name:
      title_prefix = "☑️ " if recorded is not None else ""
      opacity_style = "opacity:0.68;" if recorded is not None else ""
      st.markdown(
          f"<div style='{opacity_style}'>"
          f"<div style='font-weight:700; font-size:0.98rem;'>{title_prefix}{name}</div>"
          f"<div style='font-size:0.78rem; opacity:0.75;'>{desc}</div>"
          f"</div>",
          unsafe_allow_html=True,
      )

    with col_action:
      if recorded is not None:
        render_recorded_badge(recorded)
      elif not has_rolled or st.session_state.yt_game_over:
        st.button(
            "굴림 대기",
            key=f"yt_wait_{key}",
            disabled=True,
            use_container_width=True,
        )
      else:
        # 점수를 얻을 수 있는 칸(>0)은 눈에 띄는 Primary 버튼으로, 0점 칸은 조용한 Secondary 버튼으로 분리
        if preview > 0:
          star = "⭐ " if (preview == max_open_preview and preview >= 15) else "✨ "
          btn_label = f"{star}+{preview}점 기록"
          btn_type = "primary"
        else:
          btn_label = "0점 (버리기)"
          btn_type = "secondary"

        if st.button(
            btn_label,
            key=f"yt_pick_{key}",
            type=btn_type,
            use_container_width=True,
        ):
          select_category(key)
          st.rerun()


def render_scoreboard():
  """상단·하단 12개 족보 점수판과 상단 보너스 게이지·총점 현황을 렌더링하는 함수"""
  scorecard = st.session_state.yt_scorecard
  upper_sum, bonus, lower_sum, total_score = calculate_totals(scorecard)

  # 현재 아직 비어 있는 칸들 중 최대 예상 점수 계산 (고득점 추천 표시용)
  open_previews = [
      calculate_category_score(st.session_state.yt_dice, key)
      for key, _, _ in ALL_CATEGORIES
      if scorecard[key] is None
  ]
  max_open_preview = max(open_previews, default=0)

  # 상단 요약 KPI 카드 4열
  col_r, col_u, col_b, col_t = st.columns(4)
  with col_r:
    filled_cnt = sum(1 for v in scorecard.values() if v is not None)
    st.metric("⏳ 진행 라운드", f"{st.session_state.yt_round} / {TOTAL_ROUNDS}", f"기입 {filled_cnt}/12칸")
  with col_u:
    remain_bonus = max(0, BONUS_THRESHOLD - upper_sum)
    delta_txt = "보너스 달성!" if remain_bonus == 0 else f"보너스까지 -{remain_bonus}점"
    st.metric("🔼 상단 합계", f"{upper_sum} / {BONUS_THRESHOLD}점", delta_txt)
  with col_b:
    st.metric("🎁 상단 보너스", f"+{bonus}점", f"하단 합계 {lower_sum}점")
  with col_t:
    goal_txt = (
        "🎉 승리 목표 달성!"
        if total_score >= WIN_TARGET_SCORE
        else f"승리 목표 {WIN_TARGET_SCORE}점"
    )
    st.metric("🏅 현재 총점", f"{total_score}점", goal_txt)

  st.write("")

  # 좌측(상단 1~6 + 보너스 게이지) / 우측(하단 특수 족보) 2열 배치
  col_upper, col_lower = st.columns(2)
  with col_upper:
    with st.container(border=True):
      st.markdown("#### 🔼 상단 항목 (1~6 눈금 합)")
      progress_ratio = min(upper_sum / BONUS_THRESHOLD, 1.0)
      st.progress(progress_ratio)
      if bonus > 0:
        st.caption(f"🎉 **상단 63점 달성 완료!** 보너스 **+{BONUS_SCORE}점**이 총점에 추가되었습니다.")
      else:
        st.caption(
            f"💡 상단 6칸 합계가 **{BONUS_THRESHOLD}점** 이상이면 **+{BONUS_SCORE}점 보너스**! "
            f"(현재 **{upper_sum}점**, {BONUS_THRESHOLD - upper_sum}점 남음)"
        )
      render_category_section(UPPER_CATEGORIES, max_open_preview)

  with col_lower:
    with st.container(border=True):
      st.markdown("#### 🔽 하단 특수 족보")
      st.caption(
          "💡 현재 주사위로 **득점이 가능한 칸은 강조 색상 버튼(`+점수 기록`)**으로 표시됩니다."
      )
      render_category_section(LOWER_CATEGORIES, max_open_preview)


def run():
  """main.py 연결 및 단독 실행 시 호출되는 야추 다이스 메인 진입점 함수"""
  init_yacht_state()

  col_header, col_reset = st.columns([3.5, 1])
  with col_header:
    st.header("🏆 야추 다이스 (Yacht Dice)")
    st.markdown(
        "라운드마다 주사위 5개를 **최대 3번** 굴리고 원하는 주사위를 **고정(📌 KEEP)**해 "
        "**12개의 족보 점수판**을 완성하세요!"
    )
  with col_reset:
    st.write("")
    if st.button("🔄 새 게임 시작", use_container_width=True):
      reset_yacht_game()
      st.rerun()

  st.divider()

  # 게임 종료 시 최종 성적 및 승리 목표(150점) 달성 배너 출력
  if st.session_state.yt_game_over:
    upper_sum, bonus, lower_sum, final_total = calculate_totals(
        st.session_state.yt_scorecard
    )
    if final_total >= WIN_TARGET_SCORE:
      st.balloons()
      st.success(
          f"🎉 **승리 달성!** 최종 총점 **{final_total}점**으로 목표({WIN_TARGET_SCORE}점)를 돌파했습니다! "
          f"*(상단 {upper_sum}점 + 보너스 {bonus}점 + 하단 {lower_sum}점 · JSON 기록 완료)*"
      )
    else:
      st.warning(
          f"🏁 **게임 종료!** 최종 총점 **{final_total}점**을 기록했습니다. "
          f"*(승리 기준 {WIN_TARGET_SCORE}점까지 {WIN_TARGET_SCORE - final_total}점 부족 · JSON 기록 완료)*"
      )

  # 1. 주사위 굴리기 및 고정(Keep) 보드
  render_dice_panel()

  st.write("")

  # 2. 12개 족보 점수판
  render_scoreboard()

  # 3. 라운드별 기록 내역 (접기/펼치기 지원으로 화면 복잡도 최소화)
  if st.session_state.yt_history:
    st.write("")
    with st.expander(f"📋 라운드별 점수 기록 내역 ({len(st.session_state.yt_history)} / {TOTAL_ROUNDS}라운드)", expanded=st.session_state.yt_game_over):
      st.table(st.session_state.yt_history)


if __name__ == "__main__":
  st.set_page_config(page_title="야추 다이스 (Yacht Dice)", page_icon="🏆", layout="wide")
  run()
