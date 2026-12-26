# architecure_design_patterns_python

A small calorie app for the architecture and design-patterns labs. One Python file stores activities, workout logs, and a user profile in local JSON files, then asks a public macros service for daily diet targets.

## What you can achieve

The app calculates calories from an activity and how long you do it. A session of running, walking, or any other saved activity becomes a number of calories burned, and those sessions can be added up for the last day, week, or month.

That is enough for a few real uses:

- Check how many calories a workout burns before or after you do it.
- Keep a log of sessions, drop the last one if it was entered by mistake, and see whether the week has passed a 500 kcal exercise notice.
- Add a sport that is not in the starter list, with its own calories per hour.
- Save age, gender, weight, height, and a goal to lose, maintain, or gain weight.
- Turn that profile and the recent workouts into daily targets for calories, protein, carbohydrates, and fat.

Together, this is a small activity log that connects what you did with what you might eat.

## Current architecture

The diagram shows the Factory Method products and creators, the calories-response Builder, the request-statistics Singleton and Decorator, the CaloriesAppFacade and its adapters, and the BusinessRulesService with its strategies and commands.

```mermaid
graph TB
    client[HTTP client]
    decorator[decorators/request_log.py]
    singleton[singleton/requests.py - Requests]

    subgraph Handlers
        getAct[GET activities]
        postAct[POST activities]
        postLog[POST log]
        undo[POST undo]
        getNotes[GET notices]
        getCal[GET calories]
        postUser[POST user]
        stats[GET stats]
        targets[GET targets]
    end

    subgraph Construction
        factories[factories/records.py]
        builder[builders/calories_response.py]
        facade[facades/calories_app_facade.py]
        database[adapters/database_adapter.py]
        adapter[adapters/macros_adapter.py]
        rules[BusinessRulesService]
        macros[Macros API]
        models[models/data.py]
        enums[models/enums.py]
        constants[models/const.py]
        strategies[rules/strategies.py]
        commands[rules/commands.py]
    end

    client --> Handlers
    client --> decorator
    decorator --> singleton
    stats --> singleton
    Handlers --> factories
    factories --> models
    models --> enums
    getCal --> builder
    builder --> models
    postLog --> rules
    undo --> rules
    getCal --> rules
    targets --> rules
    postLog --> facade
    undo --> facade
    getCal --> facade
    targets --> facade
    rules --> strategies
    rules --> commands
    rules --> constants
    facade --> database
    facade --> adapter
    facade --> factories
    adapter --> macros
    getAct -->|reads| a1[activities.json]
    postAct -->|writes| a2[activities.json]
    getNotes -->|reads| notes2[notices.json]
    postUser -->|writes| user1[user.json]
    facade -->|reads and writes| user2[user.json]
    facade -->|reads and writes| logs4[logs.json]
    facade -->|reads| a5[activities.json]
    facade -->|reads and writes| notes1[notices.json]
    Handlers -->|request statistics| singleton
```

## What it does

Ten activities in `data/activities.json` each have calories burned per 60 minutes. A logged session stores the activity name, the minutes, and the time in `data/logs.json`. Burned calories are `round(calories_per_60_min * minutes / 60)` and are calculated when needed, not stored on the log.

`data/user.json` holds one profile: age, gender, weight, height, and a goal of `lose`, `maintain`, or `gain`. Saving again replaces that profile.

`GET /targets` validates the request and coordinates `BusinessRulesService` with `CaloriesAppFacade`. The service selects the period strategy, sums the supplied activity and log records, scales the total to a week, and selects the lifestyle using `LIFESTYLE_ACTIVITY`. `CaloriesAppFacade` obtains records through `DatabaseAdapter` and asks `MacrosAdapter` for daily targets. The database adapter hides JSON file access; the macros adapter translates the app's lifestyle enum to the remote API activity name, builds the HTTP request with its required User-Agent, and translates remote failures into an application-level error.

| Lifestyle in this app | Value sent to the calculator |
|---|---|
| not active | sedentary |
| little activity | lightly_active |
| moderate | moderately_active |
| active | very_active |
| very active | extra_active |

The sample sessions in `data/logs.json` are dated around 10 October 2026. A short workout week stays under every lifestyle minimum, so the diet call uses `not active`.

## Setup

Use Python 3.9 or newer. Run these commands from the project root. The JSON paths are relative to that directory.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

`requirements.txt` installs Flask, which runs the app, and Ruff, which checks and formats the Python files. The app listens on `http://127.0.0.1:5000`. On macOS, port 5000 is sometimes taken by AirPlay. If startup fails, change the port at the bottom of `app.py`.

In Cursor or VS Code, saving a Python file formats it and applies Ruff fixes. That behavior comes from `.vscode/settings.json`. Install the Ruff extension (`charliermarsh.ruff`) if the editor does not format on save. The rules are in `pyproject.toml`: line length 88, and the `E`, `F`, and `I` checks. `test_e2e.py` is allowed to import `app` after it changes directory.

From the activated virtual environment you can run the same checks by hand:

```bash
ruff check .
ruff format .
```

## Requests

On macOS and Linux, use the commands in each first block. On Windows, open PowerShell and use the second block. PowerShell names `curl` something else, so the Windows commands call `curl.exe`.

Save a profile.

macOS and Linux:

```bash
curl -X POST 'http://127.0.0.1:5000/user?age=28&gender=male&weight_kg=80&height_cm=178&goal=maintain'
```

Windows (PowerShell):

```powershell
curl.exe -X POST "http://127.0.0.1:5000/user?age=28&gender=male&weight_kg=80&height_cm=178&goal=maintain"
```

List activities.

macOS and Linux:

```bash
curl http://127.0.0.1:5000/activities
```

