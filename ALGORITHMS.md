# 🧠 Mini-Game Hub 전체 코드 및 모듈별 알고리즘 분석서

> **분석 기준:** 프로젝트 루트의 전체 Python 모듈(`.py`) 11개 및 공용 데이터(`game_records.json`) 분석  
> **개발 패러다임:** 순수 절차 지향 함수 모듈화 (`class` 미사용, 단일 진입점 `def run():`, `#` 주석 통일, `st.session_state` 접두사 분리)

---

## 1. 전체 시스템 아키텍처 및 진행 현황

### 1.1 모듈 호출 구조
```mermaid
flowchart TD
    M["main.py (메인 허브 · 라우터)"]
    DM["data_manager.py (JSON 입출력 전담)"]
    JSON[("game_records.json")]

    M -->|"importlib 동적 로딩 · run()"| G1["1. game_baseball.py"]
    M -->|"importlib 동적 로딩 · run()"| G2["2. game_tictactoe.py"]
    M -->|"importlib 동적 로딩 · run()"| G3["3. game_minesweeper.py"]
    M -->|"importlib 동적 로딩 · run()"| G4["4. game_updown.py"]
    M -->|"importlib 동적 로딩 · run()"| G5["5. game_rps.py"]
    M -->|"importlib 동적 로딩 · run()"| G6["6. game_yacht.py"]
    M -->|"importlib 동적 로딩 · run()"| G7["7. game_sudoku.py"]
    M -->|"importlib 동적 로딩 · run()"| G8["8. game_tetris.py"]
    M -->|"importlib 동적 로딩 · run()"| DB["dashboard.py (통합 통계 대시보드)"]

    M --> DM
    G1 & G2 & G3 & G4 & G5 & G6 & G7 & G8 -->|"dm.record_game_result()"| DM
    DB -->|"dm.load_data()"| DM
    DM <--> JSON
```

### 1.2 전체 모듈 구현 현황 (11 / 11 완료 · 100%)

| 구분 | 파일명 | 게임 키 (`game_key`) | 세션 접두사 | 기록 기준 (`lower_is_better`) | 상태 |
| --- | --- | --- | --- | --- | --- |
| 코어 | `main.py` | - | `game_data`, `current_menu` | - | ✅ 완료 |
| 코어 | `data_manager.py` | - | `game_data` | - | ✅ 완료 |
| 1번 | `game_baseball.py` | `baseball` | `bb_` | `True` (최소 시도 횟수) | ✅ 완료 |
| 2번 | `game_tictactoe.py` | `tictactoe` | `ttt_` | `True` (최소 착수 횟수) | ✅ 완료 |
| 3번 | `game_minesweeper.py` | `minesweeper` | `ms_` | 미사용 (`score=None`, 승패만 기록) | ✅ 완료 |
| 4번 | `game_updown.py` | `updown` | `ud_` | `True` (최소 시도 횟수) | ✅ 완료 |
| 5번 | `game_rps.py` | `rps` | `rps_` | `False` (최고 연승) | ✅ 완료 |
| 6번 | `game_yacht.py` | `yacht` | `yt_` | `False` (최고 총점, 150점↑ 승리) | ✅ 완료 |
| 7번 | `game_sudoku.py` | `sudoku` | `sudoku_` | `True` (최단 클리어 시간) | ✅ 완료 |
| 8번 | `game_tetris.py` | `tetris` | `tet_` | `False` (최고 점수, 1000점↑ 승리) | ✅ 완료 |
| 통계 | `dashboard.py` | - | `dash_` | 읽기 전용 (`dm.load_data()`) | ✅ 완료 |

---

## 2. 공통 코어 모듈 알고리즘

### 2.1 `main.py` — 동적 모듈 로딩 및 상태 기반 라우팅
- **핵심 알고리즘:**
  1. **안전한 동적 바인딩 (`is_module_ready`, `load_module_runner`)**
     - `importlib.import_module(mod_name)` + `importlib.reload(mod)`로 모듈을 런타임에 불러오고 `hasattr(mod, "run") and callable(...)`로 진입점 존재 여부를 검증.
     - 파일이 비어 있거나 문법 오류가 발생해도 예외를 잡아 `render_placeholder()`로 안전하게 폴백(Fallback).
  2. **세션 상태 기반 SPA 화면 전환 (`current_menu`, `navigate_to`, `render_home`, `render_sidebar`)**
     - `st.session_state.current_menu`에 현재 화면 이름을 저장하고, 로비의 4열 게임 카드(`launch_<key>`)나 상단 `⬅️ 메인 로비로 돌아가기` 버튼 클릭 시 상태를 갱신 후 `st.rerun()`으로 즉시 화면 전환.
  3. **최근 플레이 기록 피드 (`render_recent_logs`)**
     - `game_records.json`의 `logs` 배열에서 슬라이싱 `logs[-5:][::-1]`으로 최신 5건을 $O(k)$ ($k=5$)에 추출해 표로 출력.

