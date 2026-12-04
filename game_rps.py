import random  # 패시브 확률 판정 및 천리안 제외 패 무작위 선택용 기본 모듈
import numpy as np  # 가중 확률 기반 승/무/패 추첨을 위한 라이브러리
import streamlit as st  # 웹 화면 UI 구성을 위한 스트림릿 라이브러리
import data_manager as dm  # 프로젝트 공용 JSON 전적 기록 관리 모듈

# ==============================================================================
# [상점 및 업그레이드 데이터 명세]
# 영구 패시브 10종과 일회성 전략 아이템 4종의 설정을 딕셔너리로 구조화합니다.
# ==============================================================================
UPGRADE_CONFIG = {
    "passives": {
        "scissors_lv": {
            "name": "✂️ 가위 연마",
            "desc": "가위 선택 시 승리 확률이 레벨당 +4% 증가합니다.",
            "max_lv": 5,
            "costs": [10, 25, 45, 70, 100],
        },
        "rock_lv": {
            "name": "✊ 바위 연마",
            "desc": "바위 선택 시 승리 확률이 레벨당 +4% 증가합니다.",
            "max_lv": 5,
            "costs": [10, 25, 45, 70, 100],
        },
        "paper_lv": {
            "name": "🖐️ 보자기 연마",
            "desc": "보 선택 시 승리 확률이 레벨당 +4% 증가합니다.",
            "max_lv": 5,
            "costs": [10, 25, 45, 70, 100],
        },
        "streak_bonus_lv": {
            "name": "🔥 연승의 기세",
            "desc": "2연승 이상일 때 승리 시 레벨당 추가 +5 P를 획득합니다. (최대 +25 P)",
            "max_lv": 5,
            "costs": [20, 40, 70, 110, 160],
        },
        "draw_to_win_lv": {
            "name": "✨ 비기는 기술",
            "desc": "무승부 판정 시 레벨당 +5% 확률로 강제 승리로 전환합니다. (최대 25%)",
            "max_lv": 5,
            "costs": [15, 30, 50, 80, 125],
        },
        "keep_streak_lv": {
            "name": "🏳️ 전술적 후퇴",
            "desc": "패배 판정 시 레벨당 +5% 확률로 연승 초기화를 방어합니다. (최대 25%)",
            "max_lv": 5,
            "costs": [25, 50, 80, 120, 175],
        },
        "discount_lv": {
            "name": "💰 상인의 협상",
            "desc": "일회성 전략 아이템 구매 비용을 레벨당 10% 할인받습니다. (최대 50%)",
            "max_lv": 5,
            "costs": [15, 30, 50, 75, 100],
        },
        "balance_lv": {
            "name": "⚖️ 균형의 수호자",
            "desc": "가위·바위·보 연마 레벨이 모두 같을 때(0 제외) 승리 시 레벨당 +6 P를 추가 획득합니다.",
            "max_lv": 5,
            "costs": [20, 40, 65, 95, 130],
        },
        "god_lv": {
            "name": "👑 가위바위보의 신",
            "desc": "[해금 조건: 가위·바위·보 연마 모두 Lv.5] 전 패 승률 +20% 및 승리 포인트 2배!",
            "max_lv": 1,
            "costs": [500],
        },
        "infinite_lv": {
            "name": "🌌 무한한 성장",
            "desc": (
                "[해금 조건: 가위바위보의 신 Lv.1] Lv.1~9 전 패 승률 +1%씩 증가 | "
                "Lv.10 초월 시 최종 승률 90.00% + 포인트 10배 + 전략 아이템 무료!"
            ),
            "max_lv": 10,
            "costs": [1000, 1500, 2200, 3000, 4000, 5200, 6500, 8000, 10000, 15000],
        },
    },
    "items": {
        "clairvoyance": {
            "name": "🔮 천리안",
            "desc": "구매 즉시 이번 판에 컴퓨터가 '내지 않을 패' 1개를 미리 공개합니다.",
            "base_cost": 15,
        },
        "shield": {
            "name": "🛡️ 방패",
            "desc": "이번 판 기본 결과가 패배일 경우 '무승부'로 판정을 변경해 연승을 지킵니다.",
            "base_cost": 20,
        },
        "bribe": {
            "name": "📜 심판 매수",
            "desc": "이번 판 확률 추첨에서 순수하게 비겼을 경우 무조건 '승리'로 판정을 변경합니다.",
            "base_cost": 25,
        },
        "double_bet": {
            "name": "🎲 더블 베팅",
            "desc": "승리 시 최종 획득 포인트 3배! 단, 패배 시 전술적 후퇴가 무시되고 연승이 초기화됩니다.",
            "base_cost": 20,
        },
    },
}

