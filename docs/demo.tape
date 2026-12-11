# One continuous terminal recording, made by GitHub Actions with vhs. Not edited.
Output docs/demo-recording.mp4

Set Shell "bash"
Set FontSize 15
Set Width 1500
Set Height 1000
Set TypingSpeed 30ms
Set Padding 24

Type "# Agent reliability test: 30 refund requests, graded by the final database state" Enter
Type "uv run pytest -q" Enter
Wait+Screen@180s /passed in/
Sleep 3s
Type "clear" Enter
Type "# Measured: realistic suite on Claude Haiku 4.5 (older model)" Enter
Type "uv run python -m reliability.summary results/realistic-claude-haiku-4-5.jsonl" Enter
Wait+Screen@60s /Tokens/
Sleep 10s
Type "clear" Enter
Type "# Same 30 tasks on Claude Haiku 5.5 (current model)" Enter
Type "uv run python -m reliability.summary results/realistic-claude-haiku-5-5.jsonl" Enter
Wait+Screen@60s /Tokens/
Sleep 8s
Type "clear" Enter
Type "# Read the failures: a vacuum delivered 91 days ago (faulty-item window is 90 days)" Enter
Type "uv run python -m reliability.show results/realistic-claude-haiku-4-5.jsonl R16" Enter
Wait+Screen@60s /Grade:/
Sleep 8s
Type "uv run python -m reliability.show results/realistic-claude-haiku-5-5.jsonl R16" Enter
Wait+Screen@60s /Grade: PASS/
Sleep 10s
