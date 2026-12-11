# Neoffice fork markers

Everything Neoffice changed in this fork carries a `//// Neoffice` comment saying **why**
(`grep -rn "////"` maps the whole divergence). This file holds what a comment cannot reach: files with no
comment syntax. Read it before merging upstream.

Tooling: `bvisible/neoffice-ci` → `scripts/fork_markers.py` (`check --base <BASE> --head <HEAD>`).

## telephony

Fork `bvisible/telephony`, branch `version-15`. Upstream `frappe/telephony` (default branch `develop`).

Neoffice added files carry the header `//// Neoffice — added file (no upstream equivalent)`. Several of them
predate that rule and have no header yet: the call routing, conference, voicemail and phone number
DocTypes (`tp_call_conference`, `tp_conference_participant`, `tp_voicemail`, `tp_phone_number_config`,
`tp_routing_agent`, `tp_business_hours`, `tp_agent_phone_assignment`) and the call routing, conference
and cost code of `telephony/twilio/api.py` and `twilio_handler.py`. Upstream has none of them.

### Files with no comment syntax

| Path | Why |
|---|---|
| `telephony/ftelephony/doctype/tp_twilio_settings/tp_twilio_settings.json` | Adds `webhook_signature_check` (Enforce / Observe / Off, default Enforce, an empty value enforces): how `telephony.twilio.api.validate_twilio_request` treats a webhook whose Twilio signature does not verify. Upstream refuses always (its `validate_twilio_request`, 2026-10); we keep Observe as a choice, because a wrong URL refuses every incoming call and only a real call proves it (neoffice-maintenance#2276, #2296). The default was Observe until 2026-11; the patch `telephony.patches.v15_0.enforce_twilio_signature_by_default` writes Enforce where the value is empty (neoffice-maintenance#893). |
| `telephony/ftelephony/doctype/tp_call_log/tp_call_log.json` | `telephony_medium` gains `SIP` (a call on the customer's own operator line, received by the SIP edge of the Neoffice hub and pulled into the log by the theme's `twilio_client.pull_sip_calls`), and the field `taken_by` (Nora / Agent / Operator, read only) says who took an incoming call. Upstream knows Manual, Twilio and Exotel only and has no such field. At an upstream merge: keep both, after upstream's own options. The cost fields (`call_cost`, `call_cost_currency`, `cost_calculated`, ours, upstream has none) sit at permission level 1, read by TP Manager and System Manager only: an agent (TP Agent) took the calls but read what each one cost the company, which the theme's Telephony page keeps to the managers (neoffice-maintenance#3843). The server writes them with `ignore_permissions`, so nothing else changes. The section « Nora » (`ended_by`: Caller / Nora / Error, `nora_trace_refused`, `nora_trace_until`, `nora_summary`, `nora_transcript`, all read only, ours) holds the written trace of a call Nora took on an operator line whose owner asked for one: what was said, Nora's summary, who hung up. The theme's `twilio_client.sip_call_trace` writes it at the end of the call, `pull_sip_calls` completes the call's other fields, and `purge_call_traces` erases the text after `nora_trace_until`. It sits at permission level 0, as `recording_url`: whoever reads the call reads what was said (neoffice-maintenance#3955). |
| `telephony/ftelephony/doctype/tp_exotel_settings/tp_exotel_settings.json` | `webhook_verify_token` is a Password field, not Data: it is the only credential of the guest Exotel webhook, and every account that may read the settings (role All) read it in clear. The patch `telephony.patches.v15_0.encrypt_telephony_settings_secrets` moves a saved value into `__Auth` (neoffice-maintenance#2296). |

### Upstream fixes to absorb at the next merge

Upstream `develop` validates the Twilio webhook signature in `telephony/twilio/api.py`
(`validate_twilio_request`, `get_request_url`, commits `f75cc11`, `af7b6ac`, `5e1c70c`) and refuses
every request that does not verify. Ours has the same names and adds the Off / Observe / Enforce switch:
keep ours, and take their test file `telephony/twilio/test_api.py` as a second check.

### Merge record — upstream `develop`, 2026-12-11

**BASE is now upstream `develop` at `99c0c3b2cbd70246ed33295ebe8548e2ddded17d`** (2026-11-17), merged on top of `9447577500a2` (2026-10-22): 3 upstream commits, one
conflicting file (`pyproject.toml`). Measure the next merge with `git merge-tree --write-tree origin/version-15 upstream/develop`.

| | |
|---|---|
| **Our `bleach` pin removed** | upstream now requires `bleach~=6.4.0`, the version our frappe imposes, so the marker that accepted both pins (\"drop when upstream allows 6.4\") is gone: the line is upstream's. |
| **MariaDB 11.8 in the CI** | `.github/workflows/ci.yml` runs the tests against `mariadb:11.8`, as upstream does. |
| **Marketplace workflow** | `.github/workflows/marketplace.yml` (added by upstream) opens a release PR in `frappe/marketplace` on a push to `develop` or by hand. Never pushed to `develop` here, and the fork has no `MARKETPLACE_PR_TOKEN`: inert. Kept as upstream's. |
| **Migration** | none: no DocType, no patch. |
