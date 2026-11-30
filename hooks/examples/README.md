# Optional Claude save reminder

This directory is inactive. The root manifest has no `hooks` entry and `hooks/hooks.json` is absent. Installing or invoking the review skill does not enable a watcher.

The example watches the literal filename `prompt.md` and emits a terminal reminder for add/change events only. It performs no model/network calls and writes no files. Deletion, unrelated paths, malformed JSON and unknown events yield an empty response. Reviewed file contents never enter a command string. Its small input cap is a defensive project choice, not a vendor event-size guarantee.

To opt in, use a trusted local clone, inspect both files, choose the exact relative file in the JSON matcher and `--watched-file` argument, and point the command at the intended Python interpreter if `python` is not suitable. Then explicitly add `"hooks": "./hooks/examples/claude-filechanged.example.json"` to that clone's `.claude-plugin/plugin.json` and restart a session that loads it. Remove that entry to disable it. Do not enable it automatically or change managed trust/permissions. Normal hook command permissions remain those of the host.

Claude's [FileChanged reference](https://code.claude.com/docs/en/hooks#filechanged), accessed 2026-11-30, describes a literal filename watcher, an absolute `file_path`, add/change/unlink event values, and interactive `systemMessage` notices. See evidence E018 and research R14. It cannot block a write already made, and its terminal message is not an SDK message-stream guarantee. No Copilot-equivalent save watcher is claimed.

Before relying on it, test one notice for add/change, deletion, shell/external-editor edits, paths with spaces/quotes, disabled hooks, untrusted workspaces, managed restrictions, and the destination client's interactive/headless modes. Local unit tests exercise the script contract; they do not establish watcher integration or host policy behavior.
