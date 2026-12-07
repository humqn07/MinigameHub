import random
import numpy as np
import streamlit as st
import data_manager as dm

# 영구 패시브 10종 및 일회성 전략 아이템 4종 설정
upg_cfg = {
  "passives": {
    "scissors_lv": {"name": "✂️ 가위 연마", "desc": "가위 선택 시 승리 확률이 레벨당 +4% 증가합니다.", "max_lv": 5, "costs": [10, 25, 45, 70, 100]},
    "rock_lv": {"name": "✊ 바위 연마", "desc": "바위 선택 시 승리 확률이 레벨당 +4% 증가합니다.", "max_lv": 5, "costs": [10, 25, 45, 70, 100]},
    "paper_lv": {"name": "🖐️ 보자기 연마", "desc": "보 선택 시 승리 확률이 레벨당 +4% 증가합니다.", "max_lv": 5, "costs": [10, 25, 45, 70, 100]},
    "streak_bonus_lv": {"name": "🔥 연승의 기세", "desc": "2연승 이상일 때 승리 시 레벨당 추가 +5 P를 획득합니다. (최대 +25 P)", "max_lv": 5, "costs": [20, 40, 70, 110, 160]},
    "draw_to_win_lv": {"name": "✨ 비기는 기술", "desc": "무승부 판정 시 레벨당 +5% 확률로 강제 승리로 전환합니다. (최대 25%)", "max_lv": 5, "costs": [15, 30, 50, 80, 125]},
    "keep_streak_lv": {"name": "🏳️ 전술적 후퇴", "desc": "패배 판정 시 레벨당 +5% 확률로 연승 초기화를 방어합니다. (최대 25%)", "max_lv": 5, "costs": [25, 50, 80, 120, 175]},
    "discount_lv": {"name": "💰 상인의 협상", "desc": "일회성 전략 아이템 구매 비용을 레벨당 10% 할인받습니다. (최대 50%)", "max_lv": 5, "costs": [15, 30, 50, 75, 100]},
    "balance_lv": {"name": "⚖️ 균형의 수호자", "desc": "가위·바위·보 연마 레벨이 모두 같을 때(0 제외) 승리 시 레벨당 +6 P를 추가 획득합니다.", "max_lv": 5, "costs": [20, 40, 65, 95, 130]},
    "god_lv": {"name": "👑 가위바위보의 신", "desc": "[해금 조건: 가위·바위·보 연마 모두 Lv.5] 전 패 승률 +20% 및 승리 포인트 2배!", "max_lv": 1, "costs": [500]},
    "infinite_lv": {
      "name": "🌌 무한한 성장",
      "desc": "[해금 조건: 가위바위보의 신 Lv.1] Lv.1~9 전 패 승률 +1%씩 증가 | Lv.10 초월 시 최종 승률 90.00% + 포인트 10배 + 전략 아이템 무료!",
      "max_lv": 10,
      "costs": [1000, 1500, 2200, 3000, 4000, 5200, 6500, 8000, 10000, 15000],
    },
  },
  "items": {
    "clairvoyance": {"name": "🔮 천리안", "desc": "구매 즉시 이번 판에 컴퓨터가 '내지 않을 패' 1개를 미리 공개합니다.", "base_cost": 15},
    "shield": {"name": "🛡️ 방패", "desc": "이번 판 기본 결과가 패배일 경우 '무승부'로 판정을 변경해 연승을 지킵니다.", "base_cost": 20},
    "bribe": {"name": "📜 심판 매수", "desc": "이번 판 확률 추첨에서 순수하게 비겼을 경우 무조건 '승리'로 판정을 변경합니다.", "base_cost": 25},
    "double_bet": {"name": "🎲 더블 베팅", "desc": "승리 시 최종 획득 포인트 3배! 단, 패배 시 전술적 후퇴가 무시되고 연승이 초기화됩니다.", "base_cost": 20},
  },
}

moves = ["가위", "바위", "보"]
move_emoji = {"가위": "✂️ 가위", "바위": "✊ 바위", "보": "🖐️ 보"}


