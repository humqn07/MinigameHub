import base64
from collections import Counter
import os
import random
import data_manager as dm
import streamlit as st

n_dice, max_rolls, tot_rounds = 5, 3, 12
bonus_lim, bonus_pts, win_score = 63, 35, 150

base_dir = os.path.dirname(os.path.abspath(__file__))
dice_dirs = [os.path.join(base_dir, "dices"), os.path.join(base_dir, ".venv", "dices")]
dice_files = {i: f"dice{i}.png" for i in range(1, 7)}
up_faces = {"aces": 1, "deuces": 2, "threes": 3, "fours": 4, "fives": 5, "sixes": 6}
sm_straights = ({1, 2, 3, 4}, {2, 3, 4, 5}, {3, 4, 5, 6})
lg_straights = ({1, 2, 3, 4, 5}, {2, 3, 4, 5, 6})

up_cats = [
  ("aces", "1️⃣ Aces (1의 합)", "1이 나온 주사위 눈의 합"),
  ("deuces", "2️⃣ Deuces (2의 합)", "2가 나온 주사위 눈의 합"),
  ("threes", "3️⃣ Threes (3의 합)", "3이 나온 주사위 눈의 합"),
  ("fours", "4️⃣ Fours (4의 합)", "4가 나온 주사위 눈의 합"),
  ("fives", "5️⃣ Fives (5의 합)", "5가 나온 주사위 눈의 합"),
  ("sixes", "6️⃣ Sixes (6의 합)", "6이 나온 주사위 눈의 합"),
]
low_cats = [
  ("choice", "🎯 Choice (초이스)", "조건 없이 주사위 5개 눈의 총합"),
  ("four_kind", "🃏 4 of a Kind (포카드)", "같은 눈 4개 이상일 때 5개 총합"),
  ("full_house", "🏠 Full House (풀하우스)", "같은 눈 3개+2개(또는 5개)일 때 총합"),
  ("small_straight", "📏 S. Straight (15점)", "연속되는 눈 4개 이상일 때 15점"),
  ("large_straight", "📐 L. Straight (30점)", "연속되는 눈 5개일 때 30점"),
  ("yacht", "🏆 Yacht (50점)", "5개 눈이 모두 같을 때 50점"),
]
all_cats = up_cats + low_cats
cat_names = {k: name for k, name, _ in all_cats}


# 주사위 눈(1~6)에 대응하는 이미지 파일 경로 탐색
def get_dice_image_path(face: int) -> str | None:
  fname = dice_files.get(face)
  if not fname:
    return None
  for folder in dice_dirs:
    cand = os.path.join(folder, fname)
    if os.path.isfile(cand):
      return cand
  return None


# 주사위 PNG 파일을 Base64 URI로 변환 및 캐싱
@st.cache_data
def get_image_data_uri(path: str) -> str:
  with open(path, "rb") as f:
    enc = base64.b64encode(f.read()).decode("ascii")
  return f"data:image/png;base64,{enc}"


# 점수판·주사위·라운드 상태를 초기 상태로 리셋
def reset_yacht_game():
  st.session_state.yt_dice = [0] * n_dice
  st.session_state.yt_kept = [False] * n_dice
  st.session_state.yt_rolls_left = max_rolls
  st.session_state.yt_round = 1
  st.session_state.yt_scorecard = {k: None for k, _, _ in all_cats}
  st.session_state.yt_history = []
  st.session_state.yt_game_over = False


# 세션에 야추 상태가 없을 때만 최초 초기화
def init_yacht_state():
  if "game_data" not in st.session_state:
    st.session_state.game_data = dm.load_data()
  if "yt_dice" not in st.session_state:
    reset_yacht_game()


# 고정(Keep)하지 않은 주사위만 무작위로 굴리고 남은 횟수 차감
def roll_dice():
  if st.session_state.yt_game_over or st.session_state.yt_rolls_left <= 0 or all(st.session_state.yt_kept):
    return
  for idx in range(n_dice):
    if not st.session_state.yt_kept[idx]:
      st.session_state.yt_dice[idx] = random.randint(1, 6)
  st.session_state.yt_rolls_left -= 1


