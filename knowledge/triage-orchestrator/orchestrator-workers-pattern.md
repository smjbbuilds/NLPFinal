# The orchestrator-workers pattern

Source:
- https://www.anthropic.com/engineering/building-effective-agents ("Building effective agents", published Dec 19, 2024)
- https://www.anthropic.com/engineering/multi-agent-research-system ("How we built our multi-agent research system", published Jun 13, 2025)

Fetched: 2026-12-04. (The 2024 post itself notes that much of its tooling landscape has changed;
the patterns below are still the reference vocabulary.)

## Definitions (Building Effective Agents)

- **Workflows**: LLMs and tools orchestrated through predefined code paths.
- **Agents**: LLMs dynamically direct their own processes and tool usage.
- Start with the simplest solution; "consider adding complexity only when it demonstrably
  improves outcomes." Agentic systems trade latency and cost for task performance.

Related workflow patterns:
- **Prompt chaining**: fixed sequence of steps, optional programmatic "gates" between steps.
- **Routing**: classify input, send to a specialized follow-up.
- **Parallelization**: *sectioning* (independent subtasks in parallel) or *voting* (same task
  several times for diverse outputs / higher confidence).
- **Orchestrator-workers**: "a central LLM dynamically breaks down tasks, delegates them to
  worker LLMs, and synthesizes their results."
- **Evaluator-optimizer**: one LLM generates, another evaluates and gives feedback in a loop;
  good fit when there are clear evaluation criteria.

## When orchestrator-workers fits

"Well-suited for complex tasks where you can't predict the subtasks needed." Unlike
parallelization, subtasks are not predefined; the orchestrator decides them from the input.
Examples given: coding changes across many files; search across many sources.

## When multi-agent pays off (research system post)

- Multi-agent excels at **breadth-first** work with multiple independent directions.
  Lead Opus 4 + Sonnet 4 subagents beat single-agent Opus 4 by 90.2% on their internal eval.
- Token usage alone explained 80% of performance variance on BrowseComp; multi-agent works
  mainly because it spends enough tokens in separate context windows.
- Cost: agents use ~4x the tokens of chat; multi-agent systems ~15x.
- Poor fit: domains needing shared context or many inter-agent dependencies. "Most coding tasks
  involve fewer truly parallelizable tasks than research."

## How to brief workers ("Teach the orchestrator how to delegate")

Each subagent needs: **an objective, an output format, guidance on the tools and sources to use,
and clear task boundaries.** Short vague briefs ("research the semiconductor shortage") caused
duplicated work and gaps.

## Effort scaling

Agents misjudge effort, so embed explicit rules in the lead prompt:
- simple fact-finding: 1 agent, 3-10 tool calls;
- direct comparisons: 2-4 subagents, 10-15 calls each;
- complex research: 10+ subagents with clearly divided responsibilities.
Over-investing in simple queries was a common early failure.

## Other lessons for the lead agent

- **Parallelism**: lead spins up 3-5 subagents in parallel; subagents use 3+ tools in parallel;
  cut research time by up to 90% on complex queries.
- **Think first**: lead uses thinking to plan, choose tools, size the task, define roles.
- **Start wide, then narrow**.
- **Persist the plan** (they save it to memory because context can be truncated).
- **Artifacts over telephone**: let subagents write outputs to a filesystem and pass back
  lightweight references, reducing information loss and token overhead.
- **Emergent behavior**: small lead-prompt changes alter subagent behavior; good prompts are
  "frameworks for collaboration" defining division of labor and effort budgets.
- **Synchronous bottleneck**: waiting for each batch is simpler but blocks on the slowest worker.

## Verifying worker output

- Agents need "ground truth" from the environment at each step (tool results, code execution).
- Coding agents work well because "code solutions are verifiable through automated tests."
- Evaluate end state, not process: for state-mutating agents, check whether the correct final
  state was reached, with discrete checkpoints.
- LLM-as-judge with a rubric (accuracy, completeness, source quality, tool efficiency); a single
  judge prompt with 0.0-1.0 scores plus pass/fail was most consistent.
- Start evals immediately with ~20 realistic cases; human testing still catches what evals miss.
- Errors compound: resume from checkpoints rather than restarting; tell the agent when a tool fails.

## Applying it here (PROJECT-SPECIFIC interpretation)

- Our delivery is mostly a **chain** (data -> NLP -> build -> Pyodide -> UI -> Netlify -> QA);
  parallelize only independent pieces (e.g. nltk-expert and spacy-expert design reviews, or
  frontend mockups while build artifacts are specified).
- Require every worker to end with a runnable check and file paths of artifacts written.
- Use `qa-engineer` as a fresh reviewer (evaluator) of other workers' output.

## Gotchas

- Do not default to multi-agent: simple tasks done by one agent are cheaper and often faster.
- Vague briefs cause duplicate work; always state boundaries and output format.
- Integration is the orchestrator's job: reconcile conflicts between workers explicitly.
