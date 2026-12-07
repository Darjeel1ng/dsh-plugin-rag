# DSH README web demo

From the project root, with the Phase 4 Python environment and frozen indexes and model weights in place, run:

```powershell
python web/server.py
```

Open http://127.0.0.1:8765. Wait for **Ready**, then choose an example or type a question. Enter submits and Shift+Enter inserts a line break. Each submission runs independently with the Phase 4B budgets of 2600 prompt tokens and 280 output tokens. The host keeps one model and retriever in memory while this process runs. Stop it with Ctrl+C to release the GPU.

When the question names a repository in the retrieved candidates, the demo presents its retrieved passages first, then fills remaining space from its README. Comparisons interleave the named repositories. The documentation prompt asks for repository-specific evidence, exact commands and explicit treatment of undocumented properties. Other questions use the existing discovery ordering and prompt. See the [paired web evaluation](../reports/PHASE5_WEB_ACCURACY.md) for observed gains and limitations.

The [public demo](http://35.202.35.214/) serves static files from Nginx on a CPU-only GCP VM. Nginx forwards `/api/` to the VM's loopback port 18765. A reverse SSH tunnel carries these requests to the Windows inference host on loopback port 8765. The browser-to-VM connection uses HTTP. VM-to-host traffic uses SSH.

The deployed [Nginx site configuration](nginx.conf) is included for reference. Its document root contains `index.html`, `style.css`, `app.js`, and the referenced files under `assets/`.

After restarting the inference host, start the Python server above from the model-equipped checkout. In another terminal, run the following command with the local SSH key path and VM login substituted. Keep both processes running and check `/api/status` on the public host for `{"state":"ready"}`.

```text
ssh -NT -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 -i KEY_PATH -R 127.0.0.1:18765:127.0.0.1:8765 VM_USER@35.202.35.214
```

The query encoder moves to GPU during warm-up. After each answer the worker prepares it for the next question in the background. Two consecutive public requests for the same email-plugin question took 16.9 and 15.5 seconds. An earlier request took 81.3 seconds with 57.1 seconds spent moving the encoder to GPU before retrieval. Duplicate service processes were also stopped between measurements.

Nginx limits `/api/ask` to five requests per minute per client IP, allowing an immediate burst of five and replenishing one request every 12 seconds. At most five requests can pass the concurrent-request limit across all clients. Nginx returns HTTP 429 when either limit is reached. The local worker handles one question at a time and can return HTTP 409 while busy. Page assets and status checks have their own routes.

For English requests such as “find a plugin that lets me …”, the web retriever searches for the requested action. The answer model receives the full original question and instructions to recommend plugins with direct README evidence. The two discovery examples describe a task without naming a plugin. The two documentation examples ask about a specific plugin. Phase 4 scores apply to the original CLI pipeline.

Click an answer citation to inspect the frozen excerpt. **Session → Export notes** downloads the questions, answers, cited passages, links, elapsed browser times, generation config, and your observations. Session history belongs to the current browser tab and survives reloads.