# 특정 주사위의 고정(Keep) 상태 토글
def toggle_keep(idx: int):
  if st.session_state.yt_game_over or st.session_state.yt_rolls_left in (0, max_rolls):
    return
  st.session_state.yt_kept[idx] = not st.session_state.yt_kept[idx]


# 모든 주사위의 고정 상태 해제
def unkeep_all():
  st.session_state.yt_kept = [False] * n_dice


# 주사위 5개의 눈 조합으로 특정 족보 점수 계산
def calculate_category_score(dice: list[int], cat_k: str) -> int:
  if 0 in dice or len(dice) != n_dice:
    return 0
  if cat_k in up_faces:
    face = up_faces[cat_k]
    return dice.count(face) * face

  cnts, uniq, d_sum = Counter(dice), set(dice), sum(dice)
  if cat_k == "choice":
    return d_sum
  if cat_k == "four_kind":
    return d_sum if max(cnts.values()) >= 4 else 0
  if cat_k == "full_house":
    return d_sum if sorted(cnts.values()) in ([2, 3], [5]) else 0
  if cat_k == "small_straight":
    return 15 if any(req.issubset(uniq) for req in sm_straights) else 0
  if cat_k == "large_straight":
    return 30 if uniq in lg_straights else 0
  if cat_k == "yacht":
    return 50 if len(uniq) == 1 else 0
  return 0


# 현재 주사위에서 성립한 특수 족보 목록 반환
def detect_special_hands(dice: list[int]) -> list[str]:
  if 0 in dice:
    return []
  hands = []
  if calculate_category_score(dice, "yacht") > 0:
    hands.append("🏆 야추 (50점)")
  if calculate_category_score(dice, "large_straight") > 0:
    hands.append("📐 라지 스트레이트 (30점)")
  elif calculate_category_score(dice, "small_straight") > 0:
    hands.append("📏 스몰 스트레이트 (15점)")
  if calculate_category_score(dice, "full_house") > 0:
    hands.append(f"🏠 풀하우스 ({sum(dice)}점)")
  if calculate_category_score(dice, "four_kind") > 0:
    hands.append(f"🃏 포카드 ({sum(dice)}점)")
  return hands


# 점수판 기준 (상단 합계, 상단 보너스, 하단 합계, 전체 총점) 계산
def calculate_totals(sc: dict) -> tuple[int, int, int, int]:
  up_sum = sum(sc[k] or 0 for k, _, _ in up_cats)
  bonus = bonus_pts if up_sum >= bonus_lim else 0
  low_sum = sum(sc[k] or 0 for k, _, _ in low_cats)
  return up_sum, bonus, low_sum, up_sum + bonus + low_sum


# 선택한 족보에 점수 확정 기입 및 다음 라운드(또는 게임 종료) 전환
def select_category(cat_k: str):
  if (
    st.session_state.yt_game_over
    or st.session_state.yt_scorecard[cat_k] is not None
    or st.session_state.yt_rolls_left == max_rolls
  ):
    return

  cur_d = st.session_state.yt_dice.copy()
  score = calculate_category_score(cur_d, cat_k)
  st.session_state.yt_scorecard[cat_k] = score
  st.session_state.yt_history.append({
    "라운드": f"{st.session_state.yt_round}R",
    "주사위 조합": " · ".join(map(str, sorted(cur_d))),
    "선택 족보": cat_names[cat_k],
    "획득 점수": f"+{score}점" if score > 0 else "0점 (버림)",
  })

  if all(v is not None for v in st.session_state.yt_scorecard.values()):
    st.session_state.yt_game_over = True
    _, _, _, fin_tot = calculate_totals(st.session_state.yt_scorecard)
    dm.record_game_result("yacht", is_win=(fin_tot >= win_score), score=fin_tot, lower_is_better=False)
    return

  st.session_state.yt_round += 1
  st.session_state.yt_dice = [0] * n_dice
  st.session_state.yt_kept = [False] * n_dice
  st.session_state.yt_rolls_left = max_rolls


