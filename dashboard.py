import datetime
import altair as alt
import numpy as np
import pandas as pd
import streamlit as st
import data_manager as dm


def get_game_metadata():
    """
    대시보드에서 다루는 8종 표준 게임의 고유 키와 화면 표시용 한글 이름·아이콘·차트 마커 정보를 반환하는 함수입니다.

    매개변수:
        없음

    반환값:
        딕셔너리: 각 게임 키를 키로 하고, 아이콘·한글명·차트 색상·Altair 마커 모양을 값으로 가지는 사전
    """
    # 데이터 관리 모듈의 표준 게임 키 목록과 정확히 일치하도록 8종 게임의 메타 정보를 정의합니다.
    # 주사위 합 연속 맞추기(relay_math)는 요청에 따라 아이콘을 '➕'로, 차트 마커를 플러스 모양('cross')으로 지정합니다.
    return {
        "baseball": {
            "아이콘": "⚾",
            "이름": "숫자 야구 게임",
            "표시명": "⚾ 숫자 야구 게임",
            "짧은이름": "숫자야구",
            "색상": "#E63946",
            "마커": "circle",
        },
        "tictactoe": {
            "아이콘": "⭕",
            "이름": "틱택토",
            "표시명": "⭕ 틱택토",
            "짧은이름": "틱택토",
            "색상": "#457B9D",
            "마커": "square",
        },
        "minesweeper": {
            "아이콘": "💣",
            "이름": "지뢰찾기",
            "표시명": "💣 지뢰찾기",
            "짧은이름": "지뢰찾기",
            "색상": "#2A9D8F",
            "마커": "triangle-up",
        },
        "updown": {
            "아이콘": "🔢",
            "이름": "업 앤 다운",
            "표시명": "🔢 업 앤 다운",
            "짧은이름": "업앤다운",
            "색상": "#F4A261",
            "마커": "diamond",
        },
        "rps": {
            "아이콘": "✊",
            "이름": "가위바위보",
            "표시명": "✊ 가위바위보",
            "짧은이름": "가위바위보",
            "색상": "#9B5DE5",
            "마커": "triangle-down",
        },
        "relay_math": {
            "아이콘": "➕",
            "이름": "주사위 합 연속 맞추기",
            "표시명": "➕ 주사위 합 연속 맞추기",
            "짧은이름": "주사위합",
            "색상": "#00BBF9",
            "마커": "cross",
        },
        "oddeven": {
            "아이콘": "🎲",
            "이름": "홀짝 맞추기",
            "표시명": "🎲 홀짝 맞추기",
            "짧은이름": "홀짝맞추기",
            "색상": "#F15BB5",
            "마커": "triangle-right",
        },
        "coin": {
            "아이콘": "🪙",
            "이름": "동전 던지기",
            "표시명": "🪙 동전 던지기",
            "짧은이름": "동전던지기",
            "색상": "#FFB703",
            "마커": "triangle-left",
        },
        "yacht": {
            "아이콘": "🏆",
            "이름": "야추 다이스",
            "표시명": "🏆 야추 다이스",
            "짧은이름": "야추다이스",
            "색상": "#06D6A0",
            "마커": "wedge",
        },
        "tetris": {
            "아이콘": "🧱",
            "이름": "테트리스",
            "표시명": "🧱 테트리스",
            "짧은이름": "테트리스",
            "색상": "#3A86FF",
            "마커": "arrow",
        },
    }


def init_dashboard_session_state():
    """
    대시보드 전용 임시 세션 상태 변수를 초기화하는 함수입니다.

    매개변수:
        없음

    반환값:
        없음 (화면 상태 저장소에 'dash_' 접두사 변수를 안전하게 초기화합니다.)
    """
    # 메인 허브의 공용 상태와 충돌하지 않도록 대시보드 전용 상태는 'dash_' 접두사로 분리합니다.
    if "dash_last_synced" not in st.session_state:
        st.session_state.dash_last_synced = ""


