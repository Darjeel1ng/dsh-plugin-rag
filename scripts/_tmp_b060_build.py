# -*- coding: utf-8 -*-
"""Build batch_060 judgments with verbatim evidence quotes extracted from chunks."""
import json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content_store

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
batch = json.load(open(os.path.join(BASE, 'data/phase3c/batches/batch_060.json'), encoding='utf-8'))
cards = batch['cards']
con = content_store.connect()

JUDGE = 'deepseek-flash'

Q14 = [
    ('works on the DSH 0.2.2 release line', 'unconfirmed', 'The README never mentions 0.2.2.'),
    ('attach a note to an approval decision', 'missing', 'No user-authored note on an approval decision is documented.'),
    ('the model reads that reason on its next step', 'missing', 'No user-authored reason is delivered to the model.'),
    ('the switches kept in this browser only', 'missing', 'Settings are profile-patch configuration, not browser state.'),
]
Q16 = [
    ('the difference between `check` and `plan` when holding a reviewed lockfile', 'missing', 'No lockfile or check-versus-plan distinction is documented.'),
    ('what makes `apply` actually write', 'missing', 'No apply command is documented.'),
    ('which exit code means drift', 'missing', 'No exit-code contract is documented.'),
]
Q17 = [
    ('a six-field Cron expression', 'missing', 'Only standard 5-field expressions are documented.'),
    ('a `when_idle` mode that defers outside Beijing peak hours', 'missing', 'When-idle and Beijing peak-hour behaviour are not documented.'),
    ('an HTTP POST that only accepts an `X-DSH-Scheduled-Tasks` header', 'missing', 'No such HTTP header requirement is documented.'),
]

records = []

def add(pair_id, label, rationale, constraints, evidence, context_used):
    records.append({
        'schema': 'phase3c-judgment/v1',
        'pair_id': pair_id,
        'label': label,
        'rationale': rationale,
        'constraints': [{'constraint': c, 'status': s, 'note': n} for c, s, n in constraints],
        'evidence': evidence,
        'context_used': context_used,
        'judge': JUDGE,
    })

def ev(repo, chunk_id, start, end):
    row = content_store.get_chunk(chunk_id, con)
    assert row and row['repo'] == repo, (repo, chunk_id, row and row['repo'])
    text = row['text']
    i = text.index(start)
    j = text.index(end, i) + len(end)
    quote = text[i:j]
    assert 12 <= len(quote) <= 400, (chunk_id, len(quote))
    assert quote in content_store.get_repo(repo, con)['readme']
    return {'chunk_id': chunk_id, 'heading_path': row['heading_path'], 'quote': quote}

# ---------------------------------------------------------------- q-web_profile-014
add('q-web_profile-014__tappass_dsh-governance', 'not_relevant',
    'TapPass is a policy decision layer: it intercepts tool calls and returns allow, deny or needs_approval with a policy reason, but documents no user-authored note attached to an approval decision, and its settings live in the profile patch, not the browser.',
    [
        ('works on the DSH 0.2.2 release line', 'unconfirmed', 'No 0.2.2 compatibility statement.'),
        ('attach a note to an approval decision', 'missing', 'Decisions carry a policy reason, not a user note.'),
        ('the model reads that reason on its next step', 'missing', 'Only the policy reason reaches the model.'),
        ('the switches kept in this browser only', 'missing', 'Configuration lives in the profile patch.'),
    ], [], 'full_readme')

add('q-web_profile-014__marksimZ_dsh-approval-guide', 'not_relevant',
    'A read-only explainer of pending approvals: the README explicitly says it never offers Allow/Deny and leaves the native card untouched, so no user note can be attached to the decision; only its display switches are browser-side.',
    [
        ('works on the DSH 0.2.2 release line', 'unconfirmed', 'No 0.2.2 compatibility statement.'),
        ('attach a note to an approval decision', 'missing', 'It only explains the pending approval; it cannot annotate the decision.'),
        ('the model reads that reason on its next step', 'missing', 'Nothing the user writes reaches the model.'),
        ('the switches kept in this browser only', 'satisfied', 'Display switches live in the browser-side __DSH_APPROVAL_GUIDE_CONFIG__.'),
    ], [], 'full_readme')

