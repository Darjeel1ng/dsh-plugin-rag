# Phase 4 English test — scores (independent recompute)

- questions: **164** (plugin_discovery 93 / documentation_qa 71)
- **macro F_ans (primary): 0.6575**
- micro F_ans: 0.6352 (202/318)
- facts with gold support in prompt: 206/318
- citation-support rate among expressed facts: 0.9224 (202/219)

## By task type

| type | questions | macro F_ans | micro | facts answered | facts | in prompt |
|---|---:|---:|---:|---:|---:|---:|
| plugin_discovery | 93 | 0.6398 | 0.5952 | 100 | 168 | 104 |
| documentation_qa | 71 | 0.6808 | 0.6800 | 102 | 150 | 102 |

## Per question (numerator / denominator)

| question | type | facts | f_ans | trunc |
|---|---|---:|---:|---|
| q-advanced_dsh_user-002 | plugin_discovery | 0/1 | 0.0000 |  |
| q-advanced_dsh_user-003 | plugin_discovery | 0/2 | 0.0000 | yes |
| q-advanced_dsh_user-005 | plugin_discovery | 0/1 | 0.0000 |  |
| q-advanced_dsh_user-006 | plugin_discovery | 1/1 | 1.0000 | yes |
| q-advanced_dsh_user-007 | plugin_discovery | 1/2 | 0.5000 | yes |
| q-advanced_dsh_user-008 | plugin_discovery | 2/2 | 1.0000 | yes |
| q-advanced_dsh_user-011 | plugin_discovery | 0/2 | 0.0000 |  |
| q-advanced_dsh_user-013 | plugin_discovery | 0/3 | 0.0000 | yes |
| q-advanced_dsh_user-018 | plugin_discovery | 2/2 | 1.0000 |  |
| q-advanced_dsh_user-019 | plugin_discovery | 2/3 | 0.6667 |  |
| q-advanced_dsh_user-020 | plugin_discovery | 2/2 | 1.0000 | yes |
| q-advanced_dsh_user-022 | documentation_qa | 0/2 | 0.0000 |  |
| q-advanced_dsh_user-026 | documentation_qa | 2/2 | 1.0000 |  |
| q-advanced_dsh_user-031 | documentation_qa | 1/1 | 1.0000 |  |
| q-beginner-004 | plugin_discovery | 2/2 | 1.0000 | yes |
| q-beginner-007 | plugin_discovery | 1/1 | 1.0000 | yes |
| q-beginner-008 | plugin_discovery | 2/2 | 1.0000 | yes |
| q-beginner-012 | plugin_discovery | 0/3 | 0.0000 |  |
| q-beginner-013 | plugin_discovery | 0/2 | 0.0000 | yes |
| q-beginner-019 | plugin_discovery | 2/2 | 1.0000 | yes |
| q-beginner-020 | plugin_discovery | 2/2 | 1.0000 |  |
| q-beginner-021 | documentation_qa | 3/3 | 1.0000 |  |
| q-beginner-024 | documentation_qa | 2/2 | 1.0000 |  |
| q-beginner-026 | documentation_qa | 1/1 | 1.0000 | yes |
| q-beginner-028 | documentation_qa | 2/2 | 1.0000 |  |
| q-beginner-029 | documentation_qa | 2/2 | 1.0000 |  |
| q-beginner-031 | documentation_qa | 0/2 | 0.0000 | yes |
| q-beginner-032 | documentation_qa | 0/2 | 0.0000 | yes |
| q-devops_infra-002 | plugin_discovery | 1/1 | 1.0000 | yes |
| q-devops_infra-003 | plugin_discovery | 1/1 | 1.0000 | yes |
| q-devops_infra-004 | plugin_discovery | 1/1 | 1.0000 | yes |
| q-devops_infra-005 | plugin_discovery | 1/1 | 1.0000 | yes |
| q-devops_infra-006 | plugin_discovery | 0/1 | 0.0000 | yes |
| q-devops_infra-008 | plugin_discovery | 1/3 | 0.3333 | yes |
| q-devops_infra-009 | plugin_discovery | 1/2 | 0.5000 | yes |
| q-devops_infra-010 | plugin_discovery | 1/1 | 1.0000 | yes |
| q-devops_infra-011 | plugin_discovery | 1/2 | 0.5000 | yes |
| q-devops_infra-013 | plugin_discovery | 2/2 | 1.0000 | yes |
| q-devops_infra-015 | plugin_discovery | 0/2 | 0.0000 | yes |
| q-devops_infra-023 | documentation_qa | 2/2 | 1.0000 |  |
| q-devops_infra-024 | documentation_qa | 1/2 | 0.5000 |  |
| q-devops_infra-026 | documentation_qa | 2/2 | 1.0000 |  |
| q-devops_infra-031 | documentation_qa | 1/2 | 0.5000 |  |
| q-devops_infra-032 | documentation_qa | 2/2 | 1.0000 | yes |
| q-devops_infra-034 | documentation_qa | 2/2 | 1.0000 |  |
| q-devops_infra-035 | documentation_qa | 0/2 | 0.0000 |  |
| q-plugin_developer-002 | plugin_discovery | 2/2 | 1.0000 | yes |
| q-plugin_developer-003 | plugin_discovery | 1/1 | 1.0000 | yes |
| q-plugin_developer-005 | plugin_discovery | 0/1 | 0.0000 |  |
| q-plugin_developer-007 | plugin_discovery | 1/1 | 1.0000 |  |
| q-plugin_developer-009 | plugin_discovery | 3/3 | 1.0000 | yes |
| q-plugin_developer-010 | plugin_discovery | 1/1 | 1.0000 | yes |
| q-plugin_developer-014 | plugin_discovery | 0/1 | 0.0000 | yes |
| q-plugin_developer-016 | plugin_discovery | 1/1 | 1.0000 | yes |
| q-plugin_developer-017 | plugin_discovery | 1/1 | 1.0000 |  |
| q-plugin_developer-021 | documentation_qa | 3/3 | 1.0000 |  |
| q-plugin_developer-022 | documentation_qa | 2/2 | 1.0000 |  |
| q-plugin_developer-023 | documentation_qa | 1/2 | 0.5000 | yes |
| q-plugin_developer-024 | documentation_qa | 1/2 | 0.5000 |  |
| q-plugin_developer-025 | documentation_qa | 2/2 | 1.0000 |  |
| q-plugin_developer-027 | documentation_qa | 2/2 | 1.0000 |  |
| q-plugin_developer-028 | documentation_qa | 2/2 | 1.0000 |  |
| q-plugin_developer-029 | documentation_qa | 2/2 | 1.0000 |  |
| q-plugin_developer-030 | documentation_qa | 0/3 | 0.0000 |  |
| q-plugin_developer-032 | documentation_qa | 2/2 | 1.0000 |  |
| q-plugin_developer-033 | documentation_qa | 2/2 | 1.0000 |  |
| q-plugin_developer-035 | documentation_qa | 2/2 | 1.0000 |  |
| q-security_privacy-001 | plugin_discovery | 2/2 | 1.0000 | yes |
| q-security_privacy-004 | plugin_discovery | 2/3 | 0.6667 | yes |
| q-security_privacy-005 | plugin_discovery | 0/3 | 0.0000 |  |
| q-security_privacy-006 | plugin_discovery | 1/2 | 0.5000 | yes |
| q-security_privacy-007 | plugin_discovery | 2/2 | 1.0000 |  |
| q-security_privacy-010 | plugin_discovery | 1/1 | 1.0000 | yes |
| q-security_privacy-013 | plugin_discovery | 1/2 | 0.5000 | yes |
| q-security_privacy-015 | plugin_discovery | 0/3 | 0.0000 | yes |
| q-security_privacy-018 | plugin_discovery | 1/1 | 1.0000 |  |
| q-security_privacy-019 | plugin_discovery | 1/1 | 1.0000 |  |
| q-security_privacy-020 | plugin_discovery | 1/1 | 1.0000 |  |
| q-security_privacy-021 | documentation_qa | 1/2 | 0.5000 |  |
| q-security_privacy-023 | documentation_qa | 0/2 | 0.0000 |  |
| q-security_privacy-024 | documentation_qa | 2/2 | 1.0000 |  |
| q-security_privacy-026 | documentation_qa | 3/3 | 1.0000 |  |
| q-security_privacy-027 | documentation_qa | 2/2 | 1.0000 | yes |
| q-security_privacy-031 | documentation_qa | 0/3 | 0.0000 |  |
| q-technical_power_user-001 | plugin_discovery | 0/1 | 0.0000 | yes |
| q-technical_power_user-004 | plugin_discovery | 1/1 | 1.0000 | yes |
| q-technical_power_user-008 | plugin_discovery | 1/2 | 0.5000 | yes |
| q-technical_power_user-009 | plugin_discovery | 2/2 | 1.0000 |  |
| q-technical_power_user-013 | plugin_discovery | 0/3 | 0.0000 | yes |
| q-technical_power_user-014 | plugin_discovery | 0/3 | 0.0000 | yes |
| q-technical_power_user-017 | plugin_discovery | 2/2 | 1.0000 | yes |
| q-technical_power_user-019 | plugin_discovery | 2/2 | 1.0000 | yes |
| q-technical_power_user-021 | documentation_qa | 2/2 | 1.0000 |  |
| q-technical_power_user-025 | documentation_qa | 2/2 | 1.0000 |  |
| q-technical_power_user-026 | documentation_qa | 1/2 | 0.5000 | yes |
| q-technical_power_user-028 | documentation_qa | 1/1 | 1.0000 |  |
| q-technical_power_user-030 | documentation_qa | 0/2 | 0.0000 |  |
| q-technical_power_user-035 | documentation_qa | 1/2 | 0.5000 |  |
| q-troubleshooting-002 | plugin_discovery | 1/1 | 1.0000 | yes |
| q-troubleshooting-003 | plugin_discovery | 0/1 | 0.0000 | yes |
| q-troubleshooting-005 | plugin_discovery | 1/1 | 1.0000 |  |
| q-troubleshooting-008 | plugin_discovery | 1/1 | 1.0000 | yes |
| q-troubleshooting-009 | plugin_discovery | 1/1 | 1.0000 |  |
| q-troubleshooting-011 | plugin_discovery | 3/3 | 1.0000 |  |
| q-troubleshooting-012 | plugin_discovery | 3/3 | 1.0000 | yes |
| q-troubleshooting-014 | plugin_discovery | 1/2 | 0.5000 |  |
| q-troubleshooting-015 | plugin_discovery | 1/3 | 0.3333 | yes |
| q-troubleshooting-018 | plugin_discovery | 2/2 | 1.0000 |  |
| q-troubleshooting-029 | documentation_qa | 2/2 | 1.0000 |  |
| q-troubleshooting-031 | documentation_qa | 3/3 | 1.0000 |  |
| q-troubleshooting-032 | documentation_qa | 2/2 | 1.0000 |  |
| q-troubleshooting-033 | documentation_qa | 1/2 | 0.5000 |  |
| q-vague_requirement-001 | plugin_discovery | 0/1 | 0.0000 |  |
| q-vague_requirement-002 | plugin_discovery | 0/1 | 0.0000 | yes |
| q-vague_requirement-003 | plugin_discovery | 1/1 | 1.0000 | yes |
| q-vague_requirement-006 | plugin_discovery | 1/1 | 1.0000 | yes |
| q-vague_requirement-008 | plugin_discovery | 1/1 | 1.0000 |  |
| q-vague_requirement-009 | plugin_discovery | 0/1 | 0.0000 |  |
| q-vague_requirement-012 | plugin_discovery | 0/3 | 0.0000 |  |
| q-vague_requirement-013 | plugin_discovery | 2/2 | 1.0000 | yes |
| q-vague_requirement-014 | plugin_discovery | 0/2 | 0.0000 | yes |
| q-vague_requirement-017 | plugin_discovery | 3/3 | 1.0000 |  |
| q-vague_requirement-018 | plugin_discovery | 1/2 | 0.5000 |  |
| q-vague_requirement-020 | plugin_discovery | 0/1 | 0.0000 | yes |
| q-vague_requirement-021 | documentation_qa | 1/2 | 0.5000 | yes |
| q-vague_requirement-023 | documentation_qa | 0/1 | 0.0000 | yes |
| q-vague_requirement-024 | documentation_qa | 2/2 | 1.0000 | yes |
| q-vague_requirement-025 | documentation_qa | 0/2 | 0.0000 | yes |
| q-vague_requirement-026 | documentation_qa | 0/2 | 0.0000 |  |
| q-vague_requirement-028 | documentation_qa | 1/1 | 1.0000 |  |
| q-vague_requirement-030 | documentation_qa | 0/2 | 0.0000 |  |
| q-vague_requirement-031 | documentation_qa | 0/2 | 0.0000 | yes |
| q-vague_requirement-032 | documentation_qa | 0/2 | 0.0000 |  |
| q-vague_requirement-033 | documentation_qa | 4/4 | 1.0000 |  |
| q-vague_requirement-034 | documentation_qa | 2/2 | 1.0000 |  |
| q-vague_requirement-035 | documentation_qa | 2/2 | 1.0000 |  |
| q-web_profile-004 | plugin_discovery | 1/1 | 1.0000 |  |
| q-web_profile-005 | plugin_discovery | 1/1 | 1.0000 |  |
| q-web_profile-008 | plugin_discovery | 1/1 | 1.0000 | yes |
| q-web_profile-011 | plugin_discovery | 1/3 | 0.3333 | yes |
| q-web_profile-012 | plugin_discovery | 2/3 | 0.6667 |  |
| q-web_profile-013 | plugin_discovery | 2/3 | 0.6667 | yes |
| q-web_profile-015 | plugin_discovery | 2/3 | 0.6667 | yes |
| q-web_profile-019 | plugin_discovery | 1/3 | 0.3333 |  |
| q-web_profile-020 | plugin_discovery | 1/2 | 0.5000 |  |
| q-web_profile-021 | documentation_qa | 1/2 | 0.5000 |  |
| q-web_profile-023 | documentation_qa | 3/3 | 1.0000 |  |
| q-web_profile-025 | documentation_qa | 2/2 | 1.0000 |  |
| q-web_profile-028 | documentation_qa | 0/2 | 0.0000 |  |
| q-windows_desktop-005 | plugin_discovery | 2/2 | 1.0000 | yes |
| q-windows_desktop-006 | plugin_discovery | 1/1 | 1.0000 | yes |
| q-windows_desktop-009 | plugin_discovery | 1/2 | 0.5000 | yes |
| q-windows_desktop-014 | plugin_discovery | 1/3 | 0.3333 | yes |
| q-windows_desktop-018 | plugin_discovery | 1/2 | 0.5000 |  |
| q-windows_desktop-021 | documentation_qa | 2/2 | 1.0000 |  |
| q-windows_desktop-023 | documentation_qa | 3/3 | 1.0000 |  |
| q-windows_desktop-025 | documentation_qa | 2/2 | 1.0000 |  |
| q-windows_desktop-027 | documentation_qa | 3/3 | 1.0000 | yes |
| q-windows_desktop-028 | documentation_qa | 1/3 | 0.3333 |  |
| q-windows_desktop-029 | documentation_qa | 2/2 | 1.0000 |  |
| q-windows_desktop-030 | documentation_qa | 0/3 | 0.0000 |  |
| q-windows_desktop-031 | documentation_qa | 0/2 | 0.0000 |  |
| q-windows_desktop-033 | documentation_qa | 2/2 | 1.0000 |  |
| q-windows_desktop-035 | documentation_qa | 2/2 | 1.0000 |  |

## Error attribution (missed facts)

| error | facts |
|---|---:|
| passage_not_in_context | 54 |
| repo_not_retrieved | 33 |
| citation_not_supporting | 17 |
| generation_error | 12 |

## Unknown conditions

- kept `doc_gap`: 0/0
- distribution: {}

## Latency (warm, per question)

| stage | n | P50 ms | P95 ms |
|---|---:|---:|---:|
| retrieval_ms | 163 | 91.012 | 103.986 |
| evidence_ms | 164 | 61.43 | 85.123 |
| generation_ms | 164 | 22292.655 | 28002.732 |
| end_to_end_sum_ms | 163 | 22478.32 | 28167.159 |

- cold start: {'model_load_s': 13.26, 'warmup_s': 15.98, 'note': 'cold start reported separately; excluded from per-question latency'}
