import json
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from dataclasses import asdict

from flask import Flask, jsonify, request
from decorators.request_log import request_log
from singleton.requests import Requests
from builders.calories_response import CaloriesResponseBuilder
from factories.records import (
    burned_calories, create_activity_logged, create_activity_record,
    create_activity_records, create_activity_request, create_activity_response,
    create_calories_log, create_error, create_log_records, create_log_request,
    create_log_response, create_log_row, create_macros_query, create_notice_records,
    create_period_request, create_request_stats_response, create_targets_response,
    create_user_profile_response, create_user_records, create_user_request,
    create_weekly_goal_reached, records_to_dict,
)
from models.const import ACTIVITY_FOR_API, CAL_PER_HOUR, LIFESTYLE_ACTIVITY, MIN_CAL_PER_WEEK
from models.enums import ActivityLevel, Gender, Period

app = Flask(__name__)

REQUESTS = Requests.get_instance()


@app.route("/log", methods=["POST"])
@request_log
def log_activity():
    return _log_activity()

def _log_activity():
    print("got a log request")
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify({"error": "body must be a json object"}), 400

    activity_type = body.get("type")
    minutes = body.get("minutes")
    if activity_type is None or minutes is None:
        return jsonify({"error": "type and minutes are required"}), 400

    try:
        minutes = float(minutes)
    except (TypeError, ValueError):
        return jsonify({"error": "minutes must be a number"}), 400

    if minutes <= 0:
        return jsonify({"error": "minutes must be greater than 0"}), 400

    if minutes == int(minutes):
        minutes = int(minutes)

    incoming = create_log_request({"type": activity_type, "minutes": minutes})
    activity_type, minutes = incoming.type, incoming.minutes

    activities_file = open("data/activities.json", "r")
    activities = records_to_dict(create_activity_records(json.loads(activities_file.read())))
    activities_file.close()

    found = None
    for row in activities:
        if row["name"] == activity_type:
            found = row
            break

    if found is None:
        return jsonify({"error": "unknown activity"}), 400

    calories = burned_calories(found[CAL_PER_HOUR], minutes)

    try:
        logs_file = open("data/logs.json", "r")
        logs = records_to_dict(create_log_records(json.loads(logs_file.read())))
        logs_file.close()
    except Exception as err:
        print("could not read logs", err)
        logs = []

    entry_model = create_log_row(activity_type, minutes, datetime.now().strftime("%Y-%m-%dT%H:%M:%S"))
    entry = asdict(entry_model)
    logs.append(entry)

    out = open("data/logs.json", "w")
    out.write(json.dumps(logs, indent=2))
    out.close()

    print("saved", entry, "burned", calories)

    week_start = datetime.now() - timedelta(days=7)
    week_total = 0
    for item in logs:
        when = datetime.strptime(item["logged_at"], "%Y-%m-%dT%H:%M:%S")
        if when < week_start or when > datetime.now():
            continue
        activities_file = open("data/activities.json", "r")
        catalog = records_to_dict(create_activity_records(json.loads(activities_file.read())))
        activities_file.close()
        per_hour = None
        for row in catalog:
            if row["name"] == item["type"]:
                per_hour = row["calories_per_60_min"]
                break
        if per_hour is None:
            continue
        week_total = week_total + burned_calories(per_hour, item["minutes"])

    try:
        notices_file = open("data/notices.json", "r")
        notices = json.loads(notices_file.read())
        notices_file.close()
    except Exception as err:
        print("could not read notices", err)
        notices = []

    notices.append(asdict(create_activity_logged(entry["type"], entry["minutes"], calories, entry["logged_at"])))
    if week_total >= 500:
        notices.append(asdict(create_weekly_goal_reached(week_total, entry["logged_at"])))
        print("weekly goal reached", week_total)

    notices_out = open("data/notices.json", "w")
    notices_out.write(json.dumps(notices, indent=2))
    notices_out.close()

    response = create_log_response(entry_model, calories, week_total)
    return jsonify(asdict(response)), 201


