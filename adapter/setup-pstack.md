# Setup pstack on OpenHands

By default a worker inherits the conversation model. The optional standalone launcher maps primary, worker and reviewer roles to existing OpenHands SDK profiles. It never needs raw credentials. Ignore upstream model slugs and reasoning budgets.

If the launcher path is supplied, run its setup command without arguments to see profile names and the current workspace's selection. Preview Maximum Rigor with setup --preset maximum-rigor. Show the task routes, dedicated verifier and review panel. For manual selection, ask which roles should change. Preview the full replacement with setup --primary NAME --worker NAME --reviewer NAME --reviewer OTHER. Choose zero, two or three reviewer seats. Reusing a profile gives same-model reviews. Explain which data each role receives. Only add --probe for an authorized model check and --save after the user approves the displayed selection. Never change SDK profiles, plugin files or repo settings. A saved selection takes effect on the next launch.

Without the launcher, explain the active host capabilities and limitations. Start with /poteto-mode or /pstack:tdd. Never claim configuration was saved without checking it.