def sync_latest_game_data():
    """
    데이터 관리 모듈을 통해 최신 JSON 기록 파일을 읽어와 세션 상태와 동기화하는 함수입니다.

    매개변수:
        없음

    반환값:
        딕셔너리: 파일에서 불러온 최신 플레이어 전적 및 로그 전체 데이터
    """
    # 파일 저장소에서 가장 최신 상태의 게임 전적 데이터를 불러옵니다.
    최신_데이터 = dm.load_data()

    # 다른 게임 화면과 데이터가 어긋나지 않도록 공용 세션 상태에도 최신 데이터를 동기화합니다.
    st.session_state.game_data = 최신_데이터

    # 마지막으로 데이터를 불러온 시각을 기록해 사용자가 새로고침 여부를 확인할 수 있게 합니다.
    st.session_state.dash_last_synced = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return 최신_데이터


def format_best_score(best_score):
    """
    최고 기록 수치(정수, 실수, 또는 없음)를 화면에 보기 좋은 문자열로 변환하는 함수입니다.

    매개변수:
        best_score (정수, 실수 또는 없음): 저장된 최고 기록 값

    반환값:
        문자열: 값이 없으면 '기록 없음', 정수형이면 정수 표기, 소수점이 있으면 소수 둘째 자리 표기 문자열
    """
    # 최고 기록이 0인 경우는 유효한 점수이므로, 반드시 'None' 여부로만 미기록 상태를 판별합니다.
    if best_score is None:
        return "기록 없음"

    # 실수형으로 저장되어 있더라도 소수점 이하가 0이라면 깔끔하게 정수로 변환해 보여줍니다.
    if isinstance(best_score, (int, float)):
        실수_값 = float(best_score)
        if 실수_값.is_integer():
            return f"{int(실수_값)}"
        return f"{실수_값:.2f}"

    return str(best_score)


def build_summary_records(summary_data, game_metadata):
    """
    원본 요약 딕셔너리를 순회하여 8종 게임별 통계 레코드 리스트로 정제하는 함수입니다.

    매개변수:
        summary_data (딕셔너리): JSON 파일의 'summary' 항목에 해당하는 게임별 기록 사전
        game_metadata (딕셔너리): 8종 표준 게임의 이름, 아이콘, 색상 및 마커 정보 사전

    반환값:
        리스트: 각 게임의 시도 횟수, 승리 횟수, 패배 횟수, 승률, 최고 기록, 차트 스타일이 정리된 딕셔너리 목록
    """
    # 데이터 관리 모듈에 표준 키 목록이 정의되어 있으면 그 순서를 따르고, 없으면 메타 정보 순서를 사용합니다.
    표준_키_목록 = getattr(dm, "GAME_KEYS", list(game_metadata.keys()))
    정제된_목록 = []

    for 게임_키 in 표준_키_목록:
        # 메타 정보 사전에 등록된 8종 표준 게임에 대해서만 통계를 추출합니다.
        if 게임_키 not in game_metadata:
            continue

        메타 = game_metadata[게임_키]
        게임_전적 = summary_data.get(게임_키, {})

        # 누락된 하위 키가 있더라도 오류가 나지 않도록 기본값을 안전하게 부여합니다.
        시도_횟수 = int(게임_전적.get("played", 0) or 0)
        승리_횟수 = int(게임_전적.get("wins", 0) or 0)
        패배_횟수 = max(시도_횟수 - 승리_횟수, 0)
        최고_기록 = 게임_전적.get("best_score", None)

        # 시도 횟수가 1회 이상일 때만 승률을 백분율로 계산하고, 0회면 0.0%로 처리해 0 나눗셈을 막습니다.
        if 시도_횟수 > 0:
            승률 = (승리_횟수 / 시도_횟수) * 100.0
        else:
            승률 = 0.0

        정제된_목록.append(
            {
                "게임키": 게임_키,
                "아이콘": 메타["아이콘"],
                "게임명": 메타["이름"],
                "표시명": 메타["표시명"],
                "짧은이름": 메타["짧은이름"],
                "색상": 메타["색상"],
                "마커": 메타["마커"],
                "시도 횟수": 시도_횟수,
                "승리 횟수": 승리_횟수,
                "패배 횟수": 패배_횟수,
                "승률": round(승률, 1),
                "승률_라벨": f"{승률:.1f}%",
                "최고 기록_원본": 최고_기록,
                "최고 기록": format_best_score(최고_기록),
            }
        )

    return 정제된_목록


