# Plans

This folder contains active implementation plans. A plan is an executable specification, not a discussion document.

When a plan is completed, remove it. Track unfinished work in the root `.todo` or in the [backlog](../backlog/README.md).

Each plan has these files:
- `README.md` describes the goal, scope, architecture impact, deliverables, and success criteria.
- `alternatives.md` describes possible alternative approaches and their trade-offs.
- `assessment.md` describes feasibility, risks, dependencies, validation, and rollback.
- `progress.md` describes the current status. It lists the completed and pending steps in a simple table.
- Numbered files (`01-*.md`, `02-*.md`, ...) describe the implementation steps.

Each step contains YAML front matter:

```yaml
title: "01 - Step title"
dependencies: []
effort: "S|M|L|XL"
complexity: "low|medium|high|very_high"
```

Each step must contain these sections:
- **Objective**: the exact outcome of the step
- **Target Artifacts**: the files, modules, APIs, schemas, configurations, and tests to modify
- **Implementation Tasks**: the concrete development actions, in the correct order
- **Technical Details**: the classes, methods, interfaces, contracts, migrations, and configuration changes
- **Verification**: the exact commands and validation activities
- **Acceptance Criteria**: binary conditions that you can test objectively
- **Non-Goals**: the items that the step explicitly does not implement
- **Update Progress**: the changes to `progress.md` that show the completed and pending steps

Step order:
- Order the steps from the outside in. Start at the outcome for the user and move to the details that support it (UI -> API -> domain -> storage).
- In step `01`, define the contracts that are necessary for the behavior that the user sees: interfaces, request and response types, errors, and configuration keys.
- Declare each interface next to its consumer.
- In each subsequent step, replace one contract with a real implementation. Start with the outermost layer and move inward.
- Do not add code that nothing calls. In the same step, connect new code to a caller that an entry point can reach. Dead code checks then stay green.
- Until a layer is implemented, use the simplest implementation of its contract that fails. An example is a stub that returns a "not implemented" error.
- Replace stubs. Never let them accumulate.
- Make sure that you can verify each step independently.
- If you can verify a step only after a later step exists, the order is incorrect. Split the step, or move the verification into the step that completes the behavior.
- Write manual verification as a separate, special step. Make it the last step of the plan.

Requirements:
- A developer with medium skills must be able to understand and execute the plan.
- Evaluate the plan against the principles in the `docs/principles` folder.
- For each task, describe **what to change, where to change it, and how to verify it**.
- When possible, refer to specific files, APIs, classes, methods, database objects, and tests.
- Use dependencies to define the implementation order explicitly.
- Include the necessary unit, integration, and regression tests. If you omit a test type, give the reason.
- Write acceptance criteria that a person can measure and verify independently.

Do not include these items:
- A bottom-up step order that builds storage or infrastructure before the behavior that uses it
- Steps that leave code without a reference until a later step
- Vague work items such as "improve", "enhance", "optimize", "refactor", or "investigate"
- Open-ended research tasks
- Future considerations, ideas, or alternatives
- Statements without implementation details
- Acceptance criteria that need subjective judgment

A plan is complete only when all these conditions are true:
- All implementation tasks are finished.
- All tests pass.
- All acceptance criteria are verified.
- The deliverables exist in the codebase.
