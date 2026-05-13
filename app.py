from __future__ import annotations

import os
import uuid
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from threading import Lock
from typing import Any

from flask import Flask, jsonify, render_template, request, session

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-secret-change-me")

state_lock = Lock()

# Source: https://www.iplt20.com/teams
IPL_TEAMS = [
    {"code": "CSK", "name": "Chennai Super Kings"},
    {"code": "DC", "name": "Delhi Capitals"},
    {"code": "GT", "name": "Gujarat Titans"},
    {"code": "KKR", "name": "Kolkata Knight Riders"},
    {"code": "LSG", "name": "Lucknow Super Giants"},
    {"code": "MI", "name": "Mumbai Indians"},
    {"code": "PBKS", "name": "Punjab Kings"},
    {"code": "RR", "name": "Rajasthan Royals"},
    {"code": "RCB", "name": "Royal Challengers Bengaluru"},
    {"code": "SRH", "name": "Sunrisers Hyderabad"},
]

TEAM_BY_CODE = {team["code"]: team for team in IPL_TEAMS}

DUMMY_USERS = [
    {"id": "fan_aarav", "name": "Aarav", "favorite_team": "CSK"},
    {"id": "fan_riya", "name": "Riya", "favorite_team": "CSK"},
    {"id": "fan_vikram", "name": "Vikram", "favorite_team": "CSK"},
    {"id": "fan_meera", "name": "Meera", "favorite_team": "SRH"},
    {"id": "fan_arjun", "name": "Arjun", "favorite_team": "SRH"},
    {"id": "fan_sana", "name": "Sana", "favorite_team": "SRH"},
    {"id": "fan_isha", "name": "Isha", "favorite_team": "MI"},
    {"id": "fan_kabir", "name": "Kabir", "favorite_team": "RCB"},
]

USER_BY_ID = {user["id"]: user for user in DUMMY_USERS}

REACTIONS = [
    {"id": "roar", "label": "Roar"},
    {"id": "pressure", "label": "Pressure"},
    {"id": "predict", "label": "Called It"},
    {"id": "nailbiter", "label": "Nail-biter"},
]

TRIVIA = {
    "id": "impact-sub-rule",
    "prompt": "How many Impact Player substitutions can a team make in a match?",
    "options": [
        {"id": "one", "label": "One"},
        {"id": "two", "label": "Two"},
        {"id": "three", "label": "Three"},
    ],
    "correct_option": "one",
    "explanation": "Each team can use one Impact Player substitution in a match.",
}

PREDICTION = {
    "id": "next-breakthrough",
    "prompt": "Who gets the next big breakthrough?",
    "options": [
        {"id": "CSK", "label": "Chennai Super Kings"},
        {"id": "SRH", "label": "Sunrisers Hyderabad"},
        {"id": "none", "label": "No wicket in next 2 overs"},
    ],
}

PLAYER_VOTE_CANDIDATES = [
    {"id": "gaikwad", "name": "Ruturaj Gaikwad", "team_code": "CSK"},
    {"id": "jadeja", "name": "Ravindra Jadeja", "team_code": "CSK"},
    {"id": "head", "name": "Travis Head", "team_code": "SRH"},
    {"id": "cummins", "name": "Pat Cummins", "team_code": "SRH"},
]