def render_header(player_name):
    """
    대시보드 상단 타이틀, 현재 플레이어 닉네임, 최신 기록 새로고침 버튼을 배치하는 함수입니다.

    매개변수:
        player_name (문자열): 기록 파일에 저장된 현재 플레이어의 닉네임

    반환값:
        없음 (상단 제목 영역과 새로고침 버튼 동작을 렌더링합니다.)
    """
    # 왼쪽에는 대시보드 제목과 플레이어 정보를, 오른쪽에는 새로고침 버튼을 배치하기 위해 열을 나눕니다.
    제목_열, 버튼_열 = st.columns([4, 1])

    with 제목_열:
        st.title("📊 통합 통계 대시보드")
        st.markdown(
            f"👤 현재 플레이어: **{player_name}**  |  "
            f"🕒 최근 동기화: `{st.session_state.dash_last_synced}`"
        )

    with 버튼_열:
        # 버튼이 제목과 세로 높이를 어느 정도 맞추도록 위쪽 여백을 조금 줍니다.
        st.write("")
        if st.button("🔄 최신 기록 새로고침", type="primary", use_container_width=True):
            # 버튼을 누르면 최신 JSON 데이터를 다시 불러온 뒤 화면 전체를 즉시 갱신합니다.
            sync_latest_game_data()
            st.rerun()


def render_game_cards_grid(summary_records):
    """
    8종 게임 각각의 성적을 4열 x 2행 그리드 형태의 독립된 카드 컨테이너로 출력하는 함수입니다.

    매개변수:
        summary_records (리스트): 8종 게임의 정제된 통계 딕셔너리 목록

    반환값:
        없음 (게임마다 1개의 테두리 컨테이너를 생성하여 시도 횟수, 승리 횟수, 승률, 최고 기록, 진행률 바를 표시합니다.)
    """
    st.subheader("🎮 10종 게임별 상세 성적 카드")

    # 8개 게임을 4개씩 2행으로 나누어 배치하기 위해 인덱스 0과 4를 기준으로 반복합니다.
    for 행_시작_인덱스 in range(0, len(summary_records), 4):
        행_데이터 = summary_records[행_시작_인덱스 : 행_시작_인덱스 + 4]
        카드_열_목록 = st.columns(4)

        # 한 행의 4개 열을 순회하면서 각 게임을 독립된 테두리 컨테이너 안에 그려 넣습니다.
        for 열_인덱스, 게임_정보 in enumerate(행_데이터):
            with 카드_열_목록[열_인덱스]:
                with st.container(border=True):
                    # 게임 아이콘과 한글 이름을 카드 최상단에 표시합니다.
                    st.markdown(f"#### {게임_정보['표시명']}")

                    # 시도 횟수, 승리 횟수 및 승률, 최고 기록을 읽기 쉽게 정리해 출력합니다.
                    st.write(f"**시도 횟수:** {게임_정보['시도 횟수']}회")
                    st.write(
                        f"**승리 / 승률:** {게임_정보['승리 횟수']}승 "
                        f"(`{게임_정보['승률']:.1f}%`)"
                    )
                    st.write(f"**최고 기록:** {게임_정보['최고 기록']}")

                    # 진행률 바는 0.0 이상 1.0 이하의 실수만 허용하므로 부동소수점 오차를 안전하게 제한합니다.
                    진행률_값 = min(max(게임_정보["승률"] / 100.0, 0.0), 1.0)
                    st.progress(진행률_값)


def get_chart_text_color():
    """
    현재 Streamlit 화면 테마(라이트/다크 모드)를 감지해 막대 위 숫자 라벨 색상을 반환하는 함수입니다.
    Altair의 mark_text 기본 색상이 검은색(#000000)으로 고정되어 다크 모드에서 어둡게 묻히는 문제를 방지합니다.

    매개변수:
        없음

    반환값:
        문자열: 다크 모드일 때 밝은 흰색 계열('#F8FAFC'), 라이트 모드일 때 진한 남회색('#1E293B') 색상 코드
    """
    현재_테마 = getattr(st.context, "theme", None)
    테마_종류 = getattr(현재_테마, "type", None) if 현재_테마 is not None else None
    if 테마_종류 is None:
        테마_종류 = st.get_option("theme.base")
    if 테마_종류 == "dark":
        return "#F8FAFC"
    return "#1E293B"


