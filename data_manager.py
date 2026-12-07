from datetime import datetime
import json
import os
import streamlit as st

JSON_FILE_PATH = "game_records.json"  # 공용 JSON 기록 파일 경로

# 11종 게임 표준 키 목록
GAME_KEYS = [
  "baseball",
  "tictactoe",
  "minesweeper",
  "updown",
  "rps",
  "relay_math",
  "oddeven",
  "coin",
  "yacht",
  "sudoku",
  "tetris",
]


# 초기 JSON 기본 데이터 구조 반환
def get_default_data() -> dict:
  return {
    "player_name": "Player 1",
    "summary": {k: {"played": 0, "wins": 0, "best_score": None} for k in GAME_KEYS},
    "logs": [],
  }


# JSON 기록 파일 로드 및 누락된 게임 키 보정
def load_data() -> dict:
  if not os.path.exists(JSON_FILE_PATH):
    data = get_default_data()
    save_data(data)
    return data

  with open(JSON_FILE_PATH, "r", encoding="utf-8") as f:
    data = json.load(f)

  summary = data.setdefault("summary", {})
  migrated = False
  for k in GAME_KEYS:
    if k not in summary:
      summary[k] = {"played": 0, "wins": 0, "best_score": None}
      migrated = True
  if migrated:
    save_data(data)

  return data


# JSON 파일에 딕셔너리 데이터 저장
def save_data(data: dict):
  with open(JSON_FILE_PATH, "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=4)


# 플레이어 닉네임을 JSON과 세션에 동시 반영
def update_player_name(new_name: str):
  data = load_data()
  data["player_name"] = new_name
  save_data(data)
  st.session_state.game_data = data


# 게임 종료 시 요약 전적과 상세 로그를 JSON 및 세션에 저장
def record_game_result(game_key: str, is_win: bool, score: float = None, lower_is_better: bool = True):
  data = load_data()
  stat = data["summary"][game_key]

  # 플레이 수 및 승리 수 누적
  stat["played"] += 1
  if is_win:
    stat["wins"] += 1
    if score is not None:
      best = stat["best_score"]
      if best is None or (lower_is_better and score < best) or (not lower_is_better and score > best):
        stat["best_score"] = score

  # 대시보드용 상세 플레이 로그 추가
  data["logs"].append({
    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    "player": data["player_name"],
    "game": game_key,
    "result": "WIN" if is_win else "LOSE",
    "score": score,
  })

  save_data(data)
  st.session_state.game_data = data