# 가위, 바위, 보 기본 패 목록 및 화면 출력용 이모지 매핑
MOVES = ["가위", "바위", "보"]
MOVE_EMOJI = {"가위": "✂️ 가위", "바위": "✊ 바위", "보": "🖐️ 보"}


def init_rps_state():
    """
    성장형 가위바위보 게임에 필요한 모든 상태 변수를 스트림릿 세션에 안전하게 초기화하는 함수입니다.
    다른 미니게임이나 로비로 이동했다가 다시 돌아와도 기존 포인트, 연승, 강화 레벨이 유지되도록
    세션 상태에 해당 키가 없을 때만 기본값을 할당합니다.
    """
    # 기본 재화, 연승 횟수(rps_streak), 직전 라운드 결과, 천리안 제외 패 초기화
    default_states = {
        "rps_points": 0,                    # 현재 보유 포인트
        "rps_streak": 0,                    # 현재 연승 횟수 (기존 프로젝트 규격과 동일)
        "rps_last_result": None,            # 직전 라운드 결과 요약 정보
        "rps_clairvoyance_excluded": None,  # 천리안으로 제외된 컴퓨터 패
    }
    for key, val in default_states.items():
        if key not in st.session_state:
            st.session_state[key] = val

    # 영구 패시브 10종(무한한 성장 포함) 레벨 초기화 (기본 0레벨)
    for passive_key in UPGRADE_CONFIG["passives"]:
        state_key = f"rps_{passive_key}"
        if state_key not in st.session_state:
            st.session_state[state_key] = 0

    # 일회성 전략 아이템 4종 보유 여부 초기화 (기본 미보유)
    for item_key in UPGRADE_CONFIG["items"]:
        state_key = f"rps_item_{item_key}"
        if state_key not in st.session_state:
            st.session_state[state_key] = False


def get_move_probabilities(move: str):
    """
    플레이어가 선택한 패(가위/바위/보)의 현재 강화 레벨, 신 패시브, 무한한 성장 레벨을 반영하여
    [승리 확률, 무승부 확률, 패배 확률] 튜플을 계산하는 함수입니다.
    부동소수점 오차나 합계 초과로 인한 넘파이 오류를 막기 위해 승률 상한선을 0.90으로 고정합니다.
    """
    lv_key_map = {
        "가위": "rps_scissors_lv",
        "바위": "rps_rock_lv",
        "보": "rps_paper_lv",
    }
    move_lv = st.session_state[lv_key_map[move]]
    god_lv = st.session_state["rps_god_lv"]
    infinite_lv = st.session_state["rps_infinite_lv"]

    # 1. 기본 승률 (1/3 = 약 33.33%)
    base_win = 1.0 / 3.0
    # 2. 선택한 패 연마 보너스 (레벨당 +4%, 최대 +20%)
    lv_bonus = move_lv * 0.04
    # 3. [가위바위보의 신] 해금 보너스 (+20%)
    god_bonus = 0.20 if god_lv >= 1 else 0.0
    # 4. [무한한 성장] 보너스 (Lv.1~9는 레벨당 +1%, Lv.10 초월 시 +16.67%로 최종 90.00% 달성)
    if infinite_lv >= 10:
        infinite_bonus = 0.1667
    else:
        infinite_bonus = infinite_lv * 0.01

    # 최종 승리 확률 계산 및 상한선(0.90) 고정 안전장치 적용
    raw_win = base_win + lv_bonus + god_bonus + infinite_bonus
    p_win = min(0.90, raw_win)

    # 남은 확률을 무승부와 패배에 균등 분배하고 마지막 항에서 잔차를 보정해 총합 1.0 보장
    remaining = max(0.0, 1.0 - p_win)
    p_draw = remaining / 2.0
    p_lose = max(0.0, 1.0 - p_win - p_draw)

    return p_win, p_draw, p_lose