def render_bar_charts(summary_records):
    """
    8종 게임 각각의 시도 횟수와 승률을 Altair 인터랙티브 막대 차트(2열 카드)로 그리는 함수입니다.
    Streamlit 기본 테마(theme='streamlit')와 현재 테마 감지 색상을 함께 사용해 다크 모드 가독성을 보장합니다.

    매개변수:
        summary_records (리스트): 8종 게임의 정제된 통계 딕셔너리 목록

    반환값:
        없음 (왼쪽 카드에 시도 횟수 차트, 오른쪽 카드에 승률 차트를 출력합니다.)
    """
    차트_데이터프레임 = pd.DataFrame(summary_records)
    게임_순서 = [항목["짧은이름"] for 항목 in summary_records]
    라벨_색상 = get_chart_text_color()

    # 마우스를 올렸을 때 표시할 공통 인터랙티브 툴팁(상세 정보 말풍선) 정의
    공통_툴팁 = [
        alt.Tooltip("표시명:N", title="게임"),
        alt.Tooltip("시도 횟수:Q", title="시도 횟수"),
        alt.Tooltip("승리 횟수:Q", title="승리 횟수"),
        alt.Tooltip("패배 횟수:Q", title="패배 횟수"),
        alt.Tooltip("승률:Q", title="승률(%)", format=".1f"),
        alt.Tooltip("최고 기록:N", title="최고 기록"),
    ]

    왼쪽_열, 오른쪽_열 = st.columns(2)

    # 왼쪽 카드: 게임별 총 시도 횟수 막대 차트
    with 왼쪽_열:
        with st.container(border=True):
            st.markdown("##### 🎯 게임별 시도 횟수")
            최대_시도 = max([항목["시도 횟수"] for 항목 in summary_records], default=0)
            시도_상한 = max(5, int(최대_시도 * 1.2) + 1)

            시도_막대 = (
                alt.Chart(차트_데이터프레임)
                .mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6, color="#4C78A8")
                .encode(
                    x=alt.X(
                        "짧은이름:N",
                        sort=게임_순서,
                        title=None,
                        axis=alt.Axis(labelAngle=-25),
                    ),
                    y=alt.Y(
                        "시도 횟수:Q",
                        title="시도 횟수 (회)",
                        scale=alt.Scale(domain=[0, 시도_상한]),
                        axis=alt.Axis(tickMinStep=1),
                    ),
                    tooltip=공통_툴팁,
                )
            )
            # 막대 위쪽에 정확한 횟수 숫자를 현재 테마(라이트/다크)에 맞는 대비 색상으로 선명하게 표시
            시도_텍스트 = (
                alt.Chart(차트_데이터프레임)
                .mark_text(dy=-9, fontSize=12, fontWeight="bold", color=라벨_색상)
                .encode(
                    x=alt.X("짧은이름:N", sort=게임_순서),
                    y=alt.Y("시도 횟수:Q"),
                    text=alt.Text("시도 횟수:Q", format="d"),
                )
            )
            시도_차트 = (시도_막대 + 시도_텍스트).properties(height=310).configure_view(stroke=None)
            st.altair_chart(시도_차트, use_container_width=True, theme="streamlit")

    # 오른쪽 카드: 게임별 승률(%) 막대 차트
    with 오른쪽_열:
        with st.container(border=True):
            st.markdown("##### 🏆 게임별 승률 (%)")
            승률_막대 = (
                alt.Chart(차트_데이터프레임)
                .mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6, color="#54A24B")
                .encode(
                    x=alt.X(
                        "짧은이름:N",
                        sort=게임_순서,
                        title=None,
                        axis=alt.Axis(labelAngle=-25),
                    ),
                    y=alt.Y(
                        "승률:Q",
                        title="승률 (%)",
                        scale=alt.Scale(domain=[0, 112]),
                    ),
                    tooltip=공통_툴팁,
                )
            )
            승률_텍스트 = (
                alt.Chart(차트_데이터프레임)
                .mark_text(dy=-9, fontSize=12, fontWeight="bold", color=라벨_색상)
                .encode(
                    x=alt.X("짧은이름:N", sort=게임_순서),
                    y=alt.Y("승률:Q"),
                    text=alt.Text("승률_라벨:N"),
                )
            )
            승률_차트 = (승률_막대 + 승률_텍스트).properties(height=310).configure_view(stroke=None)
            st.altair_chart(승률_차트, use_container_width=True, theme="streamlit")