# 가위바위보 전용 세션 상태 초기화
def init_rps_state():
  defaults = {
    "rps_points": 0,
    "rps_streak": 0,
    "rps_last_result": None,
    "rps_clairvoyance_excluded": None,
  }
  for k, v in defaults.items():
    if k not in st.session_state:
      st.session_state[k] = v

  for pk in upg_cfg["passives"]:
    st.session_state.setdefault(f"rps_{pk}", 0)
  for ik in upg_cfg["items"]:
    st.session_state.setdefault(f"rps_item_{ik}", False)


# 선택한 패의 강화 상태를 반영한 (승/무/패) 확률 계산
def get_move_probabilities(move: str):
  lv_map = {"가위": "rps_scissors_lv", "바위": "rps_rock_lv", "보": "rps_paper_lv"}
  m_lv = st.session_state[lv_map[move]]
  g_lv = st.session_state["rps_god_lv"]
  inf_lv = st.session_state["rps_infinite_lv"]

  b_win = 1.0 / 3.0
  lv_bon = m_lv * 0.04
  g_bon = 0.20 if g_lv >= 1 else 0.0
  inf_bon = 0.1667 if inf_lv >= 10 else inf_lv * 0.01

  # 최대 승률을 0.90으로 제한하고 잔차를 패배 확률에 반영해 합계 1.0 보장
  p_win = min(0.90, b_win + lv_bon + g_bon + inf_bon)
  rem = max(0.0, 1.0 - p_win)
  p_draw = rem / 2.0
  p_lose = max(0.0, 1.0 - p_win - p_draw)
  return p_win, p_draw, p_lose


# 할인율과 초월 효과를 반영한 전략 아이템 가격 계산
def get_discounted_item_cost(ik: str) -> int:
  if st.session_state["rps_infinite_lv"] >= 10:
    return 0
  b_cost = upg_cfg["items"][ik]["base_cost"]
  disc_lv = st.session_state["rps_discount_lv"]
  return (b_cost * (10 - disc_lv)) // 10


# 플레이어 패와 승패 결과로 컴퓨터 패 역산
def get_cpu_move_from_result(p_move: str, res: str) -> str:
  idx = moves.index(p_move)
  if res == "draw":
    return p_move
  return moves[(idx - 1) % 3] if res == "win" else moves[(idx + 1) % 3]


# 두 패의 기본 상성 결과('win', 'draw', 'lose') 반환
def get_result_between_moves(p_move: str, c_move: str) -> str:
  if p_move == c_move:
    return "draw"
  return "win" if (moves.index(p_move) - moves.index(c_move)) % 3 == 1 else "lose"