# 개별 주사위 이미지/placeholder 및 KEEP 하이라이트 카드 렌더링
def render_single_die_visual(face: int, kept: bool, idx: int):
  path = get_dice_image_path(face)
  if kept:
    style = (
      "background: linear-gradient(145deg, #1e3a8a, #172554);"
      "border: 3px solid #f59e0b; box-shadow: 0 6px 16px rgba(245, 158, 11, 0.35);"
    )
    badge = (
      f"<span style='display:inline-block; padding:2px 10px; border-radius:999px;"
      f"background:#f59e0b; color:#111827; font-size:0.78rem; font-weight:800;'>🔒 KEEP · {face}</span>"
    )
  else:
    style = (
      "background: linear-gradient(145deg, #1e293b, #0f172a);"
      "border: 2px solid #334155; box-shadow: 0 3px 8px rgba(0, 0, 0, 0.18);"
    )
    lbl_txt = f"주사위 {idx + 1} · 눈금 {face}" if face > 0 else f"주사위 {idx + 1}"
    badge = (
      f"<span style='display:inline-block; padding:2px 10px; border-radius:999px;"
      f"background:rgba(255,255,255,0.12); color:#e2e8f0; font-size:0.78rem; font-weight:600;'>{lbl_txt}</span>"
    )

  if path is not None:
    inner = (
      f"<img src='{get_image_data_uri(path)}' alt='dice {face}' "
      "style='width:92px; height:92px; object-fit:contain; display:block; margin:0 auto;' />"
    )
  else:
    inner = (
      "<div style='width:92px; height:92px; margin:0 auto; border:2px dashed #64748b; "
      "border-radius:14px; display:flex; flex-direction:column; align-items:center; justify-content:center;'>"
      "<span style='font-size:1.5rem;'>🎲</span>"
      "<span style='font-size:0.78rem; font-weight:700; color:#cbd5e1; margin-top:2px;'>굴리기 전</span>"
      "</div>"
    )

  st.markdown(
    f"<div style='padding:14px 8px 10px 8px; border-radius:14px; text-align:center; {style} margin-bottom:8px;'>"
    f"{inner}<div style='margin-top:8px;'>{badge}</div></div>",
    unsafe_allow_html=True,
  )


# 상단 주사위 5개 보드, 굴림/전체해제 버튼, 성립 족보 안내 출력
def render_dice_panel():
  left = st.session_state.yt_rolls_left
  rolled = left < max_rolls
  all_k = rolled and all(st.session_state.yt_kept)
  dots = ("🟢 " * left + "⚪ " * (max_rolls - left)).strip()

  with st.container(border=True):
    c_tit, c_unk, c_rbtn = st.columns([2.2, 0.9, 1.3])
    with c_tit:
      st.subheader(f"🎲 라운드 {st.session_state.yt_round} 주사위 보드")
      st.caption(f"남은 굴림 기회: {dots} ({left} / {max_rolls}회)")
    with c_unk:
      st.write("")
      if st.button(
        "🔓 전체 해제",
        disabled=(not any(st.session_state.yt_kept) or left <= 0 or st.session_state.yt_game_over),
        use_container_width=True,
      ):
        unkeep_all()
        st.rerun()
    with c_rbtn:
      st.write("")
      can_r = not st.session_state.yt_game_over and left > 0 and not all_k
      r_lbl = "🔒 모두 고정됨" if all_k else ("🎲 첫 주사위 굴리기!" if not rolled else f"🎲 다시 굴리기 ({left}회 남음)")
      if st.button(r_lbl, type="primary", disabled=not can_r, use_container_width=True):
        roll_dice()
        st.rerun()

    d_cols = st.columns(n_dice)
    for idx in range(n_dice):
      val, kept = st.session_state.yt_dice[idx], st.session_state.yt_kept[idx]
      with d_cols[idx]:
        render_single_die_visual(val, kept, idx)
        k_lbl = "🔒 고정 해제" if kept else "📌 고정하기"
        can_k = rolled and left > 0 and not st.session_state.yt_game_over
        if st.button(k_lbl, key=f"yt_keep_{idx}", type="primary" if kept else "secondary", disabled=not can_k, use_container_width=True):
          toggle_keep(idx)
          st.rerun()

    if rolled and not st.session_state.yt_game_over:
      s_str = " - ".join(map(str, sorted(st.session_state.yt_dice)))
      d_sum = sum(st.session_state.yt_dice)
      specs = detect_special_hands(st.session_state.yt_dice)
      if specs:
        st.success(f"✨ **성립된 특수 족보:** {' · '.join(specs)}  |  정렬 눈금: **`[{s_str}]`** (눈금 합: **{d_sum}**)")
      elif left == 0:
        st.info(f"👇 3번의 굴림을 모두 마쳤습니다! 아래 점수판에서 기록할 칸을 선택하세요.  |  정렬 눈금: **`[{s_str}]`** (눈금 합: **{d_sum}**)")
      else:
        st.info(
          f"🔎 정렬 눈금: **`[{s_str}]`** (눈금 합: **{d_sum}**) — "
          "남길 주사위를 고정(📌)하고 다시 굴리거나, 바로 아래 점수판에 기록할 수 있습니다."
        )