@app.route("/log/undo", methods=["POST"])
def undo_log():
    started = datetime.now()
    REQUESTS["count"] = REQUESTS["count"] + 1
    REQUESTS["last_path"] = request.path
    try:
        print("undo last log")
        try:
            logs_file = open("data/logs.json", "r")
            logs = json.loads(logs_file.read())
            logs_file.close()
        except Exception as err:
            print("could not read logs", err)
            logs = []

        if len(logs) == 0:
            return jsonify({"error": "nothing to undo"}), 400

        removed = logs.pop()
        removed_model = create_log_records([removed])[0]
        out = open("data/logs.json", "w")
        out.write(json.dumps(logs, indent=2))
        out.close()
        print("undid", removed)
        return jsonify(asdict(removed_model)), 200
    finally:
        REQUESTS["last_seconds"] = (datetime.now() - started).total_seconds()
        print("request", REQUESTS["count"], request.path, REQUESTS["last_seconds"])


@app.route("/notices", methods=["GET"])
def list_notices():
    started = datetime.now()
    REQUESTS["count"] = REQUESTS["count"] + 1
    REQUESTS["last_path"] = request.path
    try:
        print("got a notices request")
        try:
            notices_file = open("data/notices.json", "r")
            notices = json.loads(notices_file.read())
            notices_file.close()
        except Exception as err:
            print("could not read notices", err)
            notices = []
        return jsonify(records_to_dict(create_notice_records(notices)))
    finally:
        REQUESTS["last_seconds"] = (datetime.now() - started).total_seconds()
        print("request", REQUESTS["count"], request.path, REQUESTS["last_seconds"])

        
@app.route("/stats", methods=["GET"])
def stats():
    started = datetime.now()
    REQUESTS.count += 1
    REQUESTS.last_path = request.path

    try:
        print("got a stats request")
        return jsonify(asdict(create_request_stats_response(REQUESTS)))
    finally:
        REQUESTS.last_seconds = (datetime.now() - started).total_seconds()
        print("request", REQUESTS.count, request.path, REQUESTS.last_seconds)


@app.route("/activities", methods=["GET"])
def list_activities():
    started = datetime.now()
    REQUESTS["count"] = REQUESTS["count"] + 1
    REQUESTS["last_path"] = request.path
    try:
        print("got an activities list request")
        activities_file = open("data/activities.json", "r")
        activities = records_to_dict(create_activity_records(json.loads(activities_file.read())))
        activities_file.close()
        return jsonify(records_to_dict([create_activity_response(row) for row in create_activity_records(activities)]))
    finally:
        REQUESTS["last_seconds"] = (datetime.now() - started).total_seconds()
        print("request", REQUESTS["count"], request.path, REQUESTS["last_seconds"])


@app.route("/activities", methods=["POST"])
def add_activity():
    started = datetime.now()
    REQUESTS["count"] = REQUESTS["count"] + 1
    REQUESTS["last_path"] = request.path
    try:
        return _add_activity()
    finally:
        REQUESTS["last_seconds"] = (datetime.now() - started).total_seconds()
        print("request", REQUESTS["count"], request.path, REQUESTS["last_seconds"])


def _add_activity():
    print("got an add activity request")
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify({"error": "body must be a json object"}), 400

    name = body.get("name")
    calories_per_60_min = body.get("calories_per_60_min")
    if name is None or calories_per_60_min is None:
        return jsonify({"error": "name and calories_per_60_min are required"}), 400

    if not isinstance(name, str) or name.strip() == "":
        return jsonify({"error": "name must be a non-empty string"}), 400

    name = name.strip()

    try:
        calories_per_60_min = float(calories_per_60_min)
    except (TypeError, ValueError):
        return jsonify({"error": "calories_per_60_min must be a number"}), 400

    if calories_per_60_min <= 0:
        return jsonify({"error": "calories_per_60_min must be greater than 0"}), 400

    if calories_per_60_min == int(calories_per_60_min):
        calories_per_60_min = int(calories_per_60_min)

    incoming = create_activity_request({"name": name, "calories_per_60_min": calories_per_60_min})
    name, calories_per_60_min = incoming.name, incoming.calories_per_60_min

    activities_file = open("data/activities.json", "r")
    activities = json.loads(activities_file.read())
    activities_file.close()

    for row in activities:
        if row["name"] == name:
            return jsonify({"error": "activity already exists"}), 400

    entry_model = create_activity_record(name, calories_per_60_min)
    entry = asdict(entry_model)
    activities.append(entry)

    out = open("data/activities.json", "w")
    out.write(json.dumps(activities, indent=2))
    out.close()

    print("saved activity", entry)
    return jsonify(asdict(create_activity_response(entry_model))), 201