# 1라운드 가위바위보 추첨, 아이템·패시브 정산, JSON 기록 실행
def play_rps_round(p_move: str):
  logs = []
  p_win, p_draw, p_lose = get_move_probabilities(p_move)
  p_map = {"win": p_win, "draw": p_draw, "lose": p_lose}

  # 천리안 활성 시 제외 패를 뺀 2개 결과만 정규화해 추첨
  excl = st.session_state["rps_clairvoyance_excluded"]
  if st.session_state["rps_item_clairvoyance"] and excl is not None:
    outs = [get_result_between_moves(p_move, cm) for cm in moves if cm != excl]
    probs = [p_map[out] for out in outs]
    p0 = probs[0] / sum(probs)
    base_res = str(np.random.choice(outs, p=[p0, max(0.0, 1.0 - p0)]))
    logs.append(f"🔮 **[천리안]** 적용: 컴퓨터는 [{move_emoji[excl]}]를 내지 않았습니다.")
  else:
    base_res = str(np.random.choice(["win", "draw", "lose"], p=[p_win, p_draw, p_lose]))

  c_move = get_cpu_move_from_result(p_move, base_res)
  fin_res = base_res

  # 순수 무승부 -> 심판 매수/비기는 기술 체크, 기본 패배 -> 방패 체크
  if base_res == "draw":
    if st.session_state["rps_item_bribe"]:
      fin_res = "win"
      logs.append("📜 **[심판 매수]** 발동! 순수 무승부가 **승리**로 변경되었습니다.")
    else:
      dtw_lv = st.session_state["rps_draw_to_win_lv"]
      if dtw_lv > 0 and random.random() < dtw_lv * 0.05:
        fin_res = "win"
        logs.append(f"✨ **[비기는 기술]** 발동! ({dtw_lv * 5}% 확률) 무승부가 **승리**로 전환되었습니다.")
  elif base_res == "lose" and st.session_state["rps_item_shield"]:
    fin_res = "draw"
    logs.append("🛡️ **[방패]** 발동! 패배를 방어하여 **무승부**로 변경되었습니다. (연승 유지)")

  # 최종 승패에 따른 포인트·연승 정산
  pts, brk = 0, []
  dbl = st.session_state["rps_item_double_bet"]

  if fin_res == "win":
    st.session_state["rps_streak"] += 1
    streak = st.session_state["rps_streak"]
    gain = 10
    brk.append("기본 +10 P")

    st_lv = st.session_state["rps_streak_bonus_lv"]
    if streak >= 2 and st_lv > 0:
      st_pt = st_lv * 5
      gain += st_pt
      brk.append(f"연승의 기세({streak}연승) +{st_pt} P")

    s_lv, r_lv, p_lv = st.session_state["rps_scissors_lv"], st.session_state["rps_rock_lv"], st.session_state["rps_paper_lv"]
    bal_lv = st.session_state["rps_balance_lv"]
    if bal_lv > 0 and s_lv > 0 and (s_lv == r_lv == p_lv):
      bal_pt = bal_lv * 6
      gain += bal_pt
      brk.append(f"균형의 수호자 +{bal_pt} P")

    if st.session_state["rps_god_lv"] >= 1:
      gain *= 2
      brk.append("👑 가위바위보의 신 (x2배)")
    if st.session_state["rps_infinite_lv"] >= 10:
      gain *= 10
      brk.append("🌌 무한한 성장 MAX (x10배)")
    if dbl:
      gain *= 3
      brk.append("🎲 더블 베팅 (x3배)")
      logs.append("🎲 **[더블 베팅]** 대성공! 최종 획득 포인트가 **3배**가 되었습니다.")

    pts = gain
    st.session_state["rps_points"] += pts

  elif fin_res == "draw":
    if dbl:
      logs.append("🎲 **[더블 베팅]** 무승부로 끝나 연승과 포인트 변동 없이 종료되었습니다.")

  else:
    if dbl:
      prev_s = st.session_state["rps_streak"]
      st.session_state["rps_streak"] = 0
      logs.append(f"🎲 **[더블 베팅]** 실패! [전술적 후퇴]가 무효화되고 연승({prev_s}연승 → 0연승)이 즉시 초기화되었습니다.")
    else:
      k_lv = st.session_state["rps_keep_streak_lv"]
      streak = st.session_state["rps_streak"]
      kept = streak > 0 and k_lv > 0 and random.random() < k_lv * 0.05
      if kept:
        logs.append(f"🏳️ **[전술적 후퇴]** 발동! ({k_lv * 5}% 확률) 패배했지만 {streak}연승을 지켜냈습니다.")
      else:
        if streak > 0:
          logs.append(f"💔 연승 기록({streak}연승)이 초기화되었습니다.")
        st.session_state["rps_streak"] = 0

  # 사용한 일회성 전략 아이템 일괄 소모
  used_items = []
  for ik, info in upg_cfg["items"].items():
    sk = f"rps_item_{ik}"
    if st.session_state[sk]:
      used_items.append(info["name"])
      st.session_state[sk] = False
  st.session_state["rps_clairvoyance_excluded"] = None
  if used_items:
    logs.append(f"🎒 사용 완료 소모품: {', '.join(used_items)}")

  st.session_state["rps_last_result"] = {
    "player_move": p_move,
    "cpu_move": c_move,
    "base_result": base_res,
    "final_result": fin_res,
    "earned_points": pts,
    "point_breakdown": brk,
    "logs": logs,
  }
  dm.record_game_result(
    game_key="rps",
    is_win=(fin_res == "win"),
    score=st.session_state["rps_streak"],
    lower_is_better=False,
  )