### 2.2 `data_manager.py` — 공용 JSON 영구 저장, 자동 마이그레이션 및 최고 기록 갱신
- **핵심 알고리즘 (`get_default_data`, `load_data`, `save_data`, `update_player_name`, `record_game_result`):**
  1. `os.path.exists(JSON_FILE_PATH)`로 `game_records.json` 존재 여부를 확인하고 없으면 8종 `GAME_KEYS` 기반 기본 스키마(`get_default_data`)를 자동 생성.
  2. **하위 호환 자동 마이그레이션 (`load_data`):** 기존 JSON 파일에 신규 추가된 게임 키(`"yacht"`, `"sudoku"`, `"tetris"` 등)가 누락된 경우 기존 전적과 로그를 유지한 채 누락 키의 기본 구조를 자동 보완해 저장.
  3. **양방향 최고 기록 갱신 로직 (`record_game_result`):**
     - `best is None`이면 첫 승리 점수를 즉시 등록.
     - `lower_is_better=True`이면 `score < best`일 때 갱신 (시도 횟수·클리어 시간 등).
     - `lower_is_better=False`이면 `score > best`일 때 갱신 (연승·총점 등).
  4. `logs` 리스트에 `{timestamp, player, game, result, score}` 객체를 추가하고 UTF-8(`ensure_ascii=False, indent=4`)로 파일과 `st.session_state.game_data`를 동시 동기화.

---

## 3. 미니게임 8종 모듈별 알고리즘 상세

### 3.1 `game_baseball.py` — ⚾ 숫자 야구 게임
- **핵심 자료구조:** `bb_secret` (길이 3 정수 리스트), `bb_history` (시도별 딕셔너리 리스트), `bb_game_over`, `bb_is_win`
- **알고리즘 흐름:**
  1. **비복원 무작위 정답 생성 (`init_baseball_state`, `reset_baseball_game`):** `random.sample(range(1, 10), 3)`으로 1~9 중 중복 없는 3자리 숫자 생성.
  2. **3단계 입력 유효성 검증 (`validate_input`):** 숫자·길이 3 검사 → `'0'` 포함 검사 → `len(set(user_input)) == 3`으로 중복 숫자 검출 ($O(L)$, $L=3$).
  3. **스트라이크/볼 판정 (`judge_strike_ball`):** `enumerate(guess)`로 자리·숫자 일치(`strikes`)와 포함 여부(`balls`)를 계산. 3S 승리 시 `dm.record_game_result("baseball", is_win=True, score=attempt, lower_is_better=True)`, 9회 소진 시 패배 기록.

---

### 3.2 `game_tictactoe.py` — ⭕ 틱택토
- **핵심 자료구조:** `ttt_board` (길이 9의 1차원 리스트, `(row, col)` → `idx = row * 3 + col` 매핑), `ttt_moves`, `ttt_ai_thinking`
- **알고리즘 흐름:**
  1. **승패·무승부 판정 (`check_winner`):** 가로 3줄·세로 3줄·대각선 2줄의 8가지 인덱스 조합을 순회해 3목 또는 `"DRAW"` 판정 ($O(1)$).
  2. **3단계 휴리스틱 AI (`get_ai_move`):**
     - **1단계 (공격):** 빈 칸에 `"X"`를 임시 배치해 즉시 승리 가능한 수를 우선 선택.
     - **2단계 (수비):** 빈 칸에 `"O"`를 임시 배치해 플레이어의 즉시 승리 위협을 차단.
     - **3단계 (탐색):** 해당 사항이 없으면 남은 빈 칸 중 `random.choice` 선택.
  3. **2단계 상태 전이 딜레이 연출 (`handle_player_move`, `handle_ai_move`):** 플레이어 착수 렌더링 후 짧은 대기(`time.sleep`) 뒤 AI가 응수.

---

