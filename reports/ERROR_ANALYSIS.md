## Error analysis

- config: `md_cap512`, depth K=10
- failed queries (not all gold repos in top-10): 30/164 (18.3%)

| task type | failed | total |
|---|---:|---:|
| documentation_qa | 5 | 71 |
| plugin_discovery | 25 | 93 |

| failure mode | count |
|---|---:|
| multi_relevant_miss | 13 |
| unknown | 9 |
| rank_too_low | 8 |
| vocabulary_mismatch | 2 |

Queries where rank-1 missed but a gold repo was in top-10: **6**.

### Representative failures

**unknown**
- `q-advanced_dsh_user-002` — Half the time I want to show the agent something small that is on my screen, and saving a file first is a waste of a step. I'd like to grab a region and have it show up in the message I'm already writing.  
  gold: xiaoy616/dsh-screenshot-chat · retrieved: Alphainfix/wechat-clawbot, howie79794-sys/dsh-voice-polish, Anilams/dsh-session-observer · overlap=0.429
- `q-beginner-013` — Web profile, pnpm and a recent git already on the machine. I want a right-hand dock with diffs, a shell and file previews, and I don't want it to fall over when a host capability is missing.  
  gold: navid-kianfar/dsh-advanced-sidebar · retrieved: jaxhu1108/dsh-code-intelligence, raholly/dsh-temp-task, KiriuKazurei/dsh-git-tree · overlap=0.667

**rank_too_low**
- `q-advanced_dsh_user-003` — I have a screen recording of a UI bug sitting in a folder, and I want to watch it beside the conversation while I explain what goes wrong, with the clip's real resolution and frame count visible.  
  gold: XIANGDEEN/dsh-sidebar-video-player · retrieved: tyouter/dsh-recorder, davidmercer0620-ai/dsh-game-preview, BillCx330/dsh-plugin-notify-sounds · overlap=0.524
- `q-devops_infra-010` — I need something that lives outside the pnpm → sh → node process tree so it can notice the web server dying, restart it, and pick up sessions that were interrupted mid-turn, running as a systemd user unit.  
  gold: ddtcorex/dsh-maestro-core · retrieved: edusrez/dsh-smart-restart, androidly/dsh-restart-control, mkpoli/dsh-continue-all · overlap=0.652

**multi_relevant_miss**
- `q-advanced_dsh_user-005` — Before I hand a laptop back I want one conversation gone for good — transcript, attachments, every local copy of it — while the rest of my history stays exactly where it is.  
  gold: fufu1437/dsh-delete-chat · retrieved: cloudoyx/any-audio, adithyanraj03/dsh-verbose, sleep123937/dsh-assist-chat · overlap=0.579
- `q-advanced_dsh_user-006` — I want an agent to start a session with a small core tool set and pull the rest in only after it searches for them, so the first request is not carrying dozens of JSON tool schemas.  
  gold: Anionex/dsh-tool-search · retrieved: vibeinging/dsh-tool-search, imaused/dsh-mcp-bridge, LuminariSoftwares/tool-guardian · overlap=0.55

**vocabulary_mismatch**
- `q-devops_infra-003` — Most of my jobs run unattended and I wander off, so I want a short audible cue at the exact moment a turn finishes or the agent stops and waits for me to approve something.  
  gold: uAcharGG/dsh-ui-chime · retrieved: mkpoli/dsh-finish-sound, DevTarlow/dsh-response-chime, furkancak1r/dsh-composer-plus · overlap=0.125
- `q-technical_power_user-001` — I want the assistant to actually look at a screenshot I paste and describe what is in it, and it should keep going if the first vision API I configured starts rejecting requests.  
  gold: huashenglian/dsh-her-eyes · retrieved: mengruoa/dsh-vision-toolkit, Anionex/dsh-vision-toolkit, ashafizullah/dsh-telegram · overlap=0.059