# 상단 상태 요약(포인트, 연승, 패별 승률, 장착 아이템) 출력
def render_summary():
  c1, c2 = st.columns(2)
  with c1:
    st.metric("💰 현재 보유 포인트", f"{st.session_state['rps_points']:,} P")
  with c2:
    st.metric("🔥 현재 연승", f"{st.session_state['rps_streak']} 연승")

  st.markdown("##### 📊 현재 패별 적용 승률")
  rc1, rc2, rc3 = st.columns(3)
  rc1.info(f"✂️ 가위 승률: **{get_move_probabilities('가위')[0] * 100:.2f}%**")
  rc2.info(f"✊ 바위 승률: **{get_move_probabilities('바위')[0] * 100:.2f}%**")
  rc3.info(f"🖐️ 보 승률: **{get_move_probabilities('보')[0] * 100:.2f}%**")

  badges = [info["name"] for ik, info in upg_cfg["items"].items() if st.session_state[f"rps_item_{ik}"]]
  if badges:
    st.success(f"🎒 **장착 중인 일회성 아이템:** {' | '.join(f'**`{b}`**' for b in badges)}")
  else:
    st.caption("🎒 장착 중인 일회성 아이템이 없습니다. 하단 상점에서 전략 아이템을 1개 구매할 수 있습니다.")

  excl = st.session_state["rps_clairvoyance_excluded"]
  if st.session_state["rps_item_clairvoyance"] and excl:
    st.warning(f"🔮 **천리안 정보:** 이번 판 컴퓨터는 **{move_emoji[excl]}**를 절대 내지 않습니다!")


# 직전 라운드 결과 카드와 상세 로그 출력
def render_last_round_result():
  last = st.session_state["rps_last_result"]
  if last is None:
    return

  st.markdown("#### 📜 직전 라운드 결과")
  p_emo, c_emo = move_emoji[last["player_move"]], move_emoji[last["cpu_move"]]
  if last["final_result"] == "win":
    st.success(f"🎉 **승리!** (나: {p_emo} vs 컴퓨터: {c_emo})  |  **+{last['earned_points']:,} P 획득!**")
  elif last["final_result"] == "draw":
    st.warning(f"🤝 **무승부!** (나: {p_emo} vs 컴퓨터: {c_emo})  |  포인트 변동 없음")
  else:
    st.error(f"💀 **패배...** (나: {p_emo} vs 컴퓨터: {c_emo})")

  if last["point_breakdown"]:
    st.caption(f"💰 포인트 내역: {' + '.join(last['point_breakdown'])}")
  if last["logs"]:
    with st.container(border=True):
      for l_msg in last["logs"]:
        st.markdown(f"- {l_msg}")