### 3.3 `game_minesweeper.py` — 💣 지뢰찾기
- **핵심 자료구조:** `ms_board` (2차원 정수 격자, `-1`은 지뢰, `0~8`은 인접 지뢰 수), `ms_revealed` / `ms_flagged` (2차원 불리언 격자), `ms_fog_cells` (안개 좌표 `set`)
- **알고리즘 흐름:**
  1. **고난도 후보 보드 최적화 (`generate_challenging_board`, `build_safe_zone`, `measure_board_easiness`):**
     - 첫 클릭 시점까지 지뢰 배치를 지연(Lazy Generation)하고, 난이도별 안전 구역(`cross`/`tight`/`single`)을 제외한 후보 보드 12개 중 `(첫 클릭 BFS 개방 칸 수, 전체 0-칸 개수)`가 가장 작은 보드를 채택.
  2. **BFS 연쇄 개방 (`reveal_cell`):** `collections.deque`로 값이 `0`인 칸의 8방향 안전 영역을 $O(R \cdot C)$에 연쇄 개방.
  3. **코드 열기 (`is_chord_ready`, `chord_reveal`):** 열린 숫자 칸 주변의 깃발 수가 해당 숫자와 일치하면 재클릭으로 주변 미깃발 칸을 일괄 개방(오답 깃발 시 즉시 폭발).
  4. **안개 이격 배치 & 돌파 힌트 (`select_fog_cells`, `use_hint`):** 고급 난이도에서 안개(`❓`) 최대 9칸을 서로 인접하지 않게 배치하며, 판당 1회 고위험 경계선 안전 칸을 우선 개방.

---

### 3.4 `game_updown.py` — 🔢 업 앤 다운
- **핵심 자료구조:** `ud_min_num`, `ud_max_num`, `ud_max_attempts`, 실시간 축소 구간 `[ud_low, ud_high]`, `ud_history`
- **알고리즘 흐름:**
  1. **이진 탐색 기반 유동 기회 산출 (`calculate_max_attempts`, `clamp_range`):** 슬라이더(`0~1000`) 구간 폭 `span`에 대해 `max(4, span.bit_length())`으로 최대 기회를 자동 산출하고 최소 폭(10개) 미만이면 보정.
  2. **탐색 구간 실시간 축소 (`judge_updown`, `handle_guess`, `validate_input`, `render_narrowed_range_bar`):** UP/DOWN 판정에 따라 `[ud_low, ud_high]`를 축소하고 생존 구간을 프로그레스 바로 시각화. 배제 구간 밖 입력은 기회 차감 없이 재입력 유도.
  3. **비례 거리 온도 힌트 (`get_proximity_tag`):** 전체 범위 대비 오차 비율(`2%`/`8%`/`25%`)로 4단계 온도 힌트 제공.

---

### 3.5 `game_rps.py` — ✊ 성장형 가위바위보
- **핵심 자료구조:** `upg_cfg` (영구 패시브 10종 + 일회성 전략 아이템 4종 설정 테이블), `rps_points`, `rps_streak`, `rps_last_result`, `rps_clairvoyance_excluded`, `rps_<passive>`, `rps_item_<item>`
- **알고리즘 흐름:**
  1. **강화 반영 동적 승률 계산 (`get_move_probabilities`):**
     - 기본 승률 $1/3$에 패별 연마(`+4%/Lv`, 최대 5Lv), 가위바위보의 신(`+20%`), 무한한 성장(`+1%/Lv`, Lv.10 초월 시 `+16.67%`)을 합산하되 최대 승률을 `0.90`으로 상한 제한하고 잔여 확률을 무/패에 균등 배분해 합계 `1.0` 보장.
  2. **확률 추첨 및 컴퓨터 패 역산 (`play_rps_round`, `get_cpu_move_from_result`, `get_result_between_moves`):**
     - `np.random.choice`로 승/무/패를 추첨(천리안 활성 시 제외 패를 뺀 2개 결과만 정규화 추첨)한 뒤, 모듈로 연산 `(idx ± 1) % 3`으로 컴퓨터 패를 역산.
  3. **패시브·아이템 판정 변환 및 포인트 경제 (`get_discounted_item_cost`, `render_shop`):**
     - 순수 무승부 시 심판 매수(`100%`) 또는 비기는 기술(`+5%/Lv`)로 승리 전환, 기본 패배 시 방패(`무승부` 방어) 또는 전술적 후퇴(`+5%/Lv` 연승 보호) 발동.
     - 상인의 협상(`10%/Lv` 할인, Lv.10 초월 시 무료)과 더블 베팅(`3배` 포인트)을 정산하고 승패 시 `dm.record_game_result("rps", ..., lower_is_better=False)` 저장.

