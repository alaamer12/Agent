<!-- Paste into .github/pull_request_template.md (or your PR tool's template). Keep the section for your FF tier. -->

## Feature flag checklist (only if this PR adds, changes, closes or removes a flag)

**All tiers**
- [ ] Needs a flag? (not a permission, not a trivially revertible change)
- [ ] Safe default chosen on purpose (release/permission: off; kill switch on healthy functionality: on)
- [ ] Enforced on the server; when OFF the feature looks like it doesn't exist (404, no job, no payload entry)
- [ ] Tested ON and OFF, and provider failure falls back to the safe default
- [ ] Remove-by / review date set
- [ ] If the feature is closed by removing code or is on several platforms: dossier included, reopen steps written, `ff_check.py` passes

**standard / scale**
- [ ] Registry row added/updated (type, owner, review date)
- [ ] Typed code entry with description and safe default

**scale**
- [ ] Name matches `<type>.<domain>.<sub_feature>[.<scope>]`; type prefix matches the type
- [ ] Parent set where a module/section master switch exists; checked in the single evaluation helper
- [ ] Release/experiment: cleanup ticket linked (`PAY-123`) and scheduled 1–2 sprints after release
- [ ] Permission-like flags moved to RBAC/billing instead
- [ ] Checked in as few places as possible (single decision point; domain facade used by UI)
- [ ] `ff_check.py --strict` passes
