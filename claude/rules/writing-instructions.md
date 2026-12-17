# Writing Instructions

These rules cover files an agent follows as instructions: skills and their templates, rules files, `CLAUDE.md` files, subagent and workflow prompts, and the messages hooks inject. An agent reads them in good faith, often without the conversation that produced them, so every line has to resolve on its own. The instruction review in the `pre-commit-reviews` skill checks each changed instruction file against this list.

- Name every subagent's model and effort, either by pointing to its row in `~/.claude/rules/models-and-effort.md`, or directly when no row fits, like "an Opus subagent at `high` effort". Leaving them out hands the choice to whatever default happens to be running.

- Name things specifically, and use the same name for a thing everywhere in the file: "a Trello card", not "a card", and "the section's parking lot file", not "the scope's file".

- Define a term the first time it appears when an agent could read it more than one way, like "a reading of a photo, meaning what was concluded from it".

- Give every pronoun an antecedent in the same section, since an agent may read one section on its own.

- Check the file against itself and the instructions it sits beside, and resolve any contradiction in the text, like one rule saying to ask about something and another saying to decide it.

- Write a rule as it stands now, without its history, so avoid wording that describes an earlier version, like "replaces", "no longer", "was retired", or "still" meaning unchanged from before. History goes in a commit message or a notes file.

- Mark examples as examples, so a list of them doesn't read as the complete set or as the most important case.

- Give every limit a unit and say what happens when it's reached, like "up to three review rounds, then put what's left in the open questions". Don't use one word, like "rounds", for two different limits.

- Point to other files and sections by their exact path or heading.