# 영구 능력치 강화 및 일회성 전략 아이템 상점 렌더링
def render_shop():
  st.subheader("🏪 강화 상점")
  t_pas, t_itm = st.tabs(["⚡ 영구 능력치 강화", "🎒 일회성 전략 아이템"])

  with t_pas:
    s_lv, r_lv, p_lv = st.session_state["rps_scissors_lv"], st.session_state["rps_rock_lv"], st.session_state["rps_paper_lv"]
    g_lv = st.session_state["rps_god_lv"]

    for pk, p_inf in upg_cfg["passives"].items():
      sk = f"rps_{pk}"
      c_lv, m_lv = st.session_state[sk], p_inf["max_lv"]

      with st.container(border=True):
        c_inf, c_btn = st.columns([3, 1])
        with c_inf:
          st.markdown(f"**{p_inf['name']}** `Lv.{c_lv} / {m_lv}`")
          st.caption(p_inf["desc"])
        with c_btn:
          if c_lv >= m_lv:
            st.button("최대 레벨", key=f"rps_buy_{pk}", disabled=True, use_container_width=True)
          else:
            cost = p_inf["costs"][c_lv]
            locked = (pk == "god_lv" and not (s_lv == r_lv == p_lv == 5)) or (pk == "infinite_lv" and g_lv < 1)
            lbl = f"🔒 잠김 ({cost:,} P)" if locked else f"강화 ({cost:,} P)"
            dis = locked or st.session_state["rps_points"] < cost
            if st.button(lbl, key=f"rps_buy_{pk}", disabled=dis, use_container_width=True):
              st.session_state["rps_points"] -= cost
              st.session_state[sk] += 1
              st.toast(f"{p_inf['name']} Lv.{c_lv + 1} 강화 완료!", icon="⚡")
              st.rerun()

  with t_itm:
    disc_lv, inf_lv = st.session_state["rps_discount_lv"], st.session_state["rps_infinite_lv"]
    if inf_lv >= 10:
      st.success("🌌 **[무한한 성장 Lv.10]** 초월 효과 적용 중: 모든 전략 아이템 **무료(0 P)**!")
    elif disc_lv > 0:
      st.info(f"💰 **[상인의 협상]** 적용 중: 일회성 아이템 **{disc_lv * 10}% 할인!**")

    has_item = any(st.session_state[f"rps_item_{k}"] for k in upg_cfg["items"])
    if has_item:
      st.warning("🎒 전략 아이템은 한 판에 **1개만** 장착할 수 있습니다. 이번 판을 진행한 뒤 다른 아이템을 구매하세요.")

    for ik, i_inf in upg_cfg["items"].items():
      sk = f"rps_item_{ik}"
      owned = st.session_state[sk]
      f_cost, b_cost = get_discounted_item_cost(ik), i_inf["base_cost"]

      with st.container(border=True):
        c_inf, c_btn = st.columns([3, 1])
        with c_inf:
          p_lbl = f"~~{b_cost:,} P~~ → **{f_cost:,} P**" if f_cost < b_cost else f"**{f_cost:,} P**"
          st.markdown(f"**{i_inf['name']}** ({p_lbl})")
          st.caption(i_inf["desc"])
        with c_btn:
          if owned:
            st.button("장착 중", key=f"rps_buy_item_{ik}", disabled=True, use_container_width=True)
          elif has_item:
            st.button("구매 불가", key=f"rps_buy_item_{ik}", disabled=True, use_container_width=True)
          else:
            dis = st.session_state["rps_points"] < f_cost
            if st.button(f"구매 ({f_cost:,} P)", key=f"rps_buy_item_{ik}", disabled=dis, use_container_width=True):
              st.session_state["rps_points"] -= f_cost
              st.session_state[sk] = True
              if ik == "clairvoyance":
                excl = random.choice(moves)
                st.session_state["rps_clairvoyance_excluded"] = excl
                st.toast(f"🔮 천리안 발동! 이번 판 컴퓨터는 [{excl}]를 내지 않습니다!", icon="🔮")
              else:
                st.toast(f"{i_inf['name']} 장착 완료! 다음 1판에 적용됩니다.", icon="🎒")
              st.rerun()


# 성장형 가위바위보 메인 UI 진입점
def run():
  init_rps_state()

  # 사이드바 시연용 포인트 지급 버튼
  with st.sidebar:
    st.divider()
    st.caption("가위바위보 발표 시연용 치트")
    if st.button("🛠️ [시연용] +500 P 지급", key="rps_cheat_500", use_container_width=True):
      st.session_state["rps_points"] += 500
      st.toast("시연용 포인트 500 P가 지급되었습니다!", icon="🛠️")
      st.rerun()
    if st.button("🚀 [시연용] +10,000 P 지급", key="rps_cheat_10000", use_container_width=True):
      st.session_state["rps_points"] += 10000
      st.toast("후반 시연용 포인트 10,000 P가 지급되었습니다!", icon="🚀")
      st.rerun()

  st.header("✊ 성장형 가위바위보")
  st.caption("포인트를 모아 종결 패시브 [🌌 무한한 성장]에 도전하고 전략 아이템으로 승부하세요!")

  render_summary()
  st.divider()

  st.subheader("🎮 승부 선택")
  btn_cfg = [("✂️ 가위 내기", "rps_btn_scissors", "가위"), ("✊ 바위 내기", "rps_btn_rock", "바위"), ("🖐️ 보 내기", "rps_btn_paper", "보")]
  for col, (lbl, key, mv) in zip(st.columns(3), btn_cfg):
    with col:
      if st.button(lbl, key=key, use_container_width=True, type="primary"):
        play_rps_round(mv)
        st.rerun()

  render_last_round_result()
  st.divider()
  render_shop()
