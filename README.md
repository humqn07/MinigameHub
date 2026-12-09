# 🎮 Mini-Game Hub (파이썬 미니게임 아케이드 허브)

> **AX Programming 2 기말 프로젝트**  
> Python과 Streamlit을 기반으로 다양한 아케이드·퍼즐·심리·암산 미니게임을 한곳에서 즐기고, 모든 플레이 기록을 실시간 JSON 저장 및 인터랙티브 데이터 대시보드로 분석하는 **통합 미니게임 웹 플랫폼**입니다.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-Web_App-FF4B4B?logo=streamlit&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-Statistics-013243?logo=numpy&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-DataFrame-150458?logo=pandas&logoColor=white)
![Altair](https://img.shields.io/badge/Altair-Interactive_Chart-1F77B4)

---

## 📌 1. 프로그램 개요 (Overview)

**Mini-Game Hub**는 여러 개의 독립된 파이썬 미니게임을 하나의 웹 로비에서 선택·플레이하고, 누적된 전적 데이터를 시각적으로 분석할 수 있도록 설계된 모듈형 아케이드 허브입니다.

### ✨ 핵심 설계 특징
- **단일 페이지 아케이드 경험 (SPA 라우팅)**: `st.session_state` 상태 관리만으로 메인 로비, 개별 게임 화면, 통합 통계 대시보드 간 즉시 전환을 지원합니다.
- **플러그인형 동적 모듈 로딩 (`importlib`)**: 모든 하위 모듈이 단일 진입점 `def run():` 규약을 따르며, `main.py`가 런타임에 모듈 구현 여부를 자동 검사합니다. 개발 중이거나 비어 있는 파일이 있어도 시스템 중단 없이 안내 화면(`render_placeholder`)으로 안전하게 대체됩니다.
- **무충돌 세션 네임스페이스 분리**: 클래스(`class`) 없이 직관적인 함수형 구조로 통일하고, 각 모듈에 고유 세션 접두사(`bb_`, `ttt_`, `ms_`, `ud_`, `rps_`, `dice_`, `oddeven_`, `coin_`, `yt_`, `dash_`)를 부여해 상태 간섭을 방지했습니다.
- **자동 영구 전적 저장 (`game_records.json`)**: 별도의 외부 DB 설치 없이 플레이어 닉네임, 게임별 승패 요약, 게임 특성에 맞춘 양방향 최고 기록(최소 시도 횟수 / 최대 연승), 시간순 상세 로그를 UTF-8 JSON 파일에 즉시 동기화합니다.
- **데이터 사이언스 통합 대시보드**: `NumPy` 벡터 연산, `Pandas` 비교 요약표, 라이트/다크 테마에 자동 반응하는 `Altair` 인터랙티브 차트로 플레이 성향을 한눈에 분석합니다.

---

## 🔄 2. 전체 프로그램 플로우차트 (Program Flowchart)

### 2.1 전체 실행 및 사용자 흐름도
프로그램 구동부터 로비 탐색, 동적 게임 실행, 전적 자동 기록, 대시보드 시각화까지의 전체 동작 흐름입니다.

```mermaid
flowchart TD
    Start(["🚀 프로그램 실행 (streamlit run main.py)"]) --> Init["⚙️ 세션 및 데이터 초기화 (init_session_state)"]
    Init --> CheckJSON{"game_records.json 존재 여부"}
    CheckJSON -- "없음" --> CreateJSON["📄 기본 스키마 자동 생성 및 저장 (get_default_data)"]
    CheckJSON -- "있음" --> LoadJSON["📂 기존 전적 및 로그 로드 (dm.load_data)"]
    CreateJSON --> Sidebar
    LoadJSON --> Sidebar

    Sidebar["🧭 공통 사이드바 렌더링 (닉네임 실시간 동기화 · 종합 승률 요약 · 빠른 이동)"] --> Route{"현재 메뉴 상태 (current_menu)"}

    %% 메인 로비 분기
    Route -- "🏠 메인 로비" --> Home["🎴 게임 카드 그리드 렌더링 (4열 카드 + 전적/최고 기록 표시)"]
    Home --> RecentLogs["🕒 최근 플레이 기록 5판 미니 피드 출력"]
    RecentLogs --> UserSelect{"사용자 메뉴 선택"}

    %% 게임 화면 분기
    Route -- "🎮 미니게임 선택" --> CheckMod{"모듈 및 run() 구현 확인 (is_module_ready)"}
    CheckMod -- "미구현 / 오류" --> Placeholder["🚧 임시 안내 화면 출력 (render_placeholder)"]
    CheckMod -- "정상 구현" --> GameInit["🎲 개별 게임 전용 세션 초기화 (접두사 분리)"]
    GameInit --> GameLoop["🕹️ 사용자 입력 처리 및 라운드 진행"]
    GameLoop --> IsOver{"게임 종료 판정"}
    IsOver -- "진행 중" --> GameLoop
    IsOver -- "종료 (승/패 확정)" --> Record["💾 전적 기록 호출 (dm.record_game_result)"]
    Record --> UpdateBest["🏆 누적 승패 반영 + 양방향 최고 기록 갱신 + 타임스탬프 로그 추가"]
    UpdateBest --> SyncJSON[("💽 game_records.json 및 세션 동시 저장")]
    SyncJSON --> PostGame{"다음 행동 선택"}
    PostGame -- "다시 하기" --> GameInit
    PostGame -- "⬅️ 메인 로비로 돌아가기" --> NavLobby["화면 상태 변경 및 st.rerun()"]

    %% 대시보드 분기
    Route -- "📊 통합 통계 대시보드" --> SyncDash["🔄 최신 JSON 전적 동기화 (sync_latest_game_data)"]
    SyncDash --> DashCards["📋 10종 게임별 성적 카드 그리드 및 승률 진행 바"]
    DashCards --> DashKPI["🧮 NumPy 통합 KPI 계산 및 Pandas 비교 요약표"]
    DashKPI --> DashCharts["📈 Altair 인터랙티브 차트 (시도/승률 막대 · 추세 통합 산점도) 및 최근 10건 로그"]
    DashCharts --> BackBtn{"⬅️ 메인 로비로 돌아가기"}

    %% 루프 복귀
    UserSelect --> Nav["navigate_to() 및 st.rerun()"]
    Placeholder --> BackBtn
    BackBtn --> NavLobby
    NavLobby --> Route
    Nav --> Route
```

### 2.2 모듈 간 아키텍처 및 데이터 흐름도
라우터(`main.py`), 데이터 계층(`data_manager.py`), 개별 게임 모듈, 통계 대시보드 간의 결합 구조입니다.

```mermaid
flowchart LR
    subgraph Core["코어 및 데이터 계층"]
        M["main.py (메인 로비 · 동적 라우터)"]
        DM["data_manager.py (JSON 입출력 전담)"]
        JSON[("game_records.json")]
    end

    subgraph Games["미니게임 모듈 계층 (단일 진입점 run)"]
        G11["정식 11종 게임 모듈 (baseball · tictactoe · minesweeper · updown · rps · relay_math · oddeven · coin · yacht · sudoku · tetris)"]
    end

    subgraph Analytics["통계 시각화 계층"]
        DB["dashboard.py (NumPy · Pandas · Altair)"]
    end

    M -->|"importlib 동적 로드 · run()"| G11
    M -->|"importlib 동적 로드 · run()"| DB
    M -->|"load_data / update_player_name"| DM
    G11 -->|"record_game_result()"| DM
    DB -->|"load_data() 읽기 전용"| DM
    DM -->|"UTF-8 자동 저장 (Write)"| JSON
    JSON -->|"전적 · 로그 로드 (Read)"| DM
```

---

## 📊 3. 현재 개발 현황 (Development Status)

> **기준일:** 2026년 12월  
> **요약:** 코어 시스템, **정식 11종 미니게임(야추 다이스·스도쿠·테트리스 포함)**, **통합 통계 대시보드**까지 **전체 14개 모듈 구현 및 `AppTest` 통합 검증 완료(100%)** 상태입니다.

### 3.1 모듈별 상세 진행 현황

| 구분 | 모듈 파일명 | 화면명 / 게임 키 | 세션 접두사 | 최고 기록 갱신 기준 | 상태 | 주요 구현 내용 |
| :---: | :--- | :--- | :---: | :--- | :---: | :--- |
| **코어** | `main.py` | 메인 허브 로비 | `game_data`, `current_menu` | - | ✅ **완료** | 동적 모듈 바인딩, 4열 게임 카드 그리드(11종), 최근 5판 로그 피드 |
| **코어** | `data_manager.py` | 공용 데이터 매니저 | `game_data` | 양방향 지원 | ✅ **완료** | `game_records.json` 자동 생성·누락 키 마이그레이션(11종)·닉네임/전적 동기화 |
| **통계** | `dashboard.py` | 통합 통계 대시보드 | `dash_` | 읽기 전용 | ✅ **완료** | 11종 성적 카드, NumPy KPI, Pandas 비교표, Altair 차트(다크모드 라벨 대비) |
| **게임 1** | `game_baseball.py` | ⚾ 숫자 야구 (`baseball`) | `bb_` | 최소 시도 횟수 (`True`) | ✅ **완료** | 중복 없는 3자리 난수, 3단계 입력 검증, S/B/OUT 판정(9회 제한) |
| **게임 2** | `game_tictactoe.py` | ⭕ 틱택토 (`tictactoe`) | `ttt_` | 최소 착수 횟수 (`True`) | ✅ **완료** | 3×3 보드, 공격→수비→탐색 3단계 휴리스틱 AI, 착수 딜레이 연출 |
| **게임 3** | `game_minesweeper.py` | 💣 지뢰찾기 (`minesweeper`) | `ms_` | 승패 기록 (`score=None`) | ✅ **완료** | 초/중/고급(지뢰 5/11/19개), 첫 수 안전 보장, BFS 개방, 코드 열기, 안개(`❓`)·힌트 |
| **게임 4** | `game_updown.py` | 🔢 업 앤 다운 (`updown`) | `ud_` | 최소 시도 횟수 (`True`) | ✅ **완료** | 0~1000 커스텀 범위, 이진 탐색 기반 유동 기회 산출, 4단계 온도 힌트 |
| **게임 5** | `game_rps.py` | ✊ 가위바위보 (`rps`) | `rps_` | 최고 연승 (`False`) | ✅ **완료** | 포인트·패시브 확률 강화·상점 아이템 시스템, 연승 기록 저장 |
| **게임 6** | `game_relay_math.py` | ➕ 주사위 합 연속 맞추기 (`relay_math`) | `dice_` | 최고 연속 정답 (`False`) | ✅ **완료** | 다면체 주사위(D6~D20, 2~4개) 설정, 실시간 타임어택, 풀이 시간 분석 |
| **게임 7** | `game_oddeven.py` | 🎲 홀짝 맞추기 (`oddeven`) | `oddeven_` | 최고 연승 (`False`) | ✅ **완료** | '운 모드'(6면체 2개) & '머리 모드'(제한시간 다면체 암산) 듀얼 모드 |
| **게임 8** | `game_coin.py` | 🪙 동전 던지기 (`coin`) | `coin_` | 최고 연승 (`False`) | ✅ **완료** | 앞/뒤 독립 시행 예측, 연승 추적, NumPy 출현 비율 및 세션 기록표 |
| **게임 9** | `game_yacht.py` | 🏆 야추 다이스 (`yacht`) | `yt_` | 최고 총점 (`False`, 150점↑ 승리) | ✅ **완료** | 12종 족보 점수 판정, 상단 63점(+35점) 보너스, 주사위 이미지·고대비 시인성 UI |
| **게임 10** | `game_sudoku.py` | 🧩 스도쿠 (`sudoku`) | `sud_` | 최단 클리어 시간 (`True`) | ✅ **완료** | 비트마스크 백트래킹 퍼즐 생성, 5단계 난이도 사무라이(최대 15×15) & 릴레이 모드 |
| **게임 11** | `game_tetris.py` | 🧱 테트리스 (`tetris`) | `tet_` | 최고 점수 (`False`, 1000점↑ 승리) | ✅ **완료** | 순수 Python + NumPy 보드, `@st.fragment` 자동 낙하, 단축키 버튼, 7-Bag·Wall Kick·고스트·홀드 |

### 3.2 개발 마일스톤 (Completed Milestones)
- [x] 코어 라우터(`main.py`) 및 JSON 영구 저장·자동 마이그레이션 모듈(`data_manager.py`) 구축
- [x] 미니게임 10종(야추 다이스·스도쿠 포함) 및 통합 통계 대시보드(`dashboard.py`) 정식 연동 완료
- [x] **테트리스(`game_tetris.py`) 본 구현 완료**: 순수 Python + NumPy RGB 보드, `@st.fragment` 자동 중력 낙하, 키보드 단축키 버튼(`st.button(shortcut=...)`), 7-Bag·Wall Kick·고스트 피스·홀드, 1,000점 승리 기준 자동 JSON 저장 및 `AppTest` 검증 완료

---

## 🕹️ 4. 수록 게임 및 주요 기능 소개

### 🎯 추리 · 퍼즐 · 전략 카테고리
1. **⚾ 숫자 야구 게임 (`game_baseball.py`)**
   - 1~9 사이의 중복 없는 3자리 비밀 숫자를 9번의 기회 안에 추리합니다.
   - 숫자와 자리가 모두 같으면 **Strike**, 숫자만 포함되면 **Ball**, 모두 틀리면 **OUT** 판정을 제공합니다.
2. **⭕ 틱택토 (`game_tictactoe.py`)**
   - 3×3 격자에서 플레이어(`🔵`)와 AI(`❌`)가 번갈아 착수하는 3목 대결입니다.
   - 즉시 승리 수 탐색(공격)과 플레이어 위협 차단(수비)을 우선 수행하는 휴리스틱 AI가 적용되어 있습니다.
3. **💣 지뢰찾기 (`game_minesweeper.py`)**
   - **난이도**: 초급(8×8, 지뢰 5개) · 중급(11×11, 지뢰 11개) · 고급(14×14, 지뢰 19개).
   - 첫 클릭 시 안전 구역을 보장하며, 후보 보드 12개 중 공짜 빈칸 개방이 가장 적은 촘촘한 보드를 자동 선별합니다.
   - 주변 깃발 수가 일치할 때 숫자를 눌러 한 번에 여는 **코드 열기(Chording)**, 고급 전용 **안개(`❓`) 기믹**, 판당 1회 **돌파 힌트**를 지원합니다.
4. **🔢 업 앤 다운 (`game_updown.py`)**
   - 슬라이더로 `0 ~ 1000` 내 원하는 숫자 범위를 직접 지정할 수 있으며, 구간 폭($N$)에 맞춰 $\lfloor \log_2(N) \rfloor + 1$ 공식으로 합리적인 제한 기회가 자동 부여됩니다.
   - 오차 비율에 따라 `🔥 초근접` ~ `🧊 아주 멈` 4단계 거리 온도 힌트와 유효 탐색 구간 자동 축소를 지원합니다.

### ⚡ 순발력 · 심리 · 확률 카테고리
5. **✊ 가위바위보 (`game_rps.py`)**
   - AI와의 연속 대결을 통해 최고 연승 기록에 도전하며, 플레이 중 실시간 누적 승률 변화 추이를 라인 차트로 바로 확인할 수 있습니다.
6. **➕ 주사위 합 연속 맞추기 (`game_relay_math.py`)**
   - 주사위 개수(2~4개), 면 수(D6 · D8 · D12 · D20), 제한 시간을 설정하고 연속으로 주사위 눈의 총합을 암산해 맞히는 타임어택 게임입니다.
7. **🎲 홀짝 맞추기 (`game_oddeven.py`)**
   - 직관에 맡기는 **운으로 맞추기 모드**와, 제한 시간(5~10초) 안에 여러 다면체 주사위의 합이 홀수인지 짝수인지 암산하는 **머리로 맞추기 모드**를 모두 제공합니다.
8. **🪙 동전 던지기 (`game_coin.py`)**
   - 동전의 앞면/뒷면을 예측해 최다 연승에 도전하며, 세션 내 앞/뒷면 출현 비율과 승률을 실시간 집계합니다.
9. **🏆 야추 다이스 (`game_yacht.py`)**
   - 라운드당 최대 3번 주사위 5개를 굴리고 원하는 주사위를 고정(📌 KEEP)하며 상단 6종(`Aces~Sixes`, 63점 이상 시 `+35점` 보너스) 및 하단 특수 6종(`Choice`, `4 of a Kind`, `Full House`, `S. Straight`, `L. Straight`, `Yacht`) 점수판을 채우는 전략 주사위 게임입니다.
   - `150점` 이상 달성 시 승리로 기록되며, 고대비 주사위 보드·특수 족보 실시간 감지 배너·3단계 점수판(확정 배지/득점 강조 버튼/0점 버리기)을 제공합니다.
10. **🧩 스도쿠 (`game_sudoku.py`)**
    - 비트마스크 기반 백트래킹으로 생성한 5단계 난이도 퍼즐로, 다중 9×9 보드가 겹치는 **사무라이 스도쿠(최대 15×15)**와 연속 클리어 **스테이지 릴레이 모드**를 지원하며 최단 클리어 시간(초)을 기록합니다.
11. **🧱 테트리스 (`game_tetris.py`)**
    - HTML/JS 없이 100% 순수 Python + NumPy RGB 보드 이미지 + `@st.fragment` 자동 중력 낙하로 구현한 10×20 테트리스로, 7-Bag 공정 블록 생성, 행렬 90도 회전 및 Wall Kick, 고스트 피스·하드 드롭·홀드(`H`), 바닥 유예 이동, Back-to-Back 테트리스 및 콤보 가산점을 지원합니다.
    - 시작 레벨(Lv.1~10) 선택과 키보드 단축키(`← → ↑ ↓ Z Space H P`) 겸용 조작 버튼을 제공하며, `1,000점` 이상 달성 시 승리로 자동 기록됩니다.

### 📊 통합 통계 대시보드 (`dashboard.py`)
- **11종 게임 성적 카드**: 게임별 시도 횟수, 승리 수, 승률 프로그레스 바, 최고 기록을 4열 카드 그리드로 요약.
- **종합 핵심 지표(KPI) & 비교 요약표**: 총 플레이 수, 총 승리, 전체 평균 승률, 최다 플레이/최고 승률 게임 자동 도출.
- **Altair 인터랙티브 시각화**: 상세 툴팁이 포함된 게임별 시도 횟수·승률 막대 차트 및 `시도 횟수 × 승률` 추세 연결 산점도 제공.

---

## 📁 5. 프로젝트 디렉터리 구조 (Directory Structure)

```text
MinigameHub/
├── main.py                 # 메인 허브 진입점 (로비 UI, 동적 모듈 라우터, 최근 기록 피드)
├── data_manager.py         # 공용 데이터 계층 (game_records.json 입출력 및 최고 기록 갱신)
├── dashboard.py            # 통합 통계 대시보드 (NumPy · Pandas · Altair 시각화)
├── game_baseball.py        # [게임 1] 숫자 야구 게임
├── game_tictactoe.py       # [게임 2] 틱택토 (AI 대전)
├── game_minesweeper.py     # [게임 3] 지뢰찾기
├── game_updown.py          # [게임 4] 업 앤 다운
├── game_rps.py             # [게임 5] 가위바위보
├── game_relay_math.py      # [게임 6] 주사위 합 연속 맞추기
├── game_oddeven.py         # [게임 7] 홀짝 맞추기 (운/머리 듀얼 모드)
├── game_coin.py            # [게임 8] 동전 던지기
├── game_yacht.py           # [게임 9] 야추 다이스 (12종 족보 점수판 · 이미지 UI)
├── game_sudoku.py          # [게임 10] 스도쿠 (사무라이 & 릴레이 5단계 난이도)
├── game_tetris.py          # [게임 11] 테트리스 (7-Bag · 홀드/고스트 · NumPy 보드)
├── dices/                  # 야추 다이스용 주사위 눈 이미지 에셋 (dice1.png ~ dice6.png)
├── game_records.json       # 플레이어 닉네임, 요약 전적, 상세 로그 영구 저장 파일
├── .gitignore              # 캐시(__pycache__), 가상환경(.venv), 로컬 배치 파일(*.bat) 제외 설정
├── ALGORITHMS.md           # 전체 시스템 및 모듈별 상세 알고리즘 분석 문서
└── README.md               # 프로젝트 소개 및 가이드 문서
```

> 💡 각 게임에 적용된 세부 자료구조, 시간 복잡도, 핵심 알고리즘 원리는 [`ALGORITHMS.md`](./ALGORITHMS.md)에서 자세히 확인할 수 있습니다.

---

## 🚀 6. 설치 및 실행 방법 (Getting Started)

### 6.1 사전 요구 사항 및 패키지 설치
Python **3.10 이상** 환경을 권장합니다. 프로젝트 루트에서 아래 명령어로 필수 라이브러리를 설치합니다.

```bash
# (선택) 가상환경 생성 및 활성화 — Windows PowerShell 기준
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 필수 패키지 설치
pip install streamlit numpy pandas altair
```

### 6.2 프로그램 실행

```bash
# 전체 미니게임 허브 실행
streamlit run main.py

# (선택) 특정 게임 모듈만 단독 실행 (예: 야추 다이스)
streamlit run game_yacht.py
```
실행 후 웹 브라우저에서 기본 주소(`http://localhost:8501`)가 자동으로 열립니다.

---

## 🧩 7. 신규 미니게임 확장 가이드 (How to Extend)

본 프로젝트는 느슨한 결합 구조를 채택하고 있어 아래 3단계만으로 새로운 게임을 손쉽게 추가할 수 있습니다.

1. **게임 모듈 작성 (`game_신규이름.py`)**: 전용 세션 접두사를 사용해 상태를 관리하고, 진입점 함수 `def run():`을 구현합니다. 게임 종료 시 `dm.record_game_result("신규키", is_win, score, lower_is_better)`를 호출합니다.
2. **표준 키 등록 (`data_manager.py`)**: `GAME_KEYS` 리스트에 `"신규키"`를 추가합니다.
3. **로비 및 대시보드 연결 (`main.py`, `dashboard.py`)**: `main.py`의 `games_info`·`menus`와 `dashboard.py`의 `get_game_metadata()`에 게임 표시 정보를 등록하면 로비 카드와 통계 차트에 자동 반영됩니다.