@app.route("/calories", methods=["GET"])
def calories():
    started = datetime.now()
    REQUESTS["count"] = REQUESTS["count"] + 1
    REQUESTS["last_path"] = request.path
    try:
        return _calories()
    finally:
        REQUESTS["last_seconds"] = (datetime.now() - started).total_seconds()
        print("request", REQUESTS["count"], request.path, REQUESTS["last_seconds"])


def _calories():
    print("got a calories request", request.args)
    period_value = request.args.get("period")
    try:
        incoming = create_period_request(period_value)
    except (ValueError, TypeError):
        return jsonify(asdict(create_error("period must be day, week or month"))), 400
    period = incoming.period.value
    now = datetime.now()

    if period == "day":
        start = now - timedelta(days=1)
    elif period == "week":
        start = now - timedelta(days=7)
    elif period == "month":
        start = now - timedelta(days=30)
    try:
        logs_file = open("data/logs.json", "r")
        logs = create_log_records(json.loads(logs_file.read()))
        logs_file.close()
    except Exception as err:
        print("could not read logs", err)
        logs = []

    total = 0
    matched = []
    for item in logs:
        when = datetime.strptime(item.logged_at, "%Y-%m-%dT%H:%M:%S")
        if when < start or when > now:
            continue

        activities_file = open("data/activities.json", "r")
        activities = records_to_dict(create_activity_records(json.loads(activities_file.read())))
        activities_file.close()

        per_hour = None
        for row in activities:
            if row["name"] == item.type:
                per_hour = row["calories_per_60_min"]
                break

        if per_hour is None:
            print("skipping unknown activity", item.type)
            continue

        burned = burned_calories(per_hour, item.minutes)
        total = total + burned
        matched.append(create_calories_log(item, burned))

    builder = CaloriesResponseBuilder()
    builder.set_window(incoming.period, start, now)
    builder.add_totals(total, len(matched))
    builder.add_logs(matched)
    return jsonify(builder.get_result().to_dict())


@app.route("/user", methods=["POST"])
def save_user():
    started = datetime.now()
    REQUESTS["count"] = REQUESTS["count"] + 1
    REQUESTS["last_path"] = request.path
    try:
        return _save_user()
    finally:
        REQUESTS["last_seconds"] = (datetime.now() - started).total_seconds()
        print("request", REQUESTS["count"], request.path, REQUESTS["last_seconds"])


def _save_user():
    print("got a save user request", request.args)
    age = request.args.get("age")
    gender = request.args.get("gender")
    weight_kg = request.args.get("weight_kg")
    height_cm = request.args.get("height_cm")
    goal = request.args.get("goal")

    if (
        age is None
        or gender is None
        or weight_kg is None
        or height_cm is None
        or goal is None
    ):
        return jsonify(
            {"error": "age, gender, weight_kg, height_cm and goal are required"}
        ), 400

    try:
        age = float(age)
        weight_kg = float(weight_kg)
        height_cm = float(height_cm)
    except (TypeError, ValueError):
        return jsonify({"error": "age, weight_kg and height_cm must be numbers"}), 400

    if age <= 0 or weight_kg <= 0 or height_cm <= 0:
        return jsonify(
            {"error": "age, weight_kg and height_cm must be greater than 0"}
        ), 400

    if age == int(age):
        age = int(age)
    if weight_kg == int(weight_kg):
        weight_kg = int(weight_kg)
    if height_cm == int(height_cm):
        height_cm = int(height_cm)

    gender = gender.strip().lower()
    if gender not in ("male", "female"):
        return jsonify({"error": "gender must be male or female"}), 400

    goal = goal.strip().lower()
    if goal not in ("lose", "maintain", "gain"):
        return jsonify({"error": "goal must be lose, maintain or gain"}), 400

    incoming = create_user_request({
        "age": age, "gender": gender, "weight_kg": weight_kg,
        "height_cm": height_cm, "goal": goal,
    })
    saved = asdict(incoming)

    out = open("data/user.json", "w")
    out.write(json.dumps(saved, indent=2))
    out.close()

    print("saved user", saved)
    return jsonify(asdict(create_user_profile_response(incoming))), 200