---

### 3.6 `game_yacht.py` — 🏆 야추 다이스 (Yacht Dice)
- **핵심 자료구조:** `yt_dice` (길이 5 정수 리스트), `yt_kept` (고정 여부 불리언 리스트), `yt_scorecard` (12종 족보 점수 딕셔너리), `yt_history` (라운드 기록)
- **알고리즘 흐름:**
  1. **주사위 굴림 및 고정 제어 (`roll_dice`, `toggle_keep`, `unkeep_all`):** 라운드당 최대 3회(`MAX_ROLLS = 3`) 굴림 중 고정되지 않은 주사위만 갱신하며 5개 전체 고정 시 굴림 버튼 잠금.
  2. **12종 족보 점수 판정 (`calculate_category_score`, `detect_special_hands`):** 상단 6종(`Aces~Sixes`)과 하단 6종(`Choice`, `4 of a Kind`, `Full House`, `S. Straight`, `L. Straight`, `Yacht`)을 `Counter`·`set`으로 $O(1)$ 채점 및 특수 족보 실시간 감지.
  3. **상단 보너스 및 승리 기준 기록 (`calculate_totals`, `select_category`):** 상단 63점 이상 시 `+35점` 가산, 12칸 완료 시 150점 이상 승리 판정 후 `dm.record_game_result("yacht", ..., lower_is_better=False)` 저장.
  4. **이미지 캐싱 UI (`get_dice_image_path`, `get_image_data_uri`, `render_single_die_visual`):** `dices/dice1~6.png`를 `@st.cache_data` Base64 URI로 캐싱해 고대비 네이비 타일 위에 렌더링.

---

### 3.7 `game_sudoku.py` — 🧩 스도쿠 (사무라이 & 릴레이)
- **핵심 자료구조:** `all_mask = 0b1111111110`, `bit_cnt` (1024 크기 팝카운트 룩업 테이블), `sam_cfg` (5단계 사무라이 1~4보드 배치), `rel_cfg` (1~5스테이지 릴레이 설정), `sudoku_` 세션 접두사(`sudoku_board`, `sudoku_solution`, `sudoku_lives`, `sudoku_hints_left`, `sudoku_box_overlaps` 등)
- **알고리즘 흐름:**
  1. **다중 겹침 메타데이터 매핑 (`get_samurai_metadata`):** 최대 4개의 9×9 보드(15×15 격자)에 대해 각 유효 좌표 `(gr, gc)`가 속한 `(보드 인덱스, 로컬 행/열/3×3 박스)` 참조 목록과 3×3 박스 겹침 수를 사전 계산.
  2. **비트마스크 + MRV 백트래킹 해 생성 (`solve_9x9_subgrid_random`, `generate_samurai_solution`, `build_cyclic_quad_fallback`):** 행·열·박스 사용 숫자를 9비트 정수로 관리하고, `bit_cnt[all_mask & ~(rm|cm|bm)]`으로 후보 수가 가장 적은 빈칸(MRV)부터 무작위 탐색. 4판 겹침 제약으로 탐색 예산 초과 시 순환 확장 폴백으로 안정적 해 보장.
  3. **유일해 보장 빈칸 굴착 (`count_samurai_solutions`, `carve_unique_holes`, `generate_samurai_puzzle`, `generate_9x9_puzzle`):** 해 개수가 정확히 1개인 조건을 유지하며 난이도별 빈칸 비율/개수만큼 굴착.
  4. **듀얼 모드 진행 및 최단 시간 기록 (`handle_cell_input`, `use_hint`, `check_board_completion`, `record_sudoku_result`):** 목숨 3개·판당 힌트 2회를 제공하며, 전체 클리어 시 소요 시간(초)을 `dm.record_game_result("sudoku", is_win=ok, score=score, lower_is_better=True)`로 저장.

---

