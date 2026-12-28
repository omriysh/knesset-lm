# Research agent

Working, but not under active development. It answers a question by planning tool calls, running them and writing a cited answer. On the website it runs with the visitor's Gemini key and the models they chose (`agent/model_choice.py`).

## State machine

`MachineRunner` (`src/agent/runner.py`) walks a JSON graph from `machines/`. The nodes are LLM calls, tools, user input and subgraphs; edges carry conditions on shared variables. Edit the graphs with `python devtools/designer/app.py`.

- `plan_execute_agent.json`, the default, classifies the question, runs the research subgraph and formats the answer.
- `knesset_agent.json` is the older single-loop agent. Run it with `python scripts/run_web.py --machine machines/knesset_agent.json`.

## Plan-execute loop

`SubgraphAgent` (`agent/subgraph/`) is the contract between the runner and a multi-step agent. `PlanExecuteAgent` (`agent/plan_execute/`) is the generic loop, and `ResearchAgent` (`agent/research_agent/`) adds the Knesset tools and prompts.

```
plan → critic → validate → run steps in parallel → critic → write the cited answer
         └─ replan ─┘                                 └─ replan (adds steps only)
```

- Replanning after execution never changes finished steps.
- The agent can pause for the user through hooks: `plan_ready`, `cost_estimate_required` and `step_completed`.
- Every tool result is kept in the `EvidenceStore`. Models see summaries and call the `expand` pseudo-tool for a full result. The same store feeds the sources shown to the user.
- Prompts are in `plan_execute/prompts/` (generic) and `research_agent/prompts/` (Knesset).
- Limits on replans, time and tokens are the `RESEARCH_*` constants in `config.py`.

## Models

`agent/llm/` has a Google backend, and local ones through llama-server. The `*_MODEL` constants in `config.py` are defaults for runs without a visitor. Set one to `"local"` to use llama-server at `config.LLAMA_SERVER`.
