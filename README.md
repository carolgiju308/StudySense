# StudySense — Intelligent Study Planner

A beginner-friendly Flask application that helps students organize study tasks, track deadlines, and decide what to work on next.

## Features
- Add and delete study tasks
- Mark tasks complete or pending
- Dashboard with task counts, estimated remaining hours, and completion progress
- Deadline and overdue tracking
- Seven-day deadline agenda
- Explainable priority score based on urgency, importance, and estimated workload
- SQLite persistence (tasks remain saved locally)

## Priority calculation
`score = 0.40 * urgency + 0.35 * importance + 0.25 * workload`

Each component is scaled from 0 to 100. Priority bands: High >= 70, Medium >= 40, otherwise Low. This is a transparent rule-based heuristic, not a trained AI model and not a guarantee of the best study order.

## Run on Windows
1. Open this folder in VS Code.
2. In the terminal, run `python -m pip install -r requirements.txt`.
3. Run `python app.py`.
4. Open `http://127.0.0.1:5000` in your browser.

The SQLite database `studysense.db` is created automatically on first run.

## Notes
- This starter version stores tasks locally in SQLite.
- The seven-day agenda displays tasks on their deadline date; it does not yet allocate sessions across available free time.
- For local development only. Before public deployment, replace the development secret key, disable debug mode, add CSRF protection, and configure production hosting.
