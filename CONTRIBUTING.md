# Contributing

Issues that point out mistakes are the most valuable contribution. Please include the command you ran and its output.

## Rules for results
- Numbers in any report must come from saved run outputs, never typed by hand or by a language model.
- Every reported trajectory must pass the GMAT gates (README) and the handbook baseline gate.
- Negative results and rejected candidates are kept, not deleted.

## AI-assisted contributions
AI-assisted code is welcome. Say so in your pull request, and make sure a human has run the tests and understands the change.

## Secrets
Never commit keys. Use your own environment, a local `.env` (ignored by git), or GitHub Actions secrets in your own fork.