LIVE_MATCH_EVENTS = [
    {
        "id": "ev1",
        "minute": 2,
        "kind": "single",
        "team_code": "CSK",
        "headline": "Steady opening",
        "detail": "Gaikwad rotates strike to settle early nerves.",
        "runs": 1,
        "wickets": 0,
    },
    {
        "id": "ev2",
        "minute": 4,
        "kind": "six",
        "team_code": "CSK",
        "headline": "Maximum over long-on",
        "detail": "Conway launches one into the lower tier.",
        "runs": 6,
        "wickets": 0,
    },
    {
        "id": "ev3",
        "minute": 7,
        "kind": "wicket",
        "team_code": "SRH",
        "headline": "Breakthrough for SRH",
        "detail": "Cummins removes Conway with a back-of-length ball.",
        "runs": 0,
        "wickets": 1,
    },
    {
        "id": "ev4",
        "minute": 11,
        "kind": "four",
        "team_code": "CSK",
        "headline": "Boundary through covers",
        "detail": "Gaikwad times it cleanly between extra-cover and mid-off.",
        "runs": 4,
        "wickets": 0,
    },
    {
        "id": "ev5",
        "minute": 14,
        "kind": "six",
        "team_code": "CSK",
        "headline": "Powerplay finish",
        "detail": "Dube clears the ropes with a flat hit over midwicket.",
        "runs": 6,
        "wickets": 0,
    },
    {
        "id": "ev6",
        "minute": 18,
        "kind": "wicket",
        "team_code": "SRH",
        "headline": "SRH pull one back",
        "detail": "Natarajan nails the yorker and traps the set batter.",
        "runs": 0,
        "wickets": 1,
    },
    {
        "id": "ev7",
        "minute": 21,
        "kind": "four",
        "team_code": "CSK",
        "headline": "Late over release",
        "detail": "Jadeja sweeps hard behind square for four.",
        "runs": 4,
        "wickets": 0,
    },
]

now_utc = datetime.now(timezone.utc)
tomorrow_utc = now_utc + timedelta(days=1)
yesterday_utc = now_utc - timedelta(days=1)

GLOBAL_STATE: dict[str, Any] = {
    "live_match": {
        "id": "ipl-2026-csk-vs-srh",
        "competition": "TATA IPL 2026",
        "home_team_code": "CSK",
        "away_team_code": "SRH",
        "venue": "MA Chidambaram Stadium, Chennai",
        "started_at": now_utc - timedelta(minutes=23),
        "phase": "Live",
        "batting_team_code": "CSK",
        "bowling_team_code": "SRH",
        "batting_runs": 0,
        "batting_wickets": 0,
        "batting_overs": "0.0",
        "script_index": 0,
        "timeline": [],
    },
    "upcoming_match": {
        "id": "ipl-2026-pbks-vs-mi",
        "home_team_code": "PBKS",
        "away_team_code": "MI",
        "venue": "New PCA Stadium, New Chandigarh",
        "starts_at": tomorrow_utc.replace(hour=14, minute=0, second=0, microsecond=0),
        "note": "Evening clash with playoff implications.",
    },
    "previous_match": {
        "id": "ipl-2026-m53-csk-vs-lsg",
        "title": "IPL 2026 M53: CSK vs LSG - Match Highlights",
        "match_date": "2026-05-10",
        "result": "CSK won by 7 wickets",
        "summary": "CSK chased confidently after disciplined middle-overs bowling.",
        "highlights": [
            {
                "title": "Full Match Highlights",
                "url": "https://www.iplt20.com/videos",
            },
            {
                "title": "Super Sixes Package",
                "url": "https://www.iplt20.com/videos/highlight",
            },
            {
                "title": "Match Report",
                "url": "https://www.iplt20.com/news/match-reports",
            },
        ],
    },
    "reaction_counts": {entry["id"]: 0 for entry in REACTIONS},
    "prediction_votes": {entry["id"]: 0 for entry in PREDICTION["options"]},
    "prediction_by_user": {},
    "trivia_by_user": {},
    "player_votes": {entry["id"]: 0 for entry in PLAYER_VOTE_CANDIDATES},
    "player_vote_by_user": {},
    "chat_groups": {
        "grp-csk-srh": {
            "id": "grp-csk-srh",
            "name": "CSK vs SRH Rivalry Room",
            "match_id": "ipl-2026-csk-vs-srh",
            "member_ids": [
                "fan_aarav",
                "fan_riya",
                "fan_vikram",
                "fan_meera",
                "fan_arjun",
                "fan_sana",
            ],
        }
    },
    "chat_messages": {
        "grp-csk-srh": [
            {
                "id": "msg-bootstrap",
                "kind": "system",
                "sender_id": None,
                "sender_name": "System",
                "text": "Welcome to CSK vs SRH Rivalry Room. Live notifications are enabled.",
                "created_at": now_utc.isoformat(),
            }
        ]
    },
    "chat_notified_events": set(),
}


def _team_name(code: str) -> str:
    team = TEAM_BY_CODE.get(code)
    return team["name"] if team else code


def _user_session_id() -> str | None:
    return session.get("demo_user_id")