add('q-web_profile-014__LAwLi3tCoding_dsh-approval-review', 'not_relevant',
    'A Codex-style auto-approval reviewer: the reviewer model\'s rationale is appended to the refused tool result, but there is no user-authored note attached to an approval decision, and all tunables live in the bundle\'s cordis.patch.yml row rather than in the browser.',
    [
        ('works on the DSH 0.2.2 release line', 'satisfied', 'The source build targets DSH 0.2.2-rc.2.'),
        ('attach a note to an approval decision', 'missing', 'The rationale is written by the reviewer model, not by the user.'),
        ('the model reads that reason on its next step', 'missing', 'Only the reviewer rationale reaches the tool result.'),
        ('the switches kept in this browser only', 'missing', 'All tunables live in cordis.patch.yml.'),
    ], [], 'full_readme')

add('q-web_profile-014__drm-nz_dsh-model-advanced', 'not_relevant',
    'Per-model default reasoning effort and image handoff for text-only models; the README documents nothing about approvals, notes or browser-local switches.',
    [
        ('works on the DSH 0.2.2 release line', 'satisfied', '0.1.1 moved to prepareCall after 0.2.2 builds rejected the old seam.'),
        ('attach a note to an approval decision', 'missing', 'No approval functionality at all.'),
        ('the model reads that reason on its next step', 'missing', 'No approval note is involved.'),
        ('the switches kept in this browser only', 'missing', 'Settings are stored in the plugin settings namespace.'),
    ], [], 'full_readme')

add('q-web_profile-014__huadao1145_dsh-dynamic-todo-board', 'not_relevant',
    'A cross-session TODO board: its `note` action writes a reminder on a todo row that is later dispatched to the model, not a note attached to an approval decision; settings live in board.json and only layout uses localStorage.',
    [
        ('works on the DSH 0.2.2 release line', 'satisfied', 'Compatibility was retested on 0.2.2-rc.1.'),
        ('attach a note to an approval decision', 'missing', 'Notes attach to todo rows, not approval decisions.'),
        ('the model reads that reason on its next step', 'missing', 'The note is sent with a dispatched task, not after an approval decision.'),
        ('the switches kept in this browser only', 'missing', 'Board settings are host-side; localStorage only keeps layout.'),
    ], [], 'full_readme')

add('q-web_profile-014__onefl666_dsh-great-plan', 'not_relevant',
    'A plan-execution plugin: approving a plan can hand the user\'s plan-mode instructions to a fresh session, but there is no note field on the approval decision itself, and its switches are stored by the Host.',
    [
        ('works on the DSH 0.2.2 release line', 'satisfied', 'Requires DSH Web 0.2.2-rc.3 or newer.'),
        ('attach a note to an approval decision', 'missing', 'The handoff carries plan-mode instructions, not a note on the approval.'),
        ('the model reads that reason on its next step', 'missing', 'The handoff text is not a user reason attached to an approval decision.'),
        ('the switches kept in this browser only', 'missing', 'Settings are stored by the Host and survive reloads.'),
    ], [], 'full_readme')

# ---------------------------------------------------------------- q-web_profile-016
add('q-web_profile-016__wbb316_dsh-profile-sync', 'partially_relevant',
    'Closest match: it documents a reviewed plan.json consumed by apply and an exit-code contract where apply exit 3 means the post-install verification failed, but `check` is a pre-install self-test and no lockfile or check-versus-plan distinction is documented.',
    [
        ('the difference between `check` and `plan` when holding a reviewed lockfile', 'missing', 'check is a pre-install self-test; plan computes a profile diff; no lockfile.'),
        ('what makes `apply` actually write', 'satisfied', 'apply executes the reviewed plan.json and first checks the target is not running.'),
        ('which exit code means drift', 'satisfied', 'apply exit 3 means the verification failed (manifest written but package not installed).'),
    ],
    [ev('wbb316/dsh-profile-sync', 'md_cap512-f8441faa35a6d950',
        '应用计划（会先查目标端是否还在运行）', 'plan.json>"'),
     ev('wbb316/dsh-profile-sync', 'md_cap512-f8441faa35a6d950',
        '| 3 | 核对不通过', '包没装） |')],
    'full_readme')

add('q-web_profile-016__AuraxM_dsh-plugin-confirm-check', 'not_relevant',
    'Confirm Mode gates work with one permission application and tracks drift in a periodic reminder; it has no check/plan/apply commands, no reviewed lockfile, and no drift exit code.',
    [
        ('the difference between `check` and `plan` when holding a reviewed lockfile', 'missing', 'No check or plan commands.'),
        ('what makes `apply` actually write', 'missing', 'No apply command.'),
        ('which exit code means drift', 'missing', 'Drift is counted in reminders, not signalled by an exit code.'),
    ], [], 'excerpt')

