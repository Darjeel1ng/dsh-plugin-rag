#!/usr/bin/env python3
"""rev_009: build the object-identity review JSONL.

Every quote below is asserted against the frozen README before writing; the
chunk_id/heading_path for each quote is resolved from the content store, so a
quote can never be attached to a chunk that does not contain it.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store as cs  # noqa: E402

BASE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
BATCH = os.path.join(BASE, "data", "phase3c", "revision", "batches", "rev_009.json")
OUT = os.path.join(BASE, "data", "phase3c", "revision", "out", "rev_009.jsonl")

JUDGE = "deepseek-flash"

# pair_id -> (object_evidence, rationale, [extra evidence quotes])
ROWS = {
    # ---------------------------------------------------------------- card 1
    "q-vague_requirement-029__1373700184_dsh-subagent": (
        "dsh plugin --profile web add github:1373700184/dsh-subagent",
        "A different plugin: 1373700184/dsh-subagent exposes external CLIs such as "
        "Qoder and Codex as subagent providers and installs from "
        "github:1373700184/dsh-subagent. It never mentions dsh-subagent-claude-live "
        "or Plaaasma; the limits it states are its own backends' one-shot behaviour, "
        "so it cannot answer the target's resume / outputSchema / tool-filter question.",
        [],
    ),
    "q-vague_requirement-029__flykit-cc_dsh-claude-live": (
        "dsh plugin --profile web add dsh-claude-live",
        "A different plugin: flykit-cc/dsh-claude-live ships its own package "
        "dsh-claude-live and one tool claude_live, installed with "
        "`dsh plugin --profile web add dsh-claude-live`. It never mentions "
        "Plaaasma/dsh-subagent-claude-live; its 'no continuable sessions' line "
        "describes this implementation, not the target's documented limits, so it "
        "cannot answer the asked resume/outputSchema/tool-filter detail.",
        [],
    ),
    "q-vague_requirement-029__project-hy_dsh-claude-delegate": (
        "dsh plugin --profile <profile> add dsh-claude-delegate",
        "A different plugin: project-hy/dsh-claude-delegate registers the tool "
        "claude_code and states it is derived from zhangjunjesse/dsh-claude-code. Its "
        "resume, outputSchema and allowedTools notes belong to that package; it never "
        "mentions Plaaasma/dsh-subagent-claude-live, so it does not answer the "
        "target's limits.",
        [],
    ),
    # ---------------------------------------------------------------- card 2
    "q-web_profile-022__aoyamabf-max_dsh-obsidian-memory": (
        "dsh plugin --profile web add dsh-obsidian-memory@github:aoyamabf-max/dsh-obsidian-memory",
        "A different plugin: dsh-obsidian-memory stores agent memory as Markdown in an "
        "Obsidian vault and installs from "
        "github:aoyamabf-max/dsh-obsidian-memory. It never mentions "
        "dsh-obsidian-bridge or AIMarshallLee; its GitHub install and Config-schema "
        "settings are its own, so the asked cordis.patch.yml block for the bridge is "
        "not answered.",
        [],
    ),
    "q-web_profile-022__detongz_dsh-client-ui-obsidian-memory": (
        "dsh plugin add dsh-client-ui-obsidian-memory",
        "A different plugin: dsh-client-ui-obsidian-memory registers "
        "obsidian_memory_* tools over a Codex folder and installs with `dsh plugin add "
        "dsh-client-ui-obsidian-memory`. It never mentions dsh-obsidian-bridge or "
        "AIMarshallLee; its vaultPath snippet and 'No manual cordis.patch.yml edit is "
        "needed' note are this plugin's, not the bridge's asked configuration.",
        [],
    ),
    "q-web_profile-022__spark-ai-boy_dsh-obsidian-bridge": (
        "# Obsidian Vault Studio",
        "Same repo name, but this README documents spark-ai-boy's "
        "'Obsidian Vault Studio', a desktop dashboard/embeddings plugin installed "
        "through the Plugins sidebar, not AIMarshallLee/dsh-obsidian-bridge (FTS5 "
        "tools, cordis.patch.yml config). It never mentions AIMarshallLee or Daseanle "
        "and says no manual cordis.patch.yml edit is needed, so the asked "
        "GitHub-install plus patch answer is not the target's.",
        ["https://github.com/spark-ai-boy/dsh-obsidian-bridge"],
    ),
    # ---------------------------------------------------------------- card 3
    "q-web_profile-024__Gladess1102_dsh-g-memory": (
        "Cross-session **semantic memory** for [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness).",
        "A different plugin: dsh-g-memory is a cross-session semantic memory index. It "
        "never mentions dsh-second-brain or DiaryOfUranus; its "
        "DSH_G_MEMORY_INDEX_LAYER and _MAX_CHARS knobs budget this plugin's own memory "
        "index, so they are not dsh-second-brain's inject switch or maxChars cap.",
        [],
    ),
    "q-web_profile-024__Samanthara726_DSH-Brain-Memory": (
        "# dsh-brain-memory",
        "A different plugin: dsh-brain-memory is an FSRS-5 memory layer with its own "
        "Python service, installed into ~/.dsh/plugins/dsh-brain-memory. It never "
        "mentions dsh-second-brain or DiaryOfUranus; its DSH_BRAIN_FACTS_CHARS cap "
        "belongs to this plugin's facts block, not the target's inject switch and "
        "maxChars.",
        [],
    ),
    # ---------------------------------------------------------------- card 4
    "q-web_profile-026__58fly_dsh-ponytail-58fly": (
        "dsh plugin --profile web add dsh-ponytail-58fly",
        "A different package: dsh-ponytail-58fly is 58fly's own ponytail port, "
        "installed with `dsh plugin --profile web add dsh-ponytail-58fly`. Its "
        "/ponytail-review, -audit and -debt rows describe this port's skills; it never "
        "mentions dsh-ponytail-sync or mirelconstantin, so these output descriptions "
        "are not the target bundle's.",
        [],
    ),
    "q-web_profile-026__KB1SLN-Labs_dsh-ponytail": (
        "dsh plugin --profile web add github:KB1SLN-Labs/dsh-ponytail",
        "A different package: KB1SLN-Labs' 'Ponytail for DeepSeek Harness' is an "
        "unofficial port of Ponytail 5.3.3 installed from "
        "github:KB1SLN-Labs/dsh-ponytail, with its own settings tab and mode picker. "
        "It never mentions dsh-ponytail-sync or mirelconstantin; its command "
        "descriptions are this adapter's, not the target bundle's.",
        [],
    ),
    "q-web_profile-026__MengYuil_dsh-ponytail": (
        "https://github.com/MengYuil/dsh-ponytail/releases/latest/download/mengyuly-dsh-ponytail.tgz",
        "A different package: MengYuil/dsh-ponytail is its own port distributed as "
        "mengyuly-dsh-ponytail.tgz through GitHub releases. It never mentions "
        "dsh-ponytail-sync or mirelconstantin; the /ponytail-review / -audit / -debt "
        "behaviour it describes belongs to this port's vendored skills, not to the "
        "target bundle.",
        [],
    ),
    "q-web_profile-026__Sepolian_dsh-ponytail": (
        "A thin Ponytail adapter for **DeepSeek Harness 0.2.0-rc.2**.",
        "A different package: Sepolian/dsh-ponytail is a thin adapter using Ponytail "
        "v4.13.0 instructions, installed from an absolute .tgz path. It never mentions "
        "dsh-ponytail-sync or mirelconstantin; its command table describes this "
        "adapter's upstream one-shot skills, not what dsh-ponytail-sync's three "
        "commands produce.",
        [],
    ),
    "q-web_profile-026__Wenaixi_dsh-ponytail": (
        "A DeepSeek Harness (DSH) port of [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail), maintained independently (ADR-0010).",
        "A different package: Wenaixi/dsh-ponytail is an independent port that injects "
        "the 7-rung ladder and registers zero tools. It never mentions "
        "dsh-ponytail-sync or mirelconstantin; its skill table describes this port's "
        "own skills, so it does not say what dsh-ponytail-sync's /ponytail-review, "
        "-audit and -debt produce.",
        [],
    ),
    "q-web_profile-026__gongyijie85_dsh-ponytail": (
        "dsh plugin --profile web add dsh-ponytail-skills",
        "A different package: gongyijie85/dsh-ponytail is published as "
        "dsh-ponytail-skills and registers six skills from skills/*/SKILL.md. It never "
        "mentions dsh-ponytail-sync or mirelconstantin; its skill table describes this "
        "port's skills, not the target bundle's /ponytail-review, -audit and -debt "
        "output.",
        [],
    ),
    "q-web_profile-026__shixingxingai_dsh-skill-ponytail": (
        "git clone https://github.com/shixingxingai/dsh-skill-ponytail.git",
        "A different package: @shixingxingai/dsh-skill-ponytail is a private, "
        "clone-only skill bundle with its own six skills. It never mentions "
        "dsh-ponytail-sync or mirelconstantin; its usage table describes this bundle's "
        "ponytail-review/audit/debt skills, not what the target dsh-ponytail-sync "
        "commands produce.",
        [],
    ),
}


def find_chunk(repo, quote, chunks):
    for ch in chunks:
        if quote in ch["text"]:
            return ch
    return None


def main():
    with open(BATCH, "r", encoding="utf-8") as fh:
        batch = json.load(fh)
    con = cs.connect()
    recs = []
    problems = []
    for card in batch["cards"]:
        for cand in card["candidates"]:
            pid = cand["pair_id"]
            repo = cand["repo"]
            oe, rationale, extra = ROWS[pid]
            readme = cs.get_repo(repo, con)["readme"]
            chunks = cs.repo_sections(repo, con)
            # full chunk text is needed, not the preview
            full = [cs.get_chunk(c["chunk_id"], con) for c in chunks]
            if oe not in readme:
                problems.append(f"{pid}: object_evidence not in README: {oe!r}")
            quotes = [oe] + extra
            evidence = []
            for q in quotes:
                ch = find_chunk(repo, q, full)
                if not ch:
                    problems.append(f"{pid}: quote not in any chunk: {q!r}")
                    continue
                if not (12 <= len(q) <= 400):
                    problems.append(f"{pid}: quote length {len(q)}: {q!r}")
                evidence.append({"chunk_id": ch["chunk_id"],
                                 "heading_path": ch["heading_path"],
                                 "quote": q})
            if not (8 <= len(rationale) <= 400):
                problems.append(f"{pid}: rationale length {len(rationale)}")
            recs.append({
                "schema": "phase3c1-review/v1",
                "pair_id": pid,
                "query_id": card["query_id"],
                "question_scope": "plugin_specific",
                "object_match": "different",
                "object_evidence": oe,
                "answers": "none",
                "label": "not_relevant",
                "rationale": rationale,
                "evidence": evidence,
                "judge": JUDGE,
            })
    con.close()
    if problems:
        print("PROBLEMS:")
        for p in problems:
            print("  ", p)
        sys.exit(1)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        for r in recs:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"wrote {len(recs)} records to {OUT}")


if __name__ == "__main__":
    main()
