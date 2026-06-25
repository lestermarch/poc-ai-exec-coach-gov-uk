# Contributing

This project is a **proof of concept** shared for evaluation and demonstration. Contributions,
issues, and suggestions are welcome.

## Ways to contribute

- **Report a problem or idea** — open a GitHub issue describing what you saw and what you expected.
- **Propose a change** — fork the repo, create a feature branch, and open a pull request. Please
  keep PRs focused and include a short description of the rationale.
- **Security issues** — do **not** open a public issue; see [SECURITY.md](SECURITY.md).

## Development

- **Backend** (`backend/`): Python 3.12. `python -m pytest` runs the offline suite (no cloud needed —
  it uses the `EchoLLMClient` + in-memory store). Lint/format config: `ruff` + `black` (line length 100).
- **Frontend** (`frontend/`): Node. `npm install`, `npm run build`, `npm start`. Follows the
  [GOV.UK Design System](https://design-system.service.gov.uk/) and targets WCAG 2.2 AA.
- See the per-area `README.md` files and `specs/` for the spec-driven design.

Please make sure the offline backend tests pass and the frontend builds before opening a PR.

## Contributor License Agreement

Most contributions require you to agree to a Contributor License Agreement (CLA) declaring that you
have the right to, and actually do, grant us the rights to use your contribution. For details, visit
[https://cla.opensource.microsoft.com](https://cla.opensource.microsoft.com).

When you submit a pull request, a CLA bot will automatically determine whether you need to provide a
CLA and decorate the PR appropriately (e.g., status check, comment). Simply follow the instructions
provided by the bot. You will only need to do this once across all repos using our CLA.

This project has adopted the [Microsoft Open Source Code of Conduct](https://opensource.microsoft.com/codeofconduct/).
For more information see the [Code of Conduct FAQ](https://opensource.microsoft.com/codeofconduct/faq/)
or contact [opencode@microsoft.com](mailto:opencode@microsoft.com) with any additional questions or
comments.
