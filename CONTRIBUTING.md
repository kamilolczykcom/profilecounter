# Contributing to KO Pulse

## Report a bug

Open an issue and describe what you expected, what happened, and how to reproduce the problem. If you share logs or screenshots, remove tokens, private repository names, and personal information first.

## Suggest a change

Open an issue for larger ideas so we can discuss them first. For a small fix, feel free to open a pull request directly.

## Submit a pull request

1. Fork the repository and create a branch for your change.
2. Keep the change focused. If it changes how KO Pulse behaves, add or update a test.
3. Run the offline tests from the repository root. No GitHub token is needed:

   ```sh
   python3 -m unittest discover -s tests
   ```

4. Open a pull request explaining what changed, why, and how you tested it.

Please follow our [Code of Conduct](./CODE_OF_CONDUCT.md).
