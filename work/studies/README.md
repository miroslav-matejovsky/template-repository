# Studies

A study is an evidence-based examination at a specific point in time. Its subject can be the
repository, the live system, the architecture, the tooling, or the development approach.

A study collects evidence and records findings. It can also give decisions, recommendations,
backlog items, or follow-up work. A fixed structure is not necessary, but the reader must be able
to trace every conclusion to documented evidence.

Draw diagrams in readable plain text. You can use Unicode characters if they make the diagram
clearer.

Each study has its own folder in `work/studies/` with these files:

- `README.md` is the authoritative record.
- `summary.md` gives the key findings and conclusions. Keep it short and easy to understand.
- `open-questions.md` lists the questions that need an answer. Use simple words. For each
  question, give the context, a recommendation, and the reason why the question is important.
- `plan.md` gives the proposed approach to answer the open questions and achieve the study
  objectives. At this stage, the plan is only a high-level guide without details.

```text
studies/
├── README.md
├── <study-topic>/
│   ├── README.md
│   ├── summary.md
│   ├── open-questions.md
│   ├── plan.md
│   ├── evidence/
│   └── ...
└── ...
```