add('q-web_profile-016__Bear0117_dsh-plan-checkup', 'not_relevant',
    'It reads a submitted plan step by step before approval and never blocks, rewrites or applies it; there is no reviewed lockfile, no apply, and no exit-code contract.',
    [
        ('the difference between `check` and `plan` when holding a reviewed lockfile', 'missing', 'It checks a plan but has no plan command, lockfile or apply.'),
        ('what makes `apply` actually write', 'missing', 'It never applies anything.'),
        ('which exit code means drift', 'missing', 'No exit-code contract.'),
    ], [], 'excerpt')

add('q-web_profile-016__Dawnivers_dsh-orchestrator', 'not_relevant',
    'A multi-model planner/worker/reviewer orchestration plugin; its plan, check and review vocabulary concerns task orchestration, not a lockfile-driven check/plan/apply flow or a drift exit code.',
    [
        ('the difference between `check` and `plan` when holding a reviewed lockfile', 'missing', 'No lockfile or check/plan/apply commands.'),
        ('what makes `apply` actually write', 'missing', 'No apply command.'),
        ('which exit code means drift', 'missing', 'No drift exit code.'),
    ], [], 'excerpt')

add('q-web_profile-016__0disoft_dsh-ci-diet', 'not_relevant',
    'A GitHub Actions runner-time optimizer: it previews YAML patches and applies them after approval and digest checks, but it documents no check-versus-plan distinction for a reviewed lockfile and no drift exit code.',
    [
        ('the difference between `check` and `plan` when holding a reviewed lockfile', 'missing', 'scan/preview/apply for CI YAML; no check command or lockfile.'),
        ('what makes `apply` actually write', 'satisfied', 'apply rewrites the planned bytes after a human approves the plan digest.'),
        ('which exit code means drift', 'missing', 'No drift exit code is documented.'),
    ], [], 'full_readme')

add('q-web_profile-016__liyixuan201211_dsh-rewind', 'not_relevant',
    'An undo/snapshot tool: it prints an undo plan and applies it only with --yes, and its status exit 3 means the tree differs from the last snapshot, but there is no check command, reviewed lockfile or apply-from-lockfile workflow.',
    [
        ('the difference between `check` and `plan` when holding a reviewed lockfile', 'missing', 'status versus undo, not check versus plan, and no lockfile.'),
        ('what makes `apply` actually write', 'satisfied', 'undo --yes applies the printed plan; without it exit 4 changes nothing.'),
        ('which exit code means drift', 'satisfied', 'status exit 3 means the tree differs from the last snapshot.'),
    ], [], 'full_readme')

add('q-web_profile-016__SenmuuuuW_dsh-whale-report', 'not_relevant',
    'An observability and annual-report plugin: it can apply a predefined config mutation and verify it, but there is no lockfile, no check/plan/apply command set and no drift exit code.',
    [
        ('the difference between `check` and `plan` when holding a reviewed lockfile', 'missing', 'No check/plan commands or lockfile.'),
        ('what makes `apply` actually write', 'missing', 'Apply is only a config-mutation proposal, not a lockfile apply.'),
        ('which exit code means drift', 'missing', 'No drift exit code.'),
    ], [], 'excerpt')

add('q-web_profile-016__wyk4447_dsh-diff-review', 'not_relevant',
    'A pre-write diff review panel: the model pauses before writing and the user accepts or rejects the change, but there is no check/plan/apply command set, no reviewed lockfile and no drift exit code.',
    [
        ('the difference between `check` and `plan` when holding a reviewed lockfile', 'missing', 'No check/plan commands or lockfile.'),
        ('what makes `apply` actually write', 'missing', 'Accepting a diff writes the file; there is no apply command.'),
        ('which exit code means drift', 'missing', 'No exit-code contract.'),
    ], [], 'excerpt')

add('q-web_profile-016__bonerush_dsh-obsidian-mem', 'not_relevant',
    'A Markdown memory plugin for Obsidian: its reviewed apply only publishes or supersedes a memory note, and there is no lockfile, no check/plan command pair and no drift exit code.',
    [
        ('the difference between `check` and `plan` when holding a reviewed lockfile', 'missing', 'No check/plan commands or lockfile.'),
        ('what makes `apply` actually write', 'missing', 'apply publishes a memory note, not a reviewed lockfile.'),
        ('which exit code means drift', 'missing', 'No drift exit code.'),
    ], [], 'excerpt')