def get_discounted_item_cost(item_key: str) -> int:
    """
    일회성 전략 아이템의 최종 구매 가격을 계산하는 함수입니다.
    [무한한 성장] Lv.10 초월 달성 시 모든 일회성 전략 아이템을 무료(0 P)로 제공하며,
    그 외에는 [상인의 협상] 레벨(레벨당 10% 할인, 최대 50%)을 소수점 버림 정수로 적용합니다.
    """
    if st.session_state["rps_infinite_lv"] >= 10:
        return 0

    base_cost = UPGRADE_CONFIG["items"][item_key]["base_cost"]
    discount_lv = st.session_state["rps_discount_lv"]
    # 부동소수점 오차 방지를 위해 정수 나눗셈으로 소수점 버림 계산
    return (base_cost * (10 - discount_lv)) // 10


def get_cpu_move_from_result(player_move: str, result: str) -> str:
    """
    플레이어의 패와 확률 추첨으로 결정된 승/무/패 결과를 바탕으로
    논리적 모순이 없는 컴퓨터의 패를 역산해 반환하는 함수입니다.
    """
    idx = MOVES.index(player_move)
    if result == "draw":
        return player_move
    elif result == "win":
        return MOVES[(idx - 1) % 3]
    else:
        return MOVES[(idx + 1) % 3]


def get_result_between_moves(player_move: str, cpu_move: str) -> str:
    """
    두 패의 상성을 비교하여 기본 승패('win', 'draw', 'lose')를 반환하는 보조 함수입니다.
    """
    if player_move == cpu_move:
        return "draw"
    p_idx = MOVES.index(player_move)
    c_idx = MOVES.index(cpu_move)
    if (p_idx - c_idx) % 3 == 1:
        return "win"
    return "lose"


