# Personal Savings Tracker

Set financial goals and track progress toward savings targets. Data is stored in `savings.json` next to the code. Use it from the command line or from the web app below.

## Web app

```bash
cd personal-savings-tracker
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000 in your browser. The web app covers savings goals and deposits, with a progress bar per goal and overall savings stats.
 Set the `PORT` environment variable to run on a different port.

## Requirements

- Python 3.12+
- Flask (for the web app only; see `requirements.txt`)

## Command line

```bash
cd personal-savings-tracker
python3 savings.py --help
```

### Savings goals

```bash
python3 savings.py add-goal --name <name> --target <target>
python3 savings.py list-goals
python3 savings.py edit-goal 1 --name <new-value>
python3 savings.py delete-goal 1
```

### Deposits

```bash
python3 savings.py add-deposit --goal-id <goal_id> --amount <amount> --date <date>
python3 savings.py list-deposits
python3 savings.py edit-deposit 1 --goal-id <new-value>
python3 savings.py delete-deposit 1
```

## Tests

```bash
python -m pytest tests/ -q
```

## Data

Records are saved in `savings.json` in this folder.
