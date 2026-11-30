# Copilot adapter

The repository root remains a Claude-format plugin. Copilot CLI's documented legacy discovery accepts `.claude-plugin/plugin.json`, but accepting a manifest does not prove identical agent conversion, tool names, skill invocation or hook behavior. The native agent files here use Copilot aliases and its `task` delegation tool. Evidence: [GitHub plugin reference](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-plugin-reference), [VS Code custom-agent reference](https://code.visualstudio.com/docs/agents/reference/custom-agent-file-reference), accessed 2026-11-30; project ledger E019.

For a source-based setup, keep a complete trusted checkout with the installed Python environment and pinned dependencies. Install the root plugin through the destination client's normal local-source UI/command. In Copilot CLI the documented command is `copilot plugin install <absolute-checkout-path>`; inspect `copilot plugin list` and the actual loaded skills afterward. Do not use allow-all tool flags. A project or personal skill with the same name can shadow the plugin skill, so inspect its source.

If Claude-agent conversion is unavailable or different, copy `agents/prompt-review.agent.md` and `agents/prompt-review-behaviour-test.agent.md` from this directory into the target workspace's `.github/agents/`. Select the native reviewer in the Copilot harness and give it the full checkout path and prompt path. The adapters intentionally do not assume a copied file can resolve the plugin's assets by relative path. They read the shared review/apply protocol and unchanged vendor references from that checkout. No repository-wide Copilot instructions, Local-only handoffs or prompt files are installed.

Verify discovery, tool availability, real delegation, source preservation and the generated JSON/HTML with a mock fixture before a live run. The default model is the current selected model; neither file invents a model identifier. Runtime identity is `unknown` when it is not exposed. Model testing and API costs require explicit scope and consent. Mock results establish plumbing only.

No Copilot save hook is shipped. A lifecycle tool event would miss edits from an external editor. The inactive Claude FileChanged example has a different event contract and must not be copied into Copilot.

Native installation, end-to-end host execution and VS Code conversion remain verification tasks unless a dated run log states otherwise. The packaging tests alone do not establish runtime compatibility.