def play_rps_round(player_move: str):
    """
    가위/바위/보 버튼 클릭 시 1라운드를 진행하는 핵심 로직 함수입니다.
    1) 확률 기반 기본 승/무/패 추첨 (천리안 활성 시 제외 패를 뺀 2개 결과만 정규화 추첨)
    2) 판정 분리: 순수 무승부(base_result == "draw")일 때만 [심판 매수] 또는 [비기는 기술] 체크
    3) 기본 패배(base_result == "lose")일 때 [방패] 체크
    4) 최종 결과에 따른 포인트/연승/더블 베팅 페널티 정산 및 아이템 소모
    5) data_manager.record_game_result() 호출로 대시보드와 JSON 파일 동기화
    """
    logs = []

    # 1. 현재 선택한 패의 확률 계산
    p_win, p_draw, p_lose = get_move_probabilities(player_move)
    prob_map = {"win": p_win, "draw": p_draw, "lose": p_lose}

    # 2. [천리안] 사용 여부에 따른 기본 결과 추첨
    excluded_move = st.session_state["rps_clairvoyance_excluded"]
    if st.session_state["rps_item_clairvoyance"] and excluded_move is not None:
        # 공개된 '안 낼 패'를 제외한 나머지 2개 패에 대응하는 결과만 추첨 후보로 제한
        possible_cpu_moves = [m for m in MOVES if m != excluded_move]
        valid_outcomes = [get_result_between_moves(player_move, cm) for cm in possible_cpu_moves]
        valid_probs = [prob_map[out] for out in valid_outcomes]

        # 부동소수점 오차로 합계 오류가 나지 않도록 첫 번째 확률을 계산한 뒤 두 번째 확률을 (1 - p0)로 고정
        total_valid = sum(valid_probs)
        p0 = valid_probs[0] / total_valid
        normalized_probs = [p0, max(0.0, 1.0 - p0)]
        base_result = str(np.random.choice(valid_outcomes, p=normalized_probs))
        logs.append(
            f"🔮 **[천리안]** 적용: 컴퓨터는 [{MOVE_EMOJI[excluded_move]}]를 내지 않았습니다."
        )
    else:
        # 일반 추첨: 총합 1.0이 보장된 확률 배열로 추첨
        base_result = str(np.random.choice(["win", "draw", "lose"], p=[p_win, p_draw, p_lose]))

    # 추첨 결과에 맞춰 컴퓨터의 실제 패를 역산
    cpu_move = get_cpu_move_from_result(player_move, base_result)
    final_result = base_result

    # 3. 판정 우선순위 및 [방패 + 심판 매수] 판정 분리 처리
    if base_result == "draw":
        # 반드시 확률 추첨으로 처음부터 순수하게 비겼을 때만 [심판 매수] 발동 가능
        if st.session_state["rps_item_bribe"]:
            final_result = "win"
            logs.append("📜 **[심판 매수]** 발동! 순수 무승부가 **승리**로 변경되었습니다.")
        else:
            # 미보유 시 [비기는 기술] 패시브 확률 체크 (레벨당 +5%)
            draw_to_win_lv = st.session_state["rps_draw_to_win_lv"]
            if draw_to_win_lv > 0:
                chance = draw_to_win_lv * 0.05
                if random.random() < chance:
                    final_result = "win"
                    logs.append(
                        f"✨ **[비기는 기술]** 발동! ({int(chance * 100)}% 확률) 무승부가 **승리**로 전환되었습니다."
                    )

    elif base_result == "lose":
        # 기본 판정이 패배일 경우 [방패] 아이템 보유 시 무승부로 변경 (심판 매수로 연쇄 전환되지 않음)
        if st.session_state["rps_item_shield"]:
            final_result = "draw"
            logs.append("🛡️ **[방패]** 발동! 패배를 방어하여 **무승부**로 변경되었습니다. (연승 유지)")

    # 4. 최종 결과에 따른 포인트 보상, 연승, 더블 베팅 리스크 정산
    earned_points = 0
    point_breakdown = []
    double_bet_active = st.session_state["rps_item_double_bet"]

    if final_result == "win":
        # 승리 시 연승 +1 증가
        st.session_state["rps_streak"] += 1
        current_streak = st.session_state["rps_streak"]

        # 기본 승리 보상 10 P
        base_pt = 10
        point_breakdown.append(f"기본 +{base_pt} P")

        # [연승의 기세] 보너스: 2연승 이상일 때 레벨당 +5 P
        streak_lv = st.session_state["rps_streak_bonus_lv"]
        streak_pt = 0
        if current_streak >= 2 and streak_lv > 0:
            streak_pt = streak_lv * 5
            point_breakdown.append(f"연승의 기세({current_streak}연승) +{streak_pt} P")

        # [균형의 수호자] 보너스: 가위·바위·보 연마 레벨이 모두 같을 때(0 제외) 레벨당 +6 P
        s_lv = st.session_state["rps_scissors_lv"]
        r_lv = st.session_state["rps_rock_lv"]
        p_lv = st.session_state["rps_paper_lv"]
        balance_lv = st.session_state["rps_balance_lv"]
        balance_pt = 0
        if balance_lv > 0 and s_lv > 0 and (s_lv == r_lv == p_lv):
            balance_pt = balance_lv * 6
            point_breakdown.append(f"균형의 수호자 +{balance_pt} P")

        # 기본 + 패시브 합산
        total_gain = base_pt + streak_pt + balance_pt

        # [가위바위보의 신] 해금 시 획득 포인트 2배
        if st.session_state["rps_god_lv"] >= 1:
            total_gain *= 2
            point_breakdown.append("👑 가위바위보의 신 (x2배)")

        # [무한한 성장] Lv.10 초월 달성 시 모든 획득 포인트 10배
        if st.session_state["rps_infinite_lv"] >= 10:
            total_gain *= 10
            point_breakdown.append("🌌 무한한 성장 MAX (x10배)")

        # [더블 베팅] 리메이크: 승리 시 최종 획득 포인트 3배
        if double_bet_active:
            total_gain *= 3
            point_breakdown.append("🎲 더블 베팅 (x3배)")
            logs.append("🎲 **[더블 베팅]** 대성공! 최종 획득 포인트가 **3배**가 되었습니다.")

        earned_points = total_gain
        st.session_state["rps_points"] += earned_points

    elif final_result == "draw":
        # 무승부 시 포인트 증감 없이 연승 유지
        if double_bet_active:
            logs.append("🎲 **[더블 베팅]** 무승부로 끝나 연승과 포인트 변동 없이 종료되었습니다.")

    else:
        # 최종 패배 확정 시: [더블 베팅] 활성 상태라면 전술적 후퇴를 무시하고 연승 즉시 초기화
        if double_bet_active:
            prev_streak = st.session_state["rps_streak"]
            st.session_state["rps_streak"] = 0
            logs.append(
                f"🎲 **[더블 베팅]** 실패! [전술적 후퇴]가 무효화되고 "
                f"연승({prev_streak}연승 → 0연승)이 즉시 초기화되었습니다."
            )
        else:
            # 일반 패배 시 [전술적 후퇴] 패시브 확률 체크 (레벨당 +5%)
            streak_kept_by_passive = False
            keep_lv = st.session_state["rps_keep_streak_lv"]
            if st.session_state["rps_streak"] > 0 and keep_lv > 0:
                chance = keep_lv * 0.05
                if random.random() < chance:
                    streak_kept_by_passive = True
                    logs.append(
                        f"🏳️ **[전술적 후퇴]** 발동! ({int(chance * 100)}% 확률) 패배했지만 "
                        f"{st.session_state['rps_streak']}연승을 지켜냈습니다."
                    )

            if not streak_kept_by_passive:
                if st.session_state["rps_streak"] > 0:
                    logs.append(f"💔 연승 기록({st.session_state['rps_streak']}연승)이 초기화되었습니다.")
                st.session_state["rps_streak"] = 0

    # 5. 일회성 전략 아이템 다음 1판 자동 소모 처리
    consumed_items = []
    for item_key, item_info in UPGRADE_CONFIG["items"].items():
        state_key = f"rps_item_{item_key}"
        if st.session_state[state_key]:
            consumed_items.append(item_info["name"])
            st.session_state[state_key] = False
    st.session_state["rps_clairvoyance_excluded"] = None

    if consumed_items:
        logs.append(f"🎒 사용 완료 소모품: {', '.join(consumed_items)}")

    # 6. 직전 라운드 결과 요약 저장
    st.session_state["rps_last_result"] = {
        "player_move": player_move,
        "cpu_move": cpu_move,
        "base_result": base_result,
        "final_result": final_result,
        "earned_points": earned_points,
        "point_breakdown": point_breakdown,
        "logs": logs,
    }

    # 7. 공용 데이터 관리자(data_manager)에 승패 및 연승 기록 동기화 (무승부/패배는 False 처리)
    dm.record_game_result(
        game_key="rps",
        is_win=(final_result == "win"),
        score=st.session_state["rps_streak"],
        lower_is_better=False,
    )