add('q-web_profile-016__sunruize93-cmyk_dsh-benign-exit', 'not_relevant',
    'It annotates benign non-zero bash exit codes so the model does not over-investigate them; it has no lockfile, no check/plan/apply commands and no drift exit code.',
    [
        ('the difference between `check` and `plan` when holding a reviewed lockfile', 'missing', 'No check/plan commands or lockfile.'),
        ('what makes `apply` actually write', 'missing', 'No apply command.'),
        ('which exit code means drift', 'missing', 'It only annotates benign codes such as grep exit 1.'),
    ], [], 'excerpt')

add('q-web_profile-016__STARKTANG108_deepseek-doctor', 'not_relevant',
    'A read-only codebase health check with scan, review and dry-run fix modes; it never modifies files, and there is no lockfile-based check/plan/apply flow or drift exit code.',
    [
        ('the difference between `check` and `plan` when holding a reviewed lockfile', 'missing', 'No lockfile or check/plan/apply flow.'),
        ('what makes `apply` actually write', 'missing', 'The fix mode is dry-run only and never writes.'),
        ('which exit code means drift', 'missing', 'No drift exit code.'),
    ], [], 'excerpt')

add('q-web_profile-016__emiltsoi_dsh-fleet-mesh', 'not_relevant',
    'A session-aware agent-to-agent mesh relay with Ed25519 signing and delivery policy; it has no lockfile, no check/plan/apply commands and no drift exit code.',
    [
        ('the difference between `check` and `plan` when holding a reviewed lockfile', 'missing', 'No check/plan commands or lockfile.'),
        ('what makes `apply` actually write', 'missing', 'No apply command.'),
        ('which exit code means drift', 'missing', 'No drift exit code.'),
    ], [], 'excerpt')

# ---------------------------------------------------------------- q-web_profile-017
add('q-web_profile-017__peng-huiyang_cronjob-dsh-plugin', 'partially_relevant',
    'A machine-level cron scheduler: it supports 5/6/7-field cron expressions and has a whenIdle delivery flag, but no Beijing peak-hour deferral and its HTTP routes use same-origin checks, not an X-DSH-Scheduled-Tasks header.',
    [
        ('a six-field Cron expression', 'satisfied', 'Real cron expressions of 5/6/7 fields are supported.'),
        ('a `when_idle` mode that defers outside Beijing peak hours', 'missing', 'whenIdle is a delivery flag, but no Beijing peak-hour deferral.'),
        ('an HTTP POST that only accepts an `X-DSH-Scheduled-Tasks` header', 'missing', 'Routes use same-origin validation, not this header.'),
    ],
    [ev('peng-huiyang/cronjob-dsh-plugin', 'md_cap512-dff630f4c0ce87e2',
        '**真实 cron 表达式**', '`croner`'),
     ev('peng-huiyang/cronjob-dsh-plugin', 'md_cap512-039eb46b7a06814f',
        '| `fire` |', '+ `followup`） |')],
    'full_readme')

add('q-web_profile-017__Mappedinfo_dsh-cron-scheduler', 'partially_relevant',
    'Core cron scheduling is documented via the system crontab, but it explicitly supports complete 5-field expressions only, and there is no when_idle Beijing peak-hour deferral or X-DSH-Scheduled-Tasks HTTP header.',
    [
        ('a six-field Cron expression', 'missing', 'Only complete 5-field expressions and @-macros are supported.'),
        ('a `when_idle` mode that defers outside Beijing peak hours', 'missing', 'No when-idle or peak-hour behaviour.'),
        ('an HTTP POST that only accepts an `X-DSH-Scheduled-Tasks` header', 'missing', 'No HTTP POST API is documented.'),
    ],
    [ev('Mappedinfo/dsh-cron-scheduler', 'md_cap512-b36635a90521646e',
        '支持完整 5 字段 Cron 表达式', '@monthly`')],
    'full_readme')

add('q-web_profile-017__AlexZhou19871030_dsh-cron-scheduler', 'partially_relevant',
    'A Linux-crontab-style scheduler that supports both standard 5-field and second-precision 6-field cron expressions; it documents no when_idle Beijing peak-hour deferral and no X-DSH-Scheduled-Tasks HTTP header.',
    [
        ('a six-field Cron expression', 'satisfied', 'The 6-field second-precision form is supported.'),
        ('a `when_idle` mode that defers outside Beijing peak hours', 'missing', 'No when-idle or peak-hour behaviour.'),
        ('an HTTP POST that only accepts an `X-DSH-Scheduled-Tasks` header', 'missing', 'No HTTP POST API is documented.'),
    ],
    [ev('AlexZhou19871030/dsh-cron-scheduler', 'md_cap512-924aadc2fe7a52e3',
        '标准 5 段 cron 表达式', '`秒 分 时 日 月 周`')],
    'full_readme')