def render_combined_scatter_line_chart(summary_records):
    """
    8종 게임의 시도 횟수(가로축)와 승률(세로축)을 Altair 인터랙티브 선·점 통합 차트로 그리는 함수입니다.

    매개변수:
        summary_records (리스트): 8종 게임의 정제된 통계 딕셔너리 목록

    반환값:
        없음 (테두리 카드 안에 게임별 고유 색상·마커 점과 시도 횟수 순 추세 연결선, 오른쪽 범례를 출력합니다.)
    """
    # 1. 시도 횟수가 적은 게임부터 많은 게임 순으로 정렬해 선이 엉키지 않게 연결 순서를 부여합니다.
    정렬된_목록 = sorted(
        summary_records,
        key=lambda 항목: (항목["시도 횟수"], 항목["승률"]),
    )
    선_데이터_목록 = [
        {**항목, "연결순서": 순서} for 순서, 항목 in enumerate(정렬된_목록)
    ]
    선_데이터프레임 = pd.DataFrame(선_데이터_목록)
    점_데이터프레임 = pd.DataFrame(summary_records)

    # 8종 게임의 이름·색상·마커 매핑 리스트 준비
    게임명_목록 = [항목["게임명"] for 항목 in summary_records]
    색상_목록 = [항목["색상"] for 항목 in summary_records]
    마커_목록 = [항목["마커"] for 항목 in summary_records]

    # 초기 상태(시도 횟수 0)에서도 점이 축 경계에 잘리지 않도록 가로축 여유 범위 계산
    최대_시도 = max([항목["시도 횟수"] for 항목 in summary_records], default=0)
    if 최대_시도 == 0:
        가로축_범위 = [-0.5, 5.0]
    else:
        여유_폭 = max(0.5, 최대_시도 * 0.12)
        가로축_범위 = [-여유_폭, 최대_시도 + 여유_폭]

    with st.container(border=True):
        st.markdown("##### 🔗 시도 횟수 × 승률 통합 그래프 (게임별 점 및 추세선)")
        st.caption("💡 각 점에 마우스를 올리면 게임별 상세 전적과 최고 기록을 바로 확인할 수 있습니다.")

        # 2. 아래쪽 레이어: 시도 횟수 순 점선 추세 연결선
        추세선_차트 = (
            alt.Chart(선_데이터프레임)
            .mark_line(strokeDash=[6, 4], color="#8D99AE", strokeWidth=2, opacity=0.75)
            .encode(
                x=alt.X(
                    "시도 횟수:Q",
                    title="시도 횟수 (회)",
                    scale=alt.Scale(domain=가로축_범위),
                    axis=alt.Axis(tickMinStep=1),
                ),
                y=alt.Y(
                    "승률:Q",
                    title="승률 (%)",
                    scale=alt.Scale(domain=[-6, 108]),
                ),
                order="연결순서:Q",
            )
        )

        # 3. 위쪽 레이어: 8종 게임별 고유 색상과 마커를 가진 산점도 + 오른쪽 범례
        게임_점_차트 = (
            alt.Chart(점_데이터프레임)
            .mark_point(filled=True, size=220, opacity=0.95)
            .encode(
                x=alt.X("시도 횟수:Q", scale=alt.Scale(domain=가로축_범위)),
                y=alt.Y("승률:Q", scale=alt.Scale(domain=[-6, 108])),
                color=alt.Color(
                    "게임명:N",
                    scale=alt.Scale(domain=게임명_목록, range=색상_목록),
                    legend=alt.Legend(title="게임 목록", orient="right"),
                ),
                shape=alt.Shape(
                    "게임명:N",
                    scale=alt.Scale(domain=게임명_목록, range=마커_목록),
                    legend=alt.Legend(title="게임 목록", orient="right"),
                ),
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

        통합_차트 = (추세선_차트 + 게임_점_차트).properties(height=360).configure_view(stroke=None)
        st.altair_chart(통합_차트, use_container_width=True, theme="streamlit")


def render_overall_summary_section(summary_records, logs_data, game_metadata):
    """
    화면 최하단에 8종 게임 통합 넘파이 핵심 지표, 판다스 비교표, 막대·점선 그래프, 최근 플레이 로그를 출력하는 함수입니다.

    매개변수:
        summary_records (리스트): 8종 게임의 정제된 통계 딕셔너리 목록
        logs_data (리스트): 개별 플레이 기록 로그 리스트
        game_metadata (딕셔너리): 8종 표준 게임의 이름 및 아이콘 정보 사전

    반환값:
        없음 (종합 지표, 비교 요약표, 막대 그래프, 점·선 그래프, 최근 로그 표를 순서대로 렌더링합니다.)
    """
    st.subheader("🏆 전체 게임 종합 통계 요약")

    # 1. 넘파이(numpy)를 활용하여 8종 게임 전체 데이터를 통합 계산합니다.
    시도_배열 = np.array([항목["시도 횟수"] for 항목 in summary_records], dtype=int)
    승리_배열 = np.array([항목["승리 횟수"] for 항목 in summary_records], dtype=int)
    승률_배열 = np.array([항목["승률"] for 항목 in summary_records], dtype=float)

    전체_시도_합계 = int(np.sum(시도_배열))
    전체_승리_합계 = int(np.sum(승리_배열))

    # 전체 평균 승률은 전체 시도 대비 전체 승리의 비율로 계산하며, 아직 플레이가 없으면 0.0%로 둡니다.
    if 전체_시도_합계 > 0:
        전체_평균_승률 = (전체_승리_합계 / 전체_시도_합계) * 100.0

        # 최다 시도 게임은 시도 횟수 배열에서 가장 큰 값의 위치 인덱스를 찾아 이름을 가져옵니다.
        최다_시도_인덱스 = int(np.argmax(시도_배열))
        인기_게임_이름 = summary_records[최다_시도_인덱스]["표시명"]
        인기_게임_횟수 = int(시도_배열[최다_시도_인덱스])

        # 최고 승률 게임은 최소 1회 이상 플레이한 게임 중에서 승률이 가장 높은 게임을 찾습니다.
        플레이한_승률_배열 = np.where(시도_배열 > 0, 승률_배열, -1.0)
        최고_승률_인덱스 = int(np.argmax(플레이한_승률_배열))
        최고_승률_게임_이름 = summary_records[최고_승률_인덱스]["표시명"]
        최고_승률_수치 = float(승률_배열[최고_승률_인덱스])

        인기_및_승률_표시 = 인기_게임_이름
        인기_및_승률_보조 = (
            f"최다 {인기_게임_횟수}회 | 최고 승률: {최고_승률_게임_이름} ({최고_승률_수치:.1f}%)"
        )
    else:
        전체_평균_승률 = 0.0
        인기_및_승률_표시 = "플레이 기록 없음"
        인기_및_승률_보조 = "게임을 1회 이상 플레이하면 집계됩니다"

    # 4개의 핵심 지표를 가로 열에 배치해 전체 현황을 한눈에 파악할 수 있게 합니다.
    지표_열1, 지표_열2, 지표_열3, 지표_열4 = st.columns(4)
    with 지표_열1:
        st.metric(
            label="🎯 전체 총 시도 횟수",
            value=f"{전체_시도_합계}회",
        )
    with 지표_열2:
        st.metric(
            label="🏅 전체 총 승리 횟수",
            value=f"{전체_승리_합계}회",
        )
    with 지표_열3:
        st.metric(
            label="📈 전체 평균 승률",
            value=f"{전체_평균_승률:.1f}%",
        )
    with 지표_열4:
        st.metric(
            label="👑 최다 시도 / 최고 승률 게임",
            value=인기_및_승률_표시,
            delta=인기_및_승률_보조,
            delta_color="off",
        )

    st.write("")

    # 2. 판다스(pandas) 데이터프레임을 이용해 8종 게임 비교 요약표를 생성합니다.
    비교_데이터 = []
    for 항목 in summary_records:
        비교_데이터.append(
            {
                "게임명": 항목["표시명"],
                "시도 횟수": 항목["시도 횟수"],
                "승리 횟수": 항목["승리 횟수"],
                "패배 횟수": 항목["패배 횟수"],
                "승률(%)": round(항목["승률"], 1),
                "최고 기록": 항목["최고 기록"],
            }
        )
    비교_데이터프레임 = pd.DataFrame(비교_데이터)

    st.markdown("#### 📋 10종 게임 비교 요약표")
    st.dataframe(
        비교_데이터프레임,
        use_container_width=True,
        hide_index=True,
    )

    # 3. 통합 그래프 영역: 위쪽에는 2열 막대 차트 카드, 아래쪽에는 시도×승률 점·선 통합 차트 카드를 배치합니다.
    st.markdown("#### 📈 게임별 시도 횟수 × 승률 통합 그래프")
    render_bar_charts(summary_records)
    render_combined_scatter_line_chart(summary_records)

    # 4. 최근 플레이 로그 10건을 최신순으로 정렬해 표로 보여줍니다.
    st.markdown("#### 🕒 최근 플레이 로그 (최신 10건)")
    if not logs_data:
        st.info("아직 저장된 플레이 로그가 없습니다. 미니 게임을 플레이하면 최근 기록 10건이 이곳에 표시됩니다.")
    else:
        # 로그가 저장된 순서와 타임스탬프를 함께 기준으로 삼아 가장 최근 기록이 맨 앞에 오도록 역순 정렬합니다.
        인덱스_포함_로그 = list(enumerate(logs_data))
        정렬된_로그 = sorted(
            인덱스_포함_로그,
            key=lambda 항목: (str(항목[1].get("timestamp", "")), 항목[0]),
            reverse=True,
        )
        최근_10건 = [항목[1] for 항목 in 정렬된_로그[:10]]

        로그_표_목록 = []
        for 로그 in 최근_10건:
            원본_게임키 = 로그.get("game", "")
            게임_표시명 = game_metadata.get(원본_게임키, {}).get("표시명", 원본_게임키)
            원본_결과 = 로그.get("result", "")
            결과_표시 = "🏆 승리" if 원본_결과 == "WIN" else "❌ 패배"
            점수_표시 = format_best_score(로그.get("score", None))

            로그_표_목록.append(
                {
                    "플레이 시각": 로그.get("timestamp", "-"),
                    "플레이어": 로그.get("player", "-"),
                    "게임": 게임_표시명,
                    "결과": 결과_표시,
                    "점수/기록": 점수_표시,
                }
            )

        로그_데이터프레임 = pd.DataFrame(로그_표_목록)
        st.dataframe(
            로그_데이터프레임,
            use_container_width=True,
            hide_index=True,
        )


def run():
    """
    메인 허브가 동적으로 호출하는 통합 통계 대시보드 모듈의 유일한 진입점 함수입니다.

    매개변수:
        없음

    반환값:
        없음 (최신 데이터를 불러와 상단 헤더, 중단 8종 게임 카드, 최하단 종합 통계 순으로 출력합니다.)
    """
    # 1. 대시보드 전용 임시 세션 상태 변수를 초기화합니다.
    init_dashboard_session_state()

    # 2. 대시보드 화면이 열릴 때마다 파일에서 최신 전적 데이터를 불러와 공용 세션 상태와 동기화합니다.
    최신_데이터 = sync_latest_game_data()

    # 3. 8종 표준 게임의 메타 정보와 저장된 데이터를 결합해 통계 계산에 쓸 기본 자료를 만듭니다.
    게임_메타_정보 = get_game_metadata()
    플레이어_닉네임 = 최신_데이터.get("player_name", "플레이어")
    요약_원본 = 최신_데이터.get("summary", {})
    로그_원본 = 최신_데이터.get("logs", [])
    정제된_요약_목록 = build_summary_records(요약_원본, 게임_메타_정보)

    # 4. 상단 영역: 대시보드 제목, 플레이어 닉네임, 새로고침 버튼을 출력합니다.
    render_header(플레이어_닉네임)
    st.divider()

    # 5. 중단 영역: 8종 게임을 각각 독립된 테두리 컨테이너로 구성해 4열 x 2행 그리드로 배치합니다.
    render_game_cards_grid(정제된_요약_목록)

    # 6. 최하단 영역: 구분선 아래에 8종 게임 전체 종합 통계, 비교표, Altair 인터랙티브 차트, 최근 로그를 배치합니다.
    st.divider()
    render_overall_summary_section(정제된_요약_목록, 로그_원본, 게임_메타_정보)
