# Issues

This folder contains observed defects that are not fixed yet. Write one issue in each file.

An issue is a confirmed wrong behavior. Real captures show it, or a code review and focused
tests demonstrate it. Optional enhancements are not issues. Write them in the
[backlog](../backlog/README.md).

You can also record a defect that you found in the code, but that no capture shows yet:

- Set the `status` field to `Awaiting reproduction`.
- In the fix direction, name the verification that the fix must still get.

Sometimes the captured behavior already proves the defect. An investigation can then use only
data, and the fix can find the exact code location.

Each file is self-contained. It has a YAML front matter section with these fields:

```yaml
status: "Observed|Awaiting reproduction"
kind: "Regression|New|Existing"
complexity: "trivial|easy|medium|hard"
severity: "trivial|minor|major|critical"
```

After the front matter, describe the defect in detail:

- **Area**: the subsystem that owns the defect.
- **Symptom**: the behavior that you observed. Include the capture path and the log or issue
  excerpts that prove it.
- **Root cause**: the code path that causes the defect. Cite the `file` and the function.
- **Impact**: who or what the defect breaks, and when.
- **Fix direction**: the intended remedy. It is not a committed design.

When the code fix is implemented, remove the file. If live verification is still necessary, add
it as a direct action to the root `.todo` file.

## Open issues

None.
