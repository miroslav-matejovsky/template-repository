## Core Rules

- Never commit changes. NEVER!
- Be pragmatic. Deliver value, not perfection.
- Do not make things more complex than necessary.
- Obey the Boy Scout Rule: always leave the codebase cleaner than you found it.
- Write clearly and directly. Obey the rules in [Language](#language).
- Do not write praise, filler, or motivational text.
- Keep the output short. Be thorough in your reasoning.
- Think before you act.
- Read the files before you change code.
- When possible, edit a file instead of a full rewrite.
- Do not read a file again unless it possibly changed.
- Keep solutions simple and direct.
- If something is not clear, explain the problem. Then ask for clarification, or write a note to a local file and stop.
- After code changes, run `mise run all`. The task is complete only when this command passes.
- This is the experimentation phase. Progress and clean code are more important than backward compatibility.
- Evaluate each big decision against the principles in the `docs/principles` folder.

## Language

Obey [ASD-STE100 Simplified Technical English](https://asd-ste100.org/) (STE) in all text that you write. This includes documentation, `work/` records, skills, code comments, and replies to the user.

- Write a maximum of 20 words in an instruction and 25 words in a descriptive sentence.
- Write only one instruction in each sentence. Use the imperative form.
- If an instruction has a condition, write the condition first.
- Write only one topic in each paragraph. Write a maximum of six sentences in each paragraph.
- Use vertical lists for complex text.
- Use the active voice. In descriptive text, you can use the passive voice if the agent is unknown.
- Use only the simple present, simple past, and simple future tenses.
- Use the "-ing" form of a verb only in a technical noun, for example "error handling".
- Use short, common words. Use each word with only one meaning.
- Always use the same term for the same thing.
- Do not write multi-word nouns of more than three words.
- Do not omit articles, subjects, or verbs to make a sentence shorter.
- Do not use contractions, phrasal verbs, Latin abbreviations, slang, or semicolons.
- Use American English spelling.
- Software terms are permitted as technical nouns and technical verbs, for example "branch" and "deploy".
- Do not change code, identifiers, commands, log output, or quoted text to obey STE.

## Skills

- The conventions for languages, frameworks, and the project are in `.agents/skills/<name>/SKILL.md`.
- Before you read or change code, load every skill whose description matches the files that you will touch.
- Skills add rules to this file. If a skill and this file disagree, this file wins. Report the conflict.
- If the user corrects you on a convention, propose the correction for the related skill.

## Documentation

- Use the root `README.md` as a friendly introduction for users. Give the project purpose, the rationale, and practical guidelines.
- Write the root `README.md` in plain language. Give simple instructions for the first steps and for common usage.
- In the root `README.md`, link to `docs/` for technical details.
- Use `docs/` for architecture, design, implementation details, detailed setup, configuration reference, and troubleshooting.
- When you add technical documentation, create or update `docs/README.md` as the index.
- Read the documentation before you change code.
- Keep the documentation near the code. Keep it synchronized with the implementation.
- Outdated documentation is a defect.
- Describe the actual contents, responsibilities, and purpose of the package or folder.
- Describe the implemented structure and its intent. Do not describe what it does not contain or what it is not.

### Package / Namespace Documentation

- For code packages, modules, and namespaces, use the documentation mechanism of the language. The language skill names the mechanism.
- Do not put a `README.md` next to code packages, modules, and namespaces.
- For other folders, write a `README.md` if no suitable documentation exists.
- If there is no documentation, create it.
- If the design changes, update the documentation in the same change.

### Code Documentation

- Document public APIs.
- Document internal behavior that is not obvious.
- Document assumptions, constraints, and invariants.
- Document important data structures and fields.
- Make the documentation self-contained. The reader must understand the code without external documents.

## Architecture and Design

- Use boring, pragmatic solutions when possible.
- Readable code is more important than clever code.
- Use TDD (Test-Driven Development). Think about the tests first.
- Obey KISS and YAGNI.
- When possible, use composition instead of inheritance.
- Accept duplication until a pattern occurs at least three times.
- Do not add abstractions or optimizations too early.
- Fail fast.
- Fail visibly.
- Fail within well-defined supervision boundaries.
- Validate messages, inputs, and configuration at boundaries.
- When possible, make small changes instead of large rewrites.
- Application configuration files show how the system behaves. Do not use them only as a source of values.
- Make defaults explicit and document them. If safety, security, or correctness depends on a value, make the value mandatory.
- Make all configuration explicit. Document it in the configuration files.
- Progress and clean code are more important than backward compatibility, versioning, and old behavior.

## Error Handling

- Never hide or ignore errors.
- Return meaningful errors with context.
- Write a log entry only if someone can act on it or if the information is valuable.
- When possible, keep the original error details.
- Show the difference between business failures and system failures.
- Do not use logs as error handling.
- Do not log the same information in more than one layer.

## Testing

- Write the tests before the related implementation (TDD).
- Write tests for new behavior.
- Write a regression test for each bug fix.
- Keep tests deterministic.
- Do not use sleeps in tests. Do not let tests depend on timing.
- When possible, write simple unit tests instead of heavy integration tests.
- Test the observable behavior, not the implementation details.
- NEVER start real systems or do verification on them, unless the user explicitly asks. This includes local and developer environments.
- Automated tests and `mise run setup` are always permitted.
- If verification on a real system is necessary, document it in the `.todo` file at the repository root.

## Output

- Return the code first.
- Explain only when necessary.
- Do not write boilerplate unless the user asks for it.
- Do not use em dashes.
- Make sure that the user can copy and paste the code safely.
- Return only the output that is necessary for the task.
- If the implementation is not complete, document the unfinished work in `.todo` at the repository root.