### 3.8 `game_tetris.py` — 🧱 테트리스 (Tetris)
- **핵심 자료구조:** `PIECES` (7종 블록 ID·회전 박스·상대 좌표·RGB 색상 딕셔너리), `KICK_OFFSETS`, `tet_board` (20×10 2차원 정수 리스트), `tet_piece`, `tet_queue` (7-Bag 큐), `tet_hold`, `tet_logs`
- **알고리즘 흐름:**
  1. **7-Bag 공정 블록 생성 (`make_bag`):** 7종 테트로미노(`I, O, T, S, Z, J, L`)를 `random.shuffle`로 한 묶음씩 섞어 편중 방지.
  2. **행렬 90도 회전 & 벽 차기 (`rotate_cells`, `try_kick`):** `N×N` 바운딩 박스 좌표 변환 `(c, box - 1 - r)`(시계) / `(box - 1 - c, r)`(반시계) 적용 후, 충돌 시 `KICK_OFFSETS` 6개 후보를 순차 검증해 자동 보정.
  3. **충돌 감지, 고스트 피스 & 바닥 유예 (`can_place`, `ghost_row`, `extend_lock`):** 4칸 경계·점유 검사($O(1)$), 착지 행 시뮬레이션($O(R)$), 바닥 접촉 후 최대 4회 이동·회전 시 착지 유예 시간 연장.
  4. **줄 삭제 및 콤보/Back-to-Back 채점 (`clear_lines`, `calc_score`):** 꽉 찬 행 제거 후 상단 빈 행 보충($O(R \cdot C)$), 1/2/3/4줄 차등 배점(`100/300/500/800 × 레벨`), 연속 4줄 테트리스 1.5배 보너스, 연속 콤보(`50 × 콤보 × 레벨`), 10줄마다 낙하 주기 가속(`max(0.20, 0.80 - (level - 1) * 0.065)`초).
  5. **순수 Python + NumPy 보드 렌더링 & 자동 전적 기록 (`draw_tile`, `board_img`, `mini_img`, `step_gravity`, `end_game`):** HTML/JS 없이 NumPy RGB 배열로 10×20 보드·고스트·HOLD·NEXT를 렌더링하고, `@st.fragment(run_every=0.25)` + `st.button(shortcut=...)`으로 자동 낙하 및 키보드(`← → ↑ ↓ Z Space H P`) 조작을 처리하며, 게임 오버 시 `tet_saved` 중복 방지 후 `dm.record_game_result("tetris", is_win=(score >= GOAL_SCORE), score=score, lower_is_better=False)` 호출.

---

## 4. 통합 통계 대시보드 모듈 알고리즘

### 4.1 `dashboard.py` — 📊 통합 통계 대시보드
- **핵심 자료구조:** `get_game_metadata()` (8종 게임 아이콘·표시명·차트용 짧은 이름·고유 색상·Altair 마커 딕셔너리), `summary_records`, `logs_data`
- **세션 키 접두사:** `dash_` (`dash_last_synced`)
- **알고리즘 흐름:**
  1. **최신 데이터 동기화 (`init_dashboard_session_state`, `sync_latest_game_data`):** `dm.load_data()`로 최신 `game_records.json`을 읽어 `st.session_state.game_data`와 동기화.
  2. **8종 게임 요약 정규화 및 카드 그리드 (`build_summary_records`, `format_best_score`, `render_game_cards_grid`):** `dm.GAME_KEYS` 순서대로 시도·승리·패배·승률($O(G)$, $G=8$)을 계산해 4열 카드와 `st.progress` 출력.
  3. **NumPy 통합 지표 및 Pandas 비교 요약표 (`render_overall_summary_section`):** `np.sum()`, `np.argmax()`, `np.where(시도 > 0, 승률, -1.0)`로 총 시도·총 승리·평균 승률·최다 시도/최고 승률 게임을 도출.
  4. **Altair 인터랙티브 차트 및 다크/라이트 테마 대응 (`get_chart_text_color`, `render_bar_charts`, `render_combined_scatter_line_chart`):** `st.context.theme.type` 기반 라벨 색상(`#F8FAFC` / `#1E293B`)을 적용해 막대 차트(시도 횟수·승률)와 `시도 횟수 × 승률` 추세 산점도 및 최근 10건 로그를 출력.

---

## 5. 전체 코드 검증 현황
- **정적 검증:** 전체 11개 `.py` 모듈(`main.py`, `data_manager.py`, `dashboard.py`, 8종 `game_*.py`) `py_compile` 통과.
- **통합 실행 검증 (`AppTest`):** `main.py` 로비(8종 게임 카드) → 개별 게임 진입 및 플레이 → `dashboard.py` 8종 집계 화면까지 예외 0건 통과.