# 기입 완료된 족보 칸의 점수 확정 배지 렌더링
def render_recorded_badge(score: int):
  if score > 0:
    bg, bdr, col, lbl = "rgba(16, 185, 129, 0.16)", "1.5px solid #10b981", "#10b981", f"✅ {score}점 확정"
  else:
    bg, bdr, col, lbl = "rgba(148, 163, 184, 0.14)", "1px solid rgba(148, 163, 184, 0.4)", "#94a3b8", "➖ 0점 (버림)"

  st.markdown(
    f"<div style='height:38px; border-radius:8px; background:{bg}; border:{bdr}; color:{col};"
    f"display:flex; align-items:center; justify-content:center; font-weight:800; font-size:0.9rem;'>{lbl}</div>",
    unsafe_allow_html=True,
  )


# 상단/하단 족보 목록의 각 행(완료 배지 또는 기입 버튼) 렌더링
def render_category_section(cats: list, max_open: int):
  rolled = st.session_state.yt_rolls_left < max_rolls
  for idx, (k, name, desc) in enumerate(cats):
    if idx > 0:
      st.markdown("<hr style='margin:6px 0; border:none; border-top:1px solid rgba(128,128,128,0.18);'/>", unsafe_allow_html=True)

    rec = st.session_state.yt_scorecard[k]
    prev = calculate_category_score(st.session_state.yt_dice, k)

    c_nm, c_act = st.columns([2.2, 1.3])
    with c_nm:
      pref = "☑️ " if rec is not None else ""
      op_st = "opacity:0.68;" if rec is not None else ""
      st.markdown(
        f"<div style='{op_st}'><div style='font-weight:700; font-size:0.98rem;'>{pref}{name}</div>"
        f"<div style='font-size:0.78rem; opacity:0.75;'>{desc}</div></div>",
        unsafe_allow_html=True,
      )
    with c_act:
      if rec is not None:
        render_recorded_badge(rec)
      elif not rolled or st.session_state.yt_game_over:
        st.button("굴림 대기", key=f"yt_wait_{k}", disabled=True, use_container_width=True)
      else:
        if prev > 0:
          star = "⭐ " if (prev == max_open and prev >= 15) else "✨ "
          b_lbl, b_type = f"{star}+{prev}점 기록", "primary"
        else:
          b_lbl, b_type = "0점 (버리기)", "secondary"

        if st.button(b_lbl, key=f"yt_pick_{k}", type=b_type, use_container_width=True):
          select_category(k)
          st.rerun()