def render_summary():
    """
    상단 상태 대시보드(보유 포인트, 현재 연승, 패별 적용 총 승률, 장착 중인 아이템 배지)를 출력하는 함수입니다.
    """
    col1, col2 = st.columns(2)
    with col1:
        st.metric("💰 현재 보유 포인트", f"{st.session_state['rps_points']:,} P")
    with col2:
        st.metric("🔥 현재 연승", f"{st.session_state['rps_streak']} 연승")

    # 각 패별 현재 적용 중인 총 승률 계산 및 표시
    win_s, _, _ = get_move_probabilities("가위")
    win_r, _, _ = get_move_probabilities("바위")
    win_p, _, _ = get_move_probabilities("보")

    st.markdown("##### 📊 현재 패별 적용 승률")
    rate_c1, rate_c2, rate_c3 = st.columns(3)
    rate_c1.info(f"✂️ 가위 승률: **{win_s * 100:.2f}%**")
    rate_c2.info(f"✊ 바위 승률: **{win_r * 100:.2f}%**")
    rate_c3.info(f"🖐️ 보 승률: **{win_p * 100:.2f}%**")

    # 보유 중인 일회성 아이템 배지 표시
    active_badges = []
    for item_key, item_info in UPGRADE_CONFIG["items"].items():
        if st.session_state[f"rps_item_{item_key}"]:
            active_badges.append(item_info["name"])

    if active_badges:
        badge_text = " | ".join([f"**`{b}`**" for b in active_badges])
        st.success(f"🎒 **장착 중인 일회성 아이템:** {badge_text}")
    else:
        st.caption("🎒 장착 중인 일회성 아이템이 없습니다. 하단 상점에서 전략 아이템을 1개 구매할 수 있습니다.")

    # 천리안이 활성화된 경우 컴퓨터가 내지 않을 패 안내
    if st.session_state["rps_item_clairvoyance"] and st.session_state["rps_clairvoyance_excluded"]:
        excluded = st.session_state["rps_clairvoyance_excluded"]
        st.warning(f"🔮 **천리안 정보:** 이번 판 컴퓨터는 **{MOVE_EMOJI[excluded]}**를 절대 내지 않습니다!")