Windows (PowerShell):

```powershell
curl.exe http://127.0.0.1:5000/activities
```

Add an activity.

macOS and Linux:

```bash
curl -X POST http://127.0.0.1:5000/activities \
  -H 'Content-Type: application/json' \
  -d '{"name": "boxing", "calories_per_60_min": 540}'
```

Windows (PowerShell):

```powershell
curl.exe -X POST http://127.0.0.1:5000/activities `
  -H "Content-Type: application/json" `
  -d '{"name": "boxing", "calories_per_60_min": 540}'
```

Log a session.

macOS and Linux:

```bash
curl -X POST http://127.0.0.1:5000/log \
  -H 'Content-Type: application/json' \
  -d '{"type": "running", "minutes": 30}'
```

Windows (PowerShell):

```powershell
curl.exe -X POST http://127.0.0.1:5000/log `
  -H "Content-Type: application/json" `
  -d '{"type": "running", "minutes": 30}'
```

Read notices.

macOS and Linux:

```bash
curl http://127.0.0.1:5000/notices
```

Windows (PowerShell):

```powershell
curl.exe http://127.0.0.1:5000/notices
```

Undo the last log.

macOS and Linux:

```bash
curl -X POST http://127.0.0.1:5000/log/undo
```

Windows (PowerShell):

```powershell
curl.exe -X POST http://127.0.0.1:5000/log/undo
```

Calories burned in the last day, week, or month.

macOS and Linux:

```bash
curl 'http://127.0.0.1:5000/calories?period=day'
```

Windows (PowerShell):

```powershell
curl.exe "http://127.0.0.1:5000/calories?period=day"
```

macOS and Linux:

```bash
curl 'http://127.0.0.1:5000/calories?period=week'
```

Windows (PowerShell):

```powershell
curl.exe "http://127.0.0.1:5000/calories?period=week"
```

macOS and Linux:

```bash
curl 'http://127.0.0.1:5000/calories?period=month'
```

Windows (PowerShell):

```powershell
curl.exe "http://127.0.0.1:5000/calories?period=month"
```

Daily diet targets for the same periods. A profile must already be saved.

macOS and Linux:

```bash
curl 'http://127.0.0.1:5000/targets?period=day'
```

Windows (PowerShell):

```powershell
curl.exe "http://127.0.0.1:5000/targets?period=day"
```

macOS and Linux:

```bash
curl 'http://127.0.0.1:5000/targets?period=week'
```

Windows (PowerShell):

```powershell
curl.exe "http://127.0.0.1:5000/targets?period=week"
```

macOS and Linux:

```bash
curl 'http://127.0.0.1:5000/targets?period=month'
```

Windows (PowerShell):

```powershell
curl.exe "http://127.0.0.1:5000/targets?period=month"
```

Request counter.

macOS and Linux:

```bash
curl http://127.0.0.1:5000/stats
```

Windows (PowerShell):

```powershell
curl.exe http://127.0.0.1:5000/stats
```

## Test

The end-to-end test calls every endpoint, including invalid input, calorie windows, notices, undo, and diet targets from the live macros service. It restores the sample JSON files afterward.

```bash
source .venv/bin/activate
python -m unittest test_e2e.py -v
```

## Class 3 design-pattern responsibilities

Handlers own HTTP concerns: reading query parameters or JSON bodies, validating values, selecting the relevant records, and choosing which factory or builder step to call. They do not construct dataclass products by filling their fields directly. `factories/records.py` creates complete request, response, and persisted-record objects; `asdict` is used at the JSON and HTTP boundaries.

`CaloriesResponseBuilder` stores the response window, aggregate totals/count, and the already-selected calorie log entries. It does not decide which logs belong inside the requested period. The `/calories` handler remains the director: it validates the period, selects matching logs, calculates totals, supplies those parts to a fresh builder, and serializes the finished response. A new builder is created for every request so unfinished state cannot leak between responses.

The `GET /targets` route continues to use `create_targets_response`; it does not use the calories builder. The Class 2 `request_log` decorator and `Requests` singleton remain in the project.


## Class 4 design-pattern responsibilities

`CaloriesAppFacade` coordinates the GET /targets integrations. It obtains the saved profile and workout records through `DatabaseAdapter` and requests diet targets through `MacrosAdapter`. The period, calorie, weekly-scaling, and lifestyle rules now belong to `BusinessRulesService`, not the facade.

`MacrosAdapter` is the boundary to the external macros API. It maps the app's `ActivityLevel` values through `ACTIVITY_FOR_API`, creates the remote query, supplies the User-Agent, calls the service, and validates the returned JSON. The facade and route do not know the remote URL or HTTP header.

The adapter and facade have separate responsibilities: the adapter translates between interfaces; the facade coordinates the application's subsystem objects. Invalid periods or missing profiles return 400, while a macros-service failure returns 502.


## Class 5 business-rules responsibilities

`BusinessRulesService` owns period selection, calorie summing, weekly scaling, lifestyle selection, calorie calculation, and notice creation. It receives activity and log lists from the route; it does not open files, call the facade, or choose HTTP status codes.

The period strategies each implement window(now) and weekly(total): day covers 24 hours and multiplies by seven, week covers seven days and leaves the total unchanged, and month covers 30 days and scales by 7/30. The route asks the service for a window rather than repeating period-specific branches.

`LogSessionCommand` appends a log row, calculates the current weekly total, and adds the appropriate notices. `UndoLogCommand` removes the last log row. Both commands mutate only the lists passed to them; the route uses `CaloriesAppFacade` to save the returned lists.

The 500 kcal rule is not the State pattern. It is a threshold checked during each log operation. No state object persists or changes behaviour across requests, and undo deliberately leaves notices unchanged.
