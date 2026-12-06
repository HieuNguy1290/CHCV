# Working on CHCV

## Shared rules

- Work from the directory containing `main.py`. Use the existing checkout and create a worktree only when the user asks. Read `docs/STATE.md` if present.
- Run the app with `python -B main.py` and target Python 3.12. Preserve UTF-8 and Vietnamese diacritics.
- Protect user data. Test with fixtures or copies and a temporary profile. Write to actual user data only when requested. Use the existing storage mechanisms, including `safe_storage.commit_json` for multi-file JSON updates. Back up bulk changes and provide a recovery path.
- Preserve APIs, callbacks, question data, answers, ordering, return types, and existing changes. Change grading, progress, schemas, or formats only when requested.
- Keep Tk work on the UI thread. Use `after` for background results and cancel callbacks when widgets close. Keep SDL ownership and cleanup on the session thread using the existing close APIs.
- Reuse UI tokens and shared components. Preserve text entry, keyboard navigation, and reduced-motion behavior.
- Preserve Canvas compatibility with legacy, v2, v3, v4, and questions without a layout. Keep geometry aligned with hitboxes, apply scroll offsets once, and keep the Finish button and counter outside the editable layout.
- Select tests for the affected behavior and use temporary data. Report passes, failures, skips, expected failures, and checks that were not run. Changes to DPI, IME, audio, and window management require acceptance testing on Windows.
- When a fix makes a strict expected failure pass, update its `xfail(strict=True)` marker. Keep runtime dependencies and network services out of test-only setup.
- When updating `docs/STATE.md`, replace its contents with up to three short sections for current work, agreed decisions, and remaining work.
- Ask whether the user wants the completed changes pushed to `https://github.com/HieuNguy1290/CHCV`. Push only with explicit user approval.
- Consult additional references as needed. Obtain approval before a fix removes another feature.

## In-app language

- Use natural Southern Vietnamese with diacritics for CHCV-authored text displayed in the app, including labels, instructions, notices, errors, feedback, and learning prompts. Reuse shared wording where appropriate.
- Preserve other languages as learning material, quotations, or proper names. Use Southern Vietnamese for the app instructions alongside that material.

## Operating instructions and Vietnamese reference

- Use this English workflow, the English agent configurations, and the English domain guides as operational instructions. The [Vietnamese documentation](docs/agents-vi/README.md) is a reading and feedback reference for the user.
- Update the corresponding Vietnamese reference in the same change whenever agent or role behavior, scope, or handoffs change.

## Agent orchestration

Use the [role catalog](agents/roles/README.md) to route work by feature and user action. The lead agent owns the conversation and invokes the agents defined in [.codex/agents](.codex/agents). The router maintains the domain guides in `agents/roles/`.

1. Invoke `router` with the user request. Obtain the primary and supporting roles, scope, and acceptance criteria.
2. Assign the scope requested or approved by the user to `implementer`. For an initial request for content ideas, send the content question to `content_strategist` for discussion.
3. Give the result and criteria to `reviewer` for independent review. Route in-scope technical defects back to `implementer`. Route findings that require a content proposal to `content_strategist`. Invoke `router` again when the original routing was incorrect.
4. Present **every content proposal** from `content_strategist` to the user for discussion and keep it pending. Once the user clearly approves the current version, automatically assign the approved content to `implementer` and invoke `reviewer` again.
5. After `reviewer` passes the change, automatically give the current build, criteria, and review results to [`tester`](.codex/agents/tester.toml) when the task affects user-facing behavior or content. Tester exercises the product and returns an acceptance report to the lead agent.
6. Route in-scope technical defects from Tester to `implementer`, then invoke `reviewer` and `tester` on the corrected build. Route findings that need a content proposal through step 4. Finish when all required criteria are met, including product acceptance where applicable. Report acceptance results, unrun cases, and any missing prerequisites to the user. Treat out-of-scope ideas as optional.

### Content approval

- Give each proposal a task-local ID and version, such as `CT-01 v1`. State the objective, evidence, specific content changes, and acceptance criteria.
- Relay the user's feedback to `content_strategist`. If the content or scope changes, retain the ID, increment the version, and request approval for the new version.
- Implement a proposal only after clear approval from the user for the current version. Questions, feedback, silence, ambiguous agreement, and approval of an older version leave it pending. For partial approval, assign only the clearly approved portion.
- Keep the ID, version, agreed content, and status in the conversation for later turns. Include the approved proposal and acceptance criteria in the handoff. Send new content proposals through their own approval round.
- If the platform lacks subagent support, follow the role instructions in sequence and report the limitation. Apply the same approval rule.

Use the [application file map](docs/app-file-map.md) to find the actual entry point. Consult the [development skill](agents/skills/tuhoc-development/SKILL.md) and the task-to-test table in the [technical reference](agents/skills/tuhoc-development/references/tuhoc-reference.md) to select tests.