def run():
    """
    main.py에서 가위바위보 게임을 선택했을 때 호출되는 메인 진입점 함수입니다.
    """
    # 모든 세션 상태 변수를 가장 먼저 안전하게 초기화
    init_rps_state()

    # 사이드바 하단에 발표 시연용 치트 버튼 2종(+500 P, +10,000 P) 배치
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

    # 1. 상단: 포인트, 연승, 승률, 보유 아이템 배지 출력
    render_summary()

    st.divider()

    # 2. 중단: 가위/바위/보 버튼 3개 및 직전 라운드 결과 출력
    st.subheader("🎮 승부 선택")
    btn_c1, btn_c2, btn_c3 = st.columns(3)
    with btn_c1:
        if st.button("✂️ 가위 내기", key="rps_btn_scissors", use_container_width=True, type="primary"):
            play_rps_round("가위")
            st.rerun()
    with btn_c2:
        if st.button("✊ 바위 내기", key="rps_btn_rock", use_container_width=True, type="primary"):
            play_rps_round("바위")
            st.rerun()
    with btn_c3:
        if st.button("🖐️ 보 내기", key="rps_btn_paper", use_container_width=True, type="primary"):
            play_rps_round("보")
            st.rerun()

    # 직전 라운드 결과 카드 및 로그 표시
    last = st.session_state["rps_last_result"]
    if last is not None:
        st.markdown("#### 📜 직전 라운드 결과")
        p_emoji = MOVE_EMOJI[last["player_move"]]
        c_emoji = MOVE_EMOJI[last["cpu_move"]]

        if last["final_result"] == "win":
            st.success(
                f"🎉 **승리!** (나: {p_emoji} vs 컴퓨터: {c_emoji})  |  "
                f"**+{last['earned_points']:,} P 획득!**"
            )
        elif last["final_result"] == "draw":
            st.warning(f"🤝 **무승부!** (나: {p_emoji} vs 컴퓨터: {c_emoji})  |  포인트 변동 없음")
        else:
            st.error(f"💀 **패배...** (나: {p_emoji} vs 컴퓨터: {c_emoji})")

        if last["point_breakdown"]:
            st.caption(f"💰 포인트 내역: {' + '.join(last['point_breakdown'])}")

        if last["logs"]:
            with st.container(border=True):
                for log_msg in last["logs"]:
                    st.markdown(f"- {log_msg}")

    st.divider()

    # 3. 하단: 강화 상점 (영구 능력치 강화 10종 / 일회성 전략 아이템 4종 탭 분리)
    st.subheader("🏪 강화 상점")
    tab_passive, tab_item = st.tabs(["⚡ 영구 능력치 강화", "🎒 일회성 전략 아이템"])

    # 탭 1: 영구 패시브 10종 반복문으로 자동 렌더링
    with tab_passive:
        s_lv = st.session_state["rps_scissors_lv"]
        r_lv = st.session_state["rps_rock_lv"]
        p_lv = st.session_state["rps_paper_lv"]
        god_lv = st.session_state["rps_god_lv"]

        for p_key, p_info in UPGRADE_CONFIG["passives"].items():
            state_key = f"rps_{p_key}"
            cur_lv = st.session_state[state_key]
            max_lv = p_info["max_lv"]
            is_max = cur_lv >= max_lv

            with st.container(border=True):
                info_col, btn_col = st.columns([3, 1])
                with info_col:
                    st.markdown(f"**{p_info['name']}** `Lv.{cur_lv} / {max_lv}`")
                    st.caption(p_info["desc"])

                with btn_col:
                    if is_max:
                        st.button(
                            "최대 레벨",
                            key=f"rps_buy_{p_key}",
                            disabled=True,
                            use_container_width=True,
                        )
                    else:
                        next_cost = p_info["costs"][cur_lv]
                        # 해금 조건 검사: [가위바위보의 신]은 가위·바위·보 모두 Lv.5, [무한한 성장]은 신 Lv.1
                        is_locked_god = (p_key == "god_lv") and not (s_lv == 5 and r_lv == 5 and p_lv == 5)
                        is_locked_infinite = (p_key == "infinite_lv") and (god_lv < 1)
                        not_enough_pt = st.session_state["rps_points"] < next_cost

                        if is_locked_god or is_locked_infinite:
                            st.button(
                                f"🔒 잠김 ({next_cost:,} P)",
                                key=f"rps_buy_{p_key}",
                                disabled=True,
                                use_container_width=True,
                            )
                        else:
                            if st.button(
                                f"강화 ({next_cost:,} P)",
                                key=f"rps_buy_{p_key}",
                                disabled=not_enough_pt,
                                use_container_width=True,
                            ):
                                st.session_state["rps_points"] -= next_cost
                                st.session_state[state_key] += 1
                                st.toast(f"{p_info['name']} Lv.{cur_lv + 1} 강화 완료!", icon="⚡")
                                st.rerun()

    # 탭 2: 일회성 전략 아이템 4종 (턴당 최대 1개 보유 제한 적용)
    with tab_item:
        discount_lv = st.session_state["rps_discount_lv"]
        infinite_lv = st.session_state["rps_infinite_lv"]

        # 무료 또는 할인 상태 안내 배너 표시
        if infinite_lv >= 10:
            st.success("🌌 **[무한한 성장 Lv.10]** 초월 효과 적용 중: 모든 전략 아이템 **무료(0 P)**!")
        elif discount_lv > 0:
            st.info(f"💰 **[상인의 협상]** 적용 중: 일회성 아이템 **{discount_lv * 10}% 할인!**")

        # 4종 중 이미 1개라도 보유 중인지 확인하여 동시 구매 원천 차단
        any_item_owned = any(
            st.session_state[f"rps_item_{k}"] for k in UPGRADE_CONFIG["items"]
        )
        if any_item_owned:
            st.warning("🎒 전략 아이템은 한 판에 **1개만** 장착할 수 있습니다. 이번 판을 진행한 뒤 다른 아이템을 구매하세요.")

        for i_key, i_info in UPGRADE_CONFIG["items"].items():
            state_key = f"rps_item_{i_key}"
            already_owned = st.session_state[state_key]
            final_cost = get_discounted_item_cost(i_key)
            base_cost = i_info["base_cost"]

            with st.container(border=True):
                info_col, btn_col = st.columns([3, 1])
                with info_col:
                    if final_cost < base_cost:
                        price_label = f"~~{base_cost:,} P~~ → **{final_cost:,} P**"
                    else:
                        price_label = f"**{final_cost:,} P**"
                    st.markdown(f"**{i_info['name']}** ({price_label})")
                    st.caption(i_info["desc"])

                with btn_col:
                    if already_owned:
                        # 현재 장착 중인 아이템 버튼 비활성화
                        st.button(
                            "장착 중",
                            key=f"rps_buy_item_{i_key}",
                            disabled=True,
                            use_container_width=True,
                        )
                    elif any_item_owned:
                        # 다른 아이템을 이미 1개 보유 중이라면 나머지 미보유 아이템 구매 버튼 모두 비활성화
                        st.button(
                            "구매 불가",
                            key=f"rps_buy_item_{i_key}",
                            disabled=True,
                            use_container_width=True,
                        )
                    else:
                        not_enough_pt = st.session_state["rps_points"] < final_cost
                        if st.button(
                            f"구매 ({final_cost:,} P)",
                            key=f"rps_buy_item_{i_key}",
                            disabled=not_enough_pt,
                            use_container_width=True,
                        ):
                            st.session_state["rps_points"] -= final_cost
                            st.session_state[state_key] = True

                            # [천리안] 구매 즉시 이번 판 컴퓨터가 내지 않을 패 1개 무작위 공개
                            if i_key == "clairvoyance":
                                excluded = random.choice(MOVES)
                                st.session_state["rps_clairvoyance_excluded"] = excluded
                                st.toast(
                                    f"🔮 천리안 발동! 이번 판 컴퓨터는 [{excluded}]를 내지 않습니다!",
                                    icon="🔮",
                                )
                            else:
                                st.toast(f"{i_info['name']} 장착 완료! 다음 1판에 적용됩니다.", icon="🎒")
                            st.rerun()
