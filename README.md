# Eval-Gated CI

A GitHub Action that fails the build when your AI eval score regresses past a committed baseline.

A prompt edit is a code change with no compile error and no failing unit test. The eval suite is the test suite for model behavior, so it belongs in the same place your tests live: in CI, blocking the merge. This action is the blocking part. You bring the evals; it brings the gate.

## How it works

1. Your workflow runs your eval suite and writes a score file.
2. This action compares the score against a baseline file committed in your repo.
3. When the score regresses past the allowed threshold, the job fails, and the merge stays blocked.
4. When a PR legitimately changes behavior, it updates the baseline file in the same PR, so reviewers see the eval change the way they see a lockfile change.

## Usage

```yaml
name: Eval gate
on:
  pull_request:

jobs:
  evals:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Run evals
        run: python3 evals/run.py --out score.json  # your eval command

      - name: Gate on regression
        uses: avilaricardoe/eval-gated-ci@v1
        with:
          score-file: score.json
          baseline-file: evals/baseline.json
          max-regression: "0.02"
```

A complete example workflow is in [examples/eval-gate.yml](examples/eval-gate.yml).

## Inputs

- `score-file` (required): path to the file your eval run produced.
- `baseline-file` (required): path to the committed baseline.
- `max-regression` (default `0.02`): how far the score may fall below the baseline before the job fails. With 0 the gate demands the baseline or better every time.
- `higher-is-better` (default `true`): set to `false` for metrics where lower wins, such as error rate.

Both files hold either a JSON object with a `score` key, like `{"score": 0.94}`, or a bare number. Extra keys are ignored, so your eval runner can write whatever else it wants alongside.

## Behavior details

- Missing baseline file: the gate passes with a warning, so the first run on a new repo does not deadlock. Commit the baseline it suggests and the gate is armed from then on.
- The result, including the exact scores and the delta, is written to the job summary.
- The action never updates the baseline itself. Changing the definition of acceptable is a human decision that belongs in the diff.

## Choosing the threshold

Start with the noise. Run your suite five times on the same commit; the spread you see is your floor. A threshold below your noise fails random PRs and teaches the team to ignore the gate, which is worse than no gate.

## Related

- [ai-release-readiness-framework](https://github.com/avilaricardoe/ai-release-readiness-framework): the release process around the gate.
- [model-swap-checklist](https://github.com/avilaricardoe/model-swap-checklist): the runbook for when the model, not the prompt, changes.

Maintained by Ricardo Avila. I work as an AI delivery lead and senior TPM in Austin, TX; more at [512ai.co](https://512ai.co).
