.PHONY: board validate versions eval eval-chain ci gemini-agents

validate:
	python3 scripts/validate_skills.py skills
	python3 scripts/gemini_agents.py --check
	python3 -B scripts/versions.py --check
	python3 -B -m unittest discover plugins/court-live

# The court-live page, straight from this clone: edit plugins/court-live/page/, reload.
board:
	python3 -B plugins/court-live/court_live.py down
	python3 -B plugins/court-live/court_live.py serve

# Gives a new version number to each skill or agent that changed. Run it before a commit.
versions:
	python3 -B scripts/versions.py

# Regenerates agents/*.md (Gemini CLI copies) from global/agents/*.md.
gemini-agents:
	python3 scripts/gemini_agents.py

# Runs claude plugin eval for every skill that has its own evals/ directory
# (skills/<name>/evals/case.yaml or prompt.md + graders/*.md).
eval:
	@set -e; \
	for d in skills/*/; do \
		name=$$(basename "$$d"); \
		if [ -d "skills/$$name/evals" ]; then \
			echo "== eval: $$name =="; \
			claude plugin eval "skills/$$name"; \
		fi; \
	done

# Cross-skill cases in evals/ (not run by `make eval` or CI). Costs money.
eval-chain:
	scripts/eval_skill_chain.sh --runs 3 --model sonnet --max-cost-usd 3

ci: validate eval