def _public_user(user: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": user["id"],
        "name": user["name"],
        "favorite_team": user["favorite_team"],
        "favorite_team_name": _team_name(user["favorite_team"]),
    }


def _ensure_authenticated() -> dict[str, Any] | None:
    user_id = _user_session_id()
    if not user_id:
        return None
    return USER_BY_ID.get(user_id)


def _match_minute(match: dict[str, Any], now: datetime) -> int:
    elapsed = now - match["started_at"]
    return max(1, min(120, int(elapsed.total_seconds() // 60) + 1))


def _overs_from_balls(ball_count: int) -> str:
    return f"{ball_count // 6}.{ball_count % 6}"


def _append_system_chat_message(group_id: str, text: str, now: datetime) -> None:
    message = {
        "id": f"msg-{uuid.uuid4().hex[:10]}",
        "kind": "system",
        "sender_id": None,
        "sender_name": "System",
        "text": text,
        "created_at": now.isoformat(),
    }
    GLOBAL_STATE["chat_messages"][group_id].append(message)


def _advance_live_match(now: datetime) -> None:
    live = GLOBAL_STATE["live_match"]
    minute = _match_minute(live, now)
    script_index = live["script_index"]

    while script_index < len(LIVE_MATCH_EVENTS):
        event = LIVE_MATCH_EVENTS[script_index]
        if event["minute"] > minute:
            break

        live["batting_runs"] += event["runs"]
        live["batting_wickets"] += event["wickets"]
        balls = min(120, int((event["minute"] / 20) * 120))
        live["batting_overs"] = _overs_from_balls(balls)

        timeline_event = {
            "id": event["id"],
            "minute": event["minute"],
            "kind": event["kind"],
            "team_code": event["team_code"],
            "team_name": _team_name(event["team_code"]),
            "headline": event["headline"],
            "detail": event["detail"],
            "scoreline": (
                f'{_team_name(live["batting_team_code"])} '
                f'{live["batting_runs"]}/{live["batting_wickets"]} ({live["batting_overs"]})'
            ),
            "created_at": now.isoformat(),
        }
        live["timeline"].append(timeline_event)

        if event["kind"] in {"six", "wicket"} and event["id"] not in GLOBAL_STATE["chat_notified_events"]:
            if event["kind"] == "six":
                text = (
                    f'SIX alert: {_team_name(event["team_code"])} clear the ropes '
                    f'at {event["minute"]} minute.'
                )
            else:
                text = (
                    f'WICKET alert: {_team_name(event["team_code"])} strike '
                    f'at {event["minute"]} minute.'
                )
            _append_system_chat_message("grp-csk-srh", text, now)
            GLOBAL_STATE["chat_notified_events"].add(event["id"])

        script_index += 1

    live["script_index"] = script_index
    if minute >= 120:
        live["phase"] = "Complete"


def _friends_for(user_id: str) -> list[dict[str, Any]]:
    return [item for item in DUMMY_USERS if item["id"] != user_id][:5]


def _chat_group_for_user(user_id: str) -> dict[str, Any] | None:
    for group in GLOBAL_STATE["chat_groups"].values():
        if user_id in group["member_ids"]:
            return group
    return None


def _build_state_payload(user: dict[str, Any], now: datetime) -> dict[str, Any]:
    _advance_live_match(now)
    live = GLOBAL_STATE["live_match"]

    prediction_votes = deepcopy(GLOBAL_STATE["prediction_votes"])
    player_votes = deepcopy(GLOBAL_STATE["player_votes"])
    reaction_counts = deepcopy(GLOBAL_STATE["reaction_counts"])

    prediction_total = sum(prediction_votes.values())
    player_vote_total = sum(player_votes.values())
    reaction_total = sum(reaction_counts.values())

    chat_group = _chat_group_for_user(user["id"])
    chat_payload = None
    if chat_group:
        raw_messages = GLOBAL_STATE["chat_messages"][chat_group["id"]]
        chat_payload = {
            "group": chat_group,
            "messages": raw_messages[-80:],
        }

    upcoming = GLOBAL_STATE["upcoming_match"]
    welcome_update = (
        f'Next up: {_team_name(upcoming["home_team_code"])} vs {_team_name(upcoming["away_team_code"])} '
        f'on {upcoming["starts_at"].astimezone().strftime("%d %b %Y, %I:%M %p")} at {upcoming["venue"]}.'
    )

    return {
        "server_time": now.isoformat(),
        "sources": {
            "teams_source": "https://www.iplt20.com/teams",
            "highlights_source": "https://www.iplt20.com/videos",
        },
        "user": _public_user(user),
        "friends": [_public_user(friend) for friend in _friends_for(user["id"])],
        "welcome_update": welcome_update,
        "teams": IPL_TEAMS,
        "live_match": {
            "id": live["id"],
            "competition": live["competition"],
            "phase": live["phase"],
            "minute": _match_minute(live, now),
            "venue": live["venue"],
            "home_team_code": live["home_team_code"],
            "home_team_name": _team_name(live["home_team_code"]),
            "away_team_code": live["away_team_code"],
            "away_team_name": _team_name(live["away_team_code"]),
            "batting_team_code": live["batting_team_code"],
            "batting_team_name": _team_name(live["batting_team_code"]),
            "bowling_team_code": live["bowling_team_code"],
            "bowling_team_name": _team_name(live["bowling_team_code"]),
            "batting_score": f'{live["batting_runs"]}/{live["batting_wickets"]}',
            "batting_overs": live["batting_overs"],
            "timeline": list(reversed(live["timeline"][-16:])),
        },
        "upcoming_match": {
            "id": upcoming["id"],
            "home_team_code": upcoming["home_team_code"],
            "home_team_name": _team_name(upcoming["home_team_code"]),
            "away_team_code": upcoming["away_team_code"],
            "away_team_name": _team_name(upcoming["away_team_code"]),
            "venue": upcoming["venue"],
            "starts_at": upcoming["starts_at"].isoformat(),
            "note": upcoming["note"],
        },
        "previous_match": deepcopy(GLOBAL_STATE["previous_match"]),
        "fan_pulse": {
            "options": REACTIONS,
            "counts": reaction_counts,
            "total": reaction_total,
        },
        "prediction": {
            "question": PREDICTION,
            "votes": prediction_votes,
            "total_votes": prediction_total,
            "user_choice": GLOBAL_STATE["prediction_by_user"].get(user["id"]),
        },
        "trivia": {
            "round": {
                "id": TRIVIA["id"],
                "prompt": TRIVIA["prompt"],
                "options": TRIVIA["options"],
            },
            "user_choice": GLOBAL_STATE["trivia_by_user"].get(user["id"]),
            "is_correct": GLOBAL_STATE["trivia_by_user"].get(user["id"]) == TRIVIA["correct_option"]
            if GLOBAL_STATE["trivia_by_user"].get(user["id"])
            else None,
            "explanation": TRIVIA["explanation"],
        },
        "player_vote": {
            "candidates": [
                {
                    **candidate,
                    "team_name": _team_name(candidate["team_code"]),
                }
                for candidate in PLAYER_VOTE_CANDIDATES
            ],
            "votes": player_votes,
            "total_votes": player_vote_total,
            "user_choice": GLOBAL_STATE["player_vote_by_user"].get(user["id"]),
        },
        "social_chat": chat_payload,
    }


@app.get("/")
def index() -> str:
    return render_template("index.html")


@app.get("/api/bootstrap")
def api_bootstrap():
    user = _ensure_authenticated()
    return jsonify(
        {
            "logged_in_user": _public_user(user) if user else None,
            "users": [_public_user(item) for item in DUMMY_USERS],
            "teams": IPL_TEAMS,
        }
    )


@app.post("/api/auth/login")
def api_login():
    payload = request.get_json(silent=True) or {}
    user_id = payload.get("user_id")
    if user_id not in USER_BY_ID:
        return jsonify({"error": "Invalid user_id"}), 400
    session["demo_user_id"] = user_id
    return jsonify({"ok": True, "user": _public_user(USER_BY_ID[user_id])})


@app.post("/api/auth/logout")
def api_logout():
    session.pop("demo_user_id", None)
    return jsonify({"ok": True})


@app.get("/api/app-state")
def api_app_state():
    user = _ensure_authenticated()
    if not user:
        return jsonify({"error": "Authentication required"}), 401

    now = datetime.now(timezone.utc)
    with state_lock:
        payload = _build_state_payload(user, now)
    return jsonify(payload)


@app.post("/api/reactions")
def api_reaction():
    user = _ensure_authenticated()
    if not user:
        return jsonify({"error": "Authentication required"}), 401

    payload = request.get_json(silent=True) or {}
    reaction_id = payload.get("reaction_id")
    valid = {item["id"] for item in REACTIONS}
    if reaction_id not in valid:
        return jsonify({"error": "Invalid reaction_id"}), 400

    with state_lock:
        GLOBAL_STATE["reaction_counts"][reaction_id] += 1
    return jsonify({"ok": True})


@app.post("/api/predictions")
def api_prediction():
    user = _ensure_authenticated()
    if not user:
        return jsonify({"error": "Authentication required"}), 401

    payload = request.get_json(silent=True) or {}
    option_id = payload.get("option_id")
    valid_options = {entry["id"] for entry in PREDICTION["options"]}
    if option_id not in valid_options:
        return jsonify({"error": "Invalid option_id"}), 400

    with state_lock:
        previous = GLOBAL_STATE["prediction_by_user"].get(user["id"])
        if previous:
            GLOBAL_STATE["prediction_votes"][previous] = max(
                0, GLOBAL_STATE["prediction_votes"][previous] - 1
            )
        GLOBAL_STATE["prediction_by_user"][user["id"]] = option_id
        GLOBAL_STATE["prediction_votes"][option_id] += 1
    return jsonify({"ok": True})


@app.post("/api/trivia")
def api_trivia():
    user = _ensure_authenticated()
    if not user:
        return jsonify({"error": "Authentication required"}), 401

    payload = request.get_json(silent=True) or {}
    option_id = payload.get("option_id")
    valid_options = {entry["id"] for entry in TRIVIA["options"]}
    if option_id not in valid_options:
        return jsonify({"error": "Invalid option_id"}), 400

    with state_lock:
        GLOBAL_STATE["trivia_by_user"][user["id"]] = option_id
    return jsonify({"ok": True})


@app.post("/api/player-vote")
def api_player_vote():
    user = _ensure_authenticated()
    if not user:
        return jsonify({"error": "Authentication required"}), 401

    payload = request.get_json(silent=True) or {}
    player_id = payload.get("player_id")
    valid_players = {entry["id"] for entry in PLAYER_VOTE_CANDIDATES}
    if player_id not in valid_players:
        return jsonify({"error": "Invalid player_id"}), 400

    with state_lock:
        previous = GLOBAL_STATE["player_vote_by_user"].get(user["id"])
        if previous:
            GLOBAL_STATE["player_votes"][previous] = max(0, GLOBAL_STATE["player_votes"][previous] - 1)
        GLOBAL_STATE["player_vote_by_user"][user["id"]] = player_id
        GLOBAL_STATE["player_votes"][player_id] += 1
    return jsonify({"ok": True})


@app.post("/api/chat/messages")
def api_chat_message():
    user = _ensure_authenticated()
    if not user:
        return jsonify({"error": "Authentication required"}), 401

    payload = request.get_json(silent=True) or {}
    group_id = payload.get("group_id")
    text = (payload.get("text") or "").strip()
    if not text:
        return jsonify({"error": "Message text is required"}), 400
    if len(text) > 280:
        return jsonify({"error": "Message must be under 280 chars"}), 400

    group = GLOBAL_STATE["chat_groups"].get(group_id)
    if not group or user["id"] not in group["member_ids"]:
        return jsonify({"error": "You are not a member of this group"}), 403

    message = {
        "id": f"msg-{uuid.uuid4().hex[:10]}",
        "kind": "user",
        "sender_id": user["id"],
        "sender_name": user["name"],
        "text": text,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    with state_lock:
        GLOBAL_STATE["chat_messages"][group_id].append(message)
    return jsonify({"ok": True})


@app.get("/api/health")
def api_health():
    return {
        "message": "IPL second-screen companion is running",
        "service": os.environ.get("K_SERVICE", "local"),
    }


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port, debug=True)
