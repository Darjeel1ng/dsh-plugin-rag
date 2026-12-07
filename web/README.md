# DSH README web demo

From the project root, with the Phase 4 Python environment and frozen indexes and model weights in place, run:

```powershell
python web/server.py
```

Open http://127.0.0.1:8765. Wait for **Ready**, then choose an example or type a question. Enter submits and Shift+Enter inserts a line break. Each submission runs independently with the Phase 4B budgets of 2600 prompt tokens and 280 output tokens. The host keeps one model and retriever in memory while this process runs. Stop it with Ctrl+C to release the GPU.

When the question names a repository in the retrieved candidates, the demo presents its retrieved passages first, then fills remaining space from its README. Comparisons interleave the named repositories. The documentation prompt asks for repository-specific evidence, exact commands and explicit treatment of undocumented properties. Other questions use the existing discovery ordering and prompt. See the [paired web evaluation](../reports/PHASE5_WEB_ACCURACY.md) for observed gains and limitations.

For the laptop demo, configure the home machine's Cloudflare Tunnel to forward the presentation hostname to `http://127.0.0.1:8765`. The laptop uses that hostname for both the page and API. A tunnel is separate from this local server.

For English requests such as “find a plugin that lets me …”, the web retriever searches for the requested action. The answer model receives the full original question and instructions to recommend plugins with direct README evidence. The two discovery examples describe a task without naming a plugin. The two documentation examples ask about a specific plugin. Phase 4 scores apply to the original CLI pipeline.

Click an answer citation to inspect the frozen excerpt. **Session → Export notes** downloads the questions, answers, cited passages, links, elapsed browser times, generation config, and your observations. Session history belongs to the current browser tab and survives reloads.
