# Models and Effort

This table sets the model and effort for each situation. Rules and skills that start a subagent, like the pre-commit reviews in the `pre-commit-reviews` skill and the reviews in the `reviewing-prs` skill, take their model and effort from it. Never use Haiku for anything.

| Situation | Model | Effort |
|---|---|---|
| The main session: forming a plan with me, conversation, debugging, implementing small changes | Opus | the `settings.json` default |
| Reviewing the plan, once the architecture overview from the `Planning Workflow` section of `~/CLAUDE.md` is written | Opus subagent | `high` |
| Implementing a plan's tasks, when the work is long enough to split between subagents | Sonnet subagent | `medium` |
| Finding files, symbols, and callers; reading a ticket, PRD, or log and reporting what it says; running a test suite and reporting the failures | Sonnet subagent | `medium` |
| A mechanical edit repeated across many files once I've settled the pattern; scaffolding from an example that already exists in the repo | Sonnet subagent | `medium` |
| Drafting prose a client or my team will read, unless it describes a vulnerability or an unreleased security fix, which goes to the Opus subagent row that starts with "Debugging in a subagent" | Sonnet subagent | `medium` |
| Debugging in a subagent when the cause isn't obvious yet; drafting prose that describes a vulnerability or an unreleased security fix; reviewing code outside the pre-commit reviews; any decision or change that's expensive to reverse, including inside a plan's task; any task that could touch security-related code or config, including inside a plan's task | Opus subagent | `medium` |
| The pre-commit code review (`code-review` skill) | the skill's own subagents | `high` |
| The pre-commit instruction review | Opus subagent | `high` |
| The full pre-commit security review | Fable subagent | `high` |
| The security check on a version bump, and the narrow security re-check on a fix, from the `pre-commit-reviews` skill, only when that case clearly applies | Sonnet subagent | `medium` |

- Security-related code or config means anything the full security review would examine, like entry points (REST routes, AJAX and form handlers, auth, capability and nonce checks, redirects, external HTTP calls), scripts and runbooks that touch production data or credentials or move data between environments, permission hooks and rules, sandbox config, prose that changes what an agent may do, a command or tool it uses, what outside content reaches it, where data it saves or publishes goes, or when a review, an approval, or a confirmation is required, escaping, sanitizing, queries, file paths, shell commands, secrets, CI config, and dependencies. That list is examples, not the complete set. Judge it from what the task has to change, not from how the plan or ticket words it, and use Opus when it's unclear.

- A Sonnet subagent that finds its task adds, changes, or could touch security-related code or config, or needs a change that's expensive to reverse, or is drafting prose that describes a vulnerability or an unreleased security fix, or can't tell, stops and hands the task back to the main session, which re-dispatches it to the Opus row.

- When it's a close call between Sonnet and Opus, use Sonnet and read what it gives you before you build on it. That doesn't apply to work that's expensive to reverse or security-related, which goes to Opus.

- Fable is only for security reviews: the full pre-commit security review, and the `reviewing-prs` security review, which uses its row.

- The `reviewing-prs` code review takes only its effort from the pre-commit code review row, and its security review takes its model and effort from the full security review row.

- A skill that names its own model and effort for a subagent keeps them, except that no skill lowers the model or effort this table gives for a review, or for work that's security-related or expensive to reverse, or uses Haiku.

- The table's effort is a floor for work that's subtle, security-related, or hard to reverse, so raise it when that work needs more. For a situation the table doesn't list, pick the effort yourself, higher when the work is subtle or hard to reverse and lower when it's mechanical.