add('q-web_profile-017__AmeliaCai67_dsh-cron', 'partially_relevant',
    'A cron scheduler for bash commands using standard 5-field expressions; six-field cron, a when_idle Beijing peak-hour deferral and the X-DSH-Scheduled-Tasks header are all absent.',
    [
        ('a six-field Cron expression', 'missing', 'Only standard 5-field expressions are supported.'),
        ('a `when_idle` mode that defers outside Beijing peak hours', 'missing', 'No when-idle or peak-hour behaviour.'),
        ('an HTTP POST that only accepts an `X-DSH-Scheduled-Tasks` header', 'missing', 'No such HTTP header requirement.'),
    ],
    [ev('AmeliaCai67/dsh-cron', 'md_cap512-20246c9b0e3f0a40',
        'Schedule bash commands with standard 5-field cron expressions', 'cron expressions')],
    'full_readme')

add('q-web_profile-017__squirrel20_dsh-cron', 'partially_relevant',
    'A host-side cron job scheduler with 5-field cron expressions and IANA time zones; it documents no when_idle mode or Beijing peak-hour deferral, and its web writes use an Authorization Bearer token rather than an X-DSH-Scheduled-Tasks header.',
    [
        ('a six-field Cron expression', 'missing', 'Only 5-field cron expressions are supported.'),
        ('a `when_idle` mode that defers outside Beijing peak hours', 'missing', 'No when-idle mode or peak-hour deferral.'),
        ('an HTTP POST that only accepts an `X-DSH-Scheduled-Tasks` header', 'missing', 'Web writes use Authorization: Bearer webControlToken.'),
    ],
    [ev('squirrel20/dsh-cron', 'md_cap512-d8af558ea6db2bdf',
        '`cron` (5-field expression', 'never consulted)')],
    'full_readme')

add('q-web_profile-017__StarChen-Cycler_dsh-ctl', 'partially_relevant',
    'A loopback HTTP control plane whose schedule route accepts a cron {expression, time_zone} selector, but the field count is unstated, there is no when_idle Beijing peak-hour deferral, and no X-DSH-Scheduled-Tasks header requirement.',
    [
        ('a six-field Cron expression', 'unconfirmed', 'A cron expression selector exists, but the field count is not stated.'),
        ('a `when_idle` mode that defers outside Beijing peak hours', 'missing', 'It wakes idle sessions but has no peak-hour deferral.'),
        ('an HTTP POST that only accepts an `X-DSH-Scheduled-Tasks` header', 'missing', 'No X-DSH-Scheduled-Tasks header requirement.'),
    ],
    [ev('StarChen-Cycler/dsh-ctl', 'md_cap512-3114375d23e65b28',
        'Timing selectors are mutually exclusive', 'or `at`.')],
    'full_readme')

# ------------------------------------------------------------------- validation
assert len(records) == len(cards) == 24, (len(records), len(cards))
card_by_pair = {c['pair_id']: c for c in cards}
assert set(r['pair_id'] for r in records) == set(card_by_pair)
for r in records:
    c = card_by_pair[r['pair_id']]
    assert r['label'] in {'relevant', 'partially_relevant', 'not_relevant', 'ambiguous'}
    assert 8 <= len(r['rationale']) <= 400, (r['pair_id'], len(r['rationale']))
    if r['label'] in {'relevant', 'partially_relevant'}:
        assert r['evidence'] and all(e['quote'] for e in r['evidence'])
    for e in r['evidence']:
        e['quote'] = re.sub(r'\s+', ' ', e['quote'])
        readme = content_store.get_repo(c['repo'], con)['readme']
        assert e['quote'] in re.sub(r'\s+', ' ', readme), (r['pair_id'], e['quote'][:60])
        assert 12 <= len(e['quote']) <= 400
    for x in r['constraints']:
        assert x['status'] in {'satisfied', 'missing', 'unconfirmed'}

out = os.path.join(BASE, 'data/phase3c/out/batch_060.jsonl')
os.makedirs(os.path.dirname(out), exist_ok=True)
with open(out, 'w', encoding='utf-8', newline='\n') as f:
    for r in records:
        f.write(json.dumps(r, ensure_ascii=False) + '\n')

from collections import Counter
print('wrote', out, 'records', len(records))
print(Counter(r['label'] for r in records))
for r in records:
    print(r['pair_id'], r['label'], len(r['rationale']), [e['chunk_id'] for e in r['evidence']])