@app.route("/targets", methods=["GET"])
def daily_targets():
    started = datetime.now()
    REQUESTS["count"] = REQUESTS["count"] + 1
    REQUESTS["last_path"] = request.path
    try:
        return _daily_targets()
    finally:
        REQUESTS["last_seconds"] = (datetime.now() - started).total_seconds()
        print("request", REQUESTS["count"], request.path, REQUESTS["last_seconds"])


def _daily_targets():
    print("got a targets request", request.args)
    period_value = request.args.get("period")
    try:
        incoming = create_period_request(period_value)
    except (ValueError, TypeError):
        return jsonify(asdict(create_error("period must be day, week or month"))), 400
    period = incoming.period.value
    now = datetime.now()

    if period == "day":
        start = now - timedelta(days=1)
    elif period == "week":
        start = now - timedelta(days=7)
    elif period == "month":
        start = now - timedelta(days=30)
    try:
        user_file = open("data/user.json", "r")
        user_rows = create_user_records(json.loads(user_file.read()))
        user = asdict(user_rows[0])
        user_file.close()
    except Exception as err:
        print("could not read user", err)
        return jsonify({"error": "user is not saved"}), 400

    if (
        "age" not in user
        or "gender" not in user
        or "weight_kg" not in user
        or "height_cm" not in user
        or "goal" not in user
    ):
        return jsonify({"error": "saved user is missing details"}), 400

    gender = user["gender"]
    if gender not in ("male", "female"):
        return jsonify({"error": "saved user gender is not supported"}), 400

    try:
        logs_file = open("data/logs.json", "r")
        logs = create_log_records(json.loads(logs_file.read()))
        logs_file.close()
    except Exception as err:
        print("could not read logs", err)
        logs = []

    total = 0
    for item in logs:
        when = datetime.strptime(item.logged_at, "%Y-%m-%dT%H:%M:%S")
        if when < start or when > now:
            continue

        activities_file = open("data/activities.json", "r")
        activities = records_to_dict(create_activity_records(json.loads(activities_file.read())))
        activities_file.close()

        per_hour = None
        for row in activities:
            if row["name"] == item.type:
                per_hour = row["calories_per_60_min"]
                break

        if per_hour is None:
            print("skipping unknown activity", item.type)
            continue

        burned = burned_calories(per_hour, item.minutes)
        total = total + burned

    if period == "day":
        weekly_calories = total * 7
    elif period == "week":
        weekly_calories = total
    else:
        weekly_calories = int(round(total * 7 / 30))

    gender_enum = Gender(gender)
    level = ActivityLevel.NOT_ACTIVE
    for candidate in ActivityLevel:
        band = LIFESTYLE_ACTIVITY[candidate][gender_enum]
        if weekly_calories >= band[MIN_CAL_PER_WEEK]:
            level = candidate

    api_activity = ACTIVITY_FOR_API[level]
    macros_query = create_macros_query(user_rows[0], api_activity)
    query = urllib.parse.urlencode(asdict(macros_query))
    url = "https://calorieapiadmin.com/api/v1/public/calc/macros?" + query
    print("calling", url)

    try:
        outgoing = urllib.request.Request(
            url, headers={"User-Agent": "calorie-lab/1.0"}
        )
        remote = urllib.request.urlopen(outgoing, timeout=10)
        payload = json.loads(remote.read().decode())
        remote.close()
    except Exception as err:
        print("macros api failed", err)
        return jsonify({"error": "could not load daily targets"}), 502

    response = create_targets_response(incoming.period, total, weekly_calories, level.value, api_activity, payload)
    return jsonify(asdict(response))


if __name__ == "__main__":
    app.run(debug=True, port=5000)
