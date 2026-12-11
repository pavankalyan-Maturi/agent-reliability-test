# Unedited terminal recording of a live run, made by GitHub Actions with vhs.
Output docs/demo-recording.mp4

Set Shell "bash"
Set FontSize 15
Set Width 1400
Set Height 900
Set TypingSpeed 35ms
Set Padding 20

Type "# Agent reliability test: same tasks, several runs, graded by the database" Enter
Sleep 1s
Type "uv run pytest -q" Enter
Wait+Screen@120s /passed/
Sleep 3s
Type "clear" Enter
Type "# Live run: 4 tasks x 3 runs on Claude Haiku 5.5" Enter
Type "uv run python -m reliability.run --model claude-haiku-5-5 --runs 3 --tasks T01,T05,T06,T13 --out results/live-demo.jsonl" Enter
Wait+Screen@300s /runs passed/
Sleep 4s
Type "clear" Enter
Type "# Full experiment: 30 tasks x 8 runs" Enter
Type "uv run python -m reliability.summary results/claude-haiku-5-5.jsonl" Enter
Wait+Screen@60s /Tokens/
Sleep 12s
