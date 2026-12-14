# Agent Language Kit

Learn languages with AI and track your progress from session to session.

You chat, complete exercises, and receive feedback in Vietnamese. The AI helps choose suitable tasks, remembers your recurring errors, and saves your results so you can continue next time.

## Start by asking the AI to assess your level

You can say:

> Assess my current level first, then help me choose an approach that fits my goals and available time.

The AI will ask about your learning experience and offer short tasks. Grammar, Vocabulary, Reading, Writing, Listening, and Speaking are assessed separately: you may be stronger in some skills than others. The diagnostic can span several sessions.

You and the AI agree on starting levels together. The levels supplied with the project are setup values, not evidence of your ability. The assessment helps select lessons; it does not replace a language certificate.

## Getting started

1. Download and extract the entire project.
2. Use an AI assistant that can read and save files and run tools on your computer.
3. Open the folder for the language you want to learn: **English**, **Germany** for German, or **Spanish**.
4. Ask the AI to prepare the project on your computer and assess your level before your first lesson.

The AI will prepare the files needed to save your results. You do not need to create them yourself or know how to code.

## Recommended AI models and effort

Use any AI you prefer. These are suggested starting points for this project; model availability and effort controls depend on your app and plan.

| AI / Agent | Recommended model | Effort |
| --- | --- | --- |
| Codex | GPT-6.1 Sol | Medium |
| [Antigravity](https://antigravity.google/docs/models/) | Gemini 4 Hydrogen | Medium |
| [Claude](https://platform.claude.com/docs/en/build-with-claude/effort) | Claude Sonnet 5.5 | Medium |
| [DeepSeek](https://api-docs.deepseek.com/guides/thinking_mode/) | DeepSeek V4 Flash | Low; High for detailed assessment |

Automatic progress tracking requires an agent setup that can read and write project files and run the tracker.

## Tell the AI your learning goals

Send a message or a readable document and say “This is my goal.” Each language keeps its own destination, such as a desired level, practical uses and skill priorities. You do not need to format or shorten the document yourself.

The agent reads a long document once, preserves the original, and saves a short English brief in that language's `progress/goals.md`. Exact criteria stay in small topic files read only when needed. Ordinary sessions use the brief, not the full source. Translation alone does not ensure fewer tokens; selecting the essential information does.

Unknown deadlines and available time remain unknown. Goals guide lessons; they do not establish current ability or automatically change levels. Personal goal files stay under the Git-ignored `progress/` directory. See the [agent goal protocol](docs/learning-goals.md) for details.

## What happens during a lesson?

Simply tell the AI what you want to study or how much time you have, for example:

- “I have 15 minutes today.”
- “Continue the previous lesson.”
- “Help me correct this paragraph.”
- “How have I been progressing lately?”

The AI chooses a manageable task, waits for your answer, then corrects it and explains. Once there are real results, it saves them and suggests a next step. You do not need to open files and copy results after each session.

For Listening and Speaking, describe what you practiced and what you found difficult. The tracker journals your practice; it does not listen to or automatically grade your pronunciation.

## Where are learning results saved?

Results stay on your computer. Each learner has their own study history; downloading the project does not include another person's work.

Result files are created when you start using the tracker. They are not automatically uploaded to GitHub with the project. Ask the AI to help back up your learning results if you want a spare copy or need to move to another computer.

## Language-specific guides

- [English](English/README.md)
- [German](Germany/README.md)
- [Spanish](Spanish/README.md)