# 상단·하단 12개 족보 점수판 및 KPI 요약 카드 렌더링
def render_scoreboard():
  sc = st.session_state.yt_scorecard
  up_sum, bonus, low_sum, tot_s = calculate_totals(sc)
  max_open = max((calculate_category_score(st.session_state.yt_dice, k) for k, _, _ in all_cats if sc[k] is None), default=0)

  cr, cu, cb, ct = st.columns(4)
  with cr:
    f_cnt = sum(1 for v in sc.values() if v is not None)
    st.metric("⏳ 진행 라운드", f"{st.session_state.yt_round} / {tot_rounds}", f"기입 {f_cnt}/12칸")
  with cu:
    rem_b = max(0, bonus_lim - up_sum)
    st.metric("🔼 상단 합계", f"{up_sum} / {bonus_lim}점", "보너스 달성!" if rem_b == 0 else f"보너스까지 -{rem_b}점")
  with cb:
    st.metric("🎁 상단 보너스", f"+{bonus}점", f"하단 합계 {low_sum}점")
  with ct:
    st.metric("🏅 현재 총점", f"{tot_s}점", "🎉 승리 목표 달성!" if tot_s >= win_score else f"승리 목표 {win_score}점")

  st.write("")
  c_up, c_low = st.columns(2)
  with c_up:
    with st.container(border=True):
      st.markdown("#### 🔼 상단 항목 (1~6 눈금 합)")
      st.progress(min(up_sum / bonus_lim, 1.0))
      if bonus > 0:
        st.caption(f"🎉 **상단 63점 달성 완료!** 보너스 **+{bonus_pts}점**이 총점에 추가되었습니다.")
      else:
        st.caption(
          f"💡 상단 6칸 합계가 **{bonus_lim}점** 이상이면 **+{bonus_pts}점 보너스**! "
          f"(현재 **{up_sum}점**, {bonus_lim - up_sum}점 남음)"
        )
      render_category_section(up_cats, max_open)

  with c_low:
    with st.container(border=True):
      st.markdown("#### 🔽 하단 특수 족보")
      st.caption("💡 현재 주사위로 **득점이 가능한 칸은 강조 색상 버튼(`+점수 기록`)**으로 표시됩니다.")
      render_category_section(low_cats, max_open)


# 야추 다이스 메인 UI 진입점
def run():
  init_yacht_state()

  c_hdr, c_rst = st.columns([3.5, 1])
  with c_hdr:
    st.header("🏆 야추 다이스 (Yacht Dice)")
    st.markdown(
      "라운드마다 주사위 5개를 **최대 3번** 굴리고 원하는 주사위를 **고정(📌 KEEP)**해 "
      "**12개의 족보 점수판**을 완성하세요!"
    )
  with c_rst:
    st.write("")
    if st.button("🔄 새 게임 시작", use_container_width=True):
      reset_yacht_game()
      st.rerun()

  st.divider()

  if st.session_state.yt_game_over:
    up_sum, bonus, low_sum, fin_tot = calculate_totals(st.session_state.yt_scorecard)
    if fin_tot >= win_score:
      st.balloons()
      st.success(
        f"🎉 **승리 달성!** 최종 총점 **{fin_tot}점**으로 목표({win_score}점)를 돌파했습니다! "
        f"*(상단 {up_sum}점 + 보너스 {bonus}점 + 하단 {low_sum}점 · JSON 기록 완료)*"
      )
    else:
      st.warning(
        f"🏁 **게임 종료!** 최종 총점 **{fin_tot}점**을 기록했습니다. "
        f"*(승리 기준 {win_score}점까지 {win_score - fin_tot}점 부족 · JSON 기록 완료)*"
      )

  render_dice_panel()
  st.write("")
  render_scoreboard()

  if st.session_state.yt_history:
    st.write("")
    with st.expander(f"📋 라운드별 점수 기록 내역 ({len(st.session_state.yt_history)} / {tot_rounds}라운드)", expanded=st.session_state.yt_game_over):
      st.table(st.session_state.yt_history)


if __name__ == "__main__":
  st.set_page_config(page_title="야추 다이스 (Yacht Dice)", page_icon="🏆", layout="wide")
  run()
