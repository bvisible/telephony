# Neoffice fork markers

Everything Neoffice changed in this fork carries a `//// Neoffice` comment saying **why**
(`grep -rn "////"` maps the whole divergence). This file holds what a comment cannot reach: files with no
comment syntax. Read it before merging upstream.

Tooling: `bvisible/neoffice-ci` → `scripts/fork_markers.py` (`check --base <BASE> --head <HEAD>`).

## telephony

Fork `bvisible/telephony`, branch `version-15`. Upstream `frappe/telephony` (default branch `develop`).

Neoffice added files carry the header `//// Neoffice — added file (no upstream equivalent)`. The call routing,
conference, voicemail, transfer and call cost code is ours whole: seven DocTypes, `twilio_transfer.py`, and the
methods of `telephony/twilio/api.py` and `twilio_handler.py` that carry a marker. Upstream has none of it.

### Files with no comment syntax

| Path | Why |
|---|---|
| `telephony/ftelephony/doctype/tp_phone_number_config/tp_phone_number_config.json`, `telephony/ftelephony/doctype/tp_routing_agent/tp_routing_agent.json`, `telephony/ftelephony/doctype/tp_agent_phone_assignment/tp_agent_phone_assignment.json`, `telephony/ftelephony/doctype/tp_business_hours/tp_business_hours.json` | Added DocTypes: how a number is routed (ring mode, agents and their order, opening hours, what happens when nobody answers). |
| `telephony/ftelephony/doctype/tp_call_conference/tp_call_conference.json`, `telephony/ftelephony/doctype/tp_conference_participant/tp_conference_participant.json` | Added DocTypes: the conference a call goes through, so that it can be held and transferred. |
| `telephony/ftelephony/doctype/tp_voicemail/tp_voicemail.json` | Added DocType: a voicemail, its recording and its transcription. |
| `telephony/ftelephony/doctype/tp_telephony_agent/tp_telephony_agent.json` | Adds `is_available`, `priority` and `assigned_numbers` (which agent a routed call may ring, and in what order) and two section labels. At an upstream merge: keep ours next to upstream's fields. |
| `telephony/ftelephony/doctype/tp_twilio_settings/tp_twilio_settings.json` | Adds `webhook_signature_check` (Enforce / Observe / Off, default Enforce, an empty value enforces): how `telephony.twilio.api.validate_twilio_request` treats a webhook whose Twilio signature does not verify. Upstream refuses always (its `validate_twilio_request`, 2026-10); we keep Observe as a choice, because a wrong URL refuses every incoming call and only a real call proves it (neoffice-maintenance#2276, #2296). The default was Observe until 2026-11; the patch `telephony.patches.v15_0.enforce_twilio_signature_by_default` writes Enforce where the value is empty (neoffice-maintenance#893). |
| `telephony/ftelephony/doctype/tp_call_log/tp_call_log.json` | `telephony_medium` gains `SIP` (a call on the customer's own operator line, received by the SIP edge of the Neoffice hub and pulled into the log by the theme's `twilio_client.pull_sip_calls`), and the field `taken_by` (Nora / Agent / Operator, read only) says who took an incoming call. Upstream knows Manual, Twilio and Exotel only and has no such field. At an upstream merge: keep both, after upstream's own options. The cost fields (`call_cost`, `call_cost_currency`, `cost_calculated`, ours, upstream has none) sit at permission level 1, read by TP Manager and System Manager only: an agent (TP Agent) took the calls but read what each one cost the company, which the theme's Telephony page keeps to the managers (neoffice-maintenance#3843). The server writes them with `ignore_permissions`, so nothing else changes. The section « Nora » (`ended_by`: Caller / Nora / Error, `nora_trace_refused`, `nora_trace_until`, `nora_summary`, `nora_transcript`, all read only, ours) holds the written trace of a call Nora took on an operator line whose owner asked for one: what was said, Nora's summary, who hung up. The theme's `twilio_client.sip_call_trace` writes it at the end of the call, `pull_sip_calls` completes the call's other fields, and `purge_call_traces` erases the text after `nora_trace_until`. It sits at permission level 0, as `recording_url`: whoever reads the call reads what was said (neoffice-maintenance#3955). |

### What we keep in place of upstream's

Upstream validates the Twilio webhook signature in `telephony/twilio/api.py` (`validate_twilio_request`,
`get_request_url`) and refuses every request that does not verify. Ours has the same name and adds the
Off / Observe / Enforce switch, several candidate URLs (`get_request_urls`) and the name of the webhook: keep ours.
Upstream's own tests (`telephony/twilio/test_api.py`, `telephony/exotel/test_handler.py`,
`telephony/exotel/test_status_callback_url.py`) run unchanged against it.

### Contracts

`scripts/fork_contracts.py` of `bvisible/neoffice-ci` reads this table: a hardening a merge must not lose.

| Contract | Rule | Pattern | Why |
|---|---|---|---|
| `telephony/exotel/handler.py` | present | `_check_outgoing_call\(from_number, caller_id, link_doctype, link_docname\)` | neoffice-maintenance#2296: upstream lets any signed-in account place a call billed to the company, between two numbers of its choice |
| `telephony/exotel/handler.py` | present | `isinstance\(call_log_id, str\)` | neoffice-maintenance#2296: a list or a dict sent as the call id would be read as a filter |
| `telephony/exotel/handler.py` | present | `quote\(webhook_verify_token` | the key goes whole in the callback URL, whatever its characters |
| `telephony/exotel/handler.py` | present | `kwargs\.pop\("key", None\)` | the webhook key is checked, then dropped: upstream writes it in clear in the Integration Request of every call |
| `telephony/exotel/handler.py` | absent | `api_token\}@` | the API key and its token go in the header: in the address, the error of a refused call repeats them in the logs |
| `telephony/twilio/api.py` | present | `SIGNATURE_CHECK_DEFAULT = SIGNATURE_CHECK_ENFORCE` | neoffice-maintenance#893: an empty setting refuses an unsigned webhook |
| `telephony/twilio/api.py` | absent | `(?m)^    args = frappe\._dict\(kwargs\)` | neoffice-maintenance#2296: a webhook reads the text fields Twilio posts (`_webhook_args`), never a list or a dict |

### Merge record — upstream `develop`, 2026-12-25

**BASE is now upstream `develop` at `ce3eed5283b4145c4d9fd9e79f3fc24aff0a5896`** (2026-12-16), merged on top of
`99c0c3b2cbd7` (2026-11-17): 10 upstream commits (upstream pull requests 30, 32, 33 and 34), five conflicting files.
Measure the next merge with `git merge-tree --write-tree origin/version-15 upstream/develop`.

| | |
|---|---|
| **Needs Frappe 15.131.0 or later** | Upstream declares its guest webhooks with `@frappe.whitelist(..., rate_limit=None)`, an argument Frappe 15 takes from 15.131.0 on: on an older Frappe the module does not import. Pull Frappe first. |
| **Guest webhooks name their HTTP methods** | `voice`, `update_recording_info` and `update_call_status_info` answer a POST only, `twilio_incoming_call_handler` and the Exotel webhook a GET or a POST. Twilio posts, and the numbers and the TwiML app are set up with POST. The webhooks that are ours (dial status, voicemail, conference…) are left as they were. |
| **The callback URLs no longer follow the `Host` header** | `telephony/utils/site_url.py` builds them on `host_name`, else on the site's name. **A site with no `host_name` would hand Twilio an address on its site name**: `host_name` must be set in `site_config.json`. `get_request_urls` reads the same function, so a callback signed for that address verifies. |
| **Ours removed, upstream has it now** | the Exotel call event sent to the agent of the call (`_publish_call_event`, `_publish_to_the_agents`), the constant-time check of the Exotel key and its reading through `get_password`, the Password type of `webhook_verify_token`. Upstream sends the browser a closed list of fields (no key, no recording), and nothing when it knows no agent, where ours told every Exotel agent. |
| **Three test files are upstream's again** | our Frappe 15 resolves `frappe.tests.IntegrationTestCase`. |
| **Patch** | `telephony.patches.v1_0.encrypt_exotel_webhook_verify_token` moves an Exotel key left in clear in `tabSingles` into `__Auth` and leaves a mask. Our `encrypt_telephony_settings_secrets` did that already, for Twilio and the Versions too: on a site that played ours, it finds a mask and writes nothing. |

### Merge record — upstream `develop`, 2026-12-11

Upstream `develop` at `99c0c3b2cbd70246ed33295ebe8548e2ddded17d` (2026-11-17), merged on top of `9447577500a2`
(2026-10-22): 3 upstream commits, one conflicting file (`pyproject.toml`).

| | |
|---|---|
| **Our `bleach` pin removed** | upstream now requires `bleach~=6.4.0`, the version our frappe imposes: the line is upstream's. |
| **Marketplace workflow** | `.github/workflows/marketplace.yml` (added by upstream) opens a release PR in `frappe/marketplace` on a push to `develop` or by hand. Never pushed to `develop` here, and the fork has no `MARKETPLACE_PR_TOKEN`: inert. Kept as upstream's. |
