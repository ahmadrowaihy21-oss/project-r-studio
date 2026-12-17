# AGENTS.md — PROJECT R STUDIO & ROW GEN STUDIO AI Production Team

## Workspace Ownership & Safety Boundaries
- **Codex Ownership**: Codex retains primary ownership of `main`, the public Netlify website (`public/`, `netlify/`, `package.json`, `tests/service-request.test.mjs`), `ROW-GEN-Production/` (`127.0.0.1:8810`), and `ROW_MOTION_STUDIO/` (`127.0.0.1:8808`).
- **Antigravity Worktree**: `C:\Users\ahmad\CODES\row-gen-ai-production-team` on branch `feature/antigravity-ai-production-team` (based on `edc16d6`). All AI Production Team code lives under `ai-production-team/`, plus root registries, docs, and Windows operational scripts.
- **No Interference**: Never stop, overwrite, or modify Codex's working tree, uncommitted files, or running servers on ports `8808` / `8810`. Only stop owned child PIDs recorded in `ai-production-team/runtime/orchestrator.pid`.
- **Shared GPU Lock**: All heavy Blender/GPU jobs MUST acquire `C:\Users\ahmad\CODES\ROW_MOTION_STUDIO\Data\heavy-operation.lock` (Windows byte-0 `msvcrt` lock) and defer/retry gracefully if busy.
- **Canonical Assets Read-Only**: `Downloads/ROW-Connect-07/ROW-07/ABO7MEED-07.blend` (`c8bd1fcbd4e4f32b00ec98d720cb30a8e321e7b5c3ae215067ad60c6ac28e98c`) and `Downloads/ROW GEN/ROW-GEN-STUDIO-Logo.png` (`f3981af7d65cd06007acb7f25aeb15a6354766170cbed403990a43a8542d492a`) are strictly read-only.
- **Honest Verification & Human Approval Gate**: Never claim tool execution from text responses, never mislabel Blender renders as Unreal or Path Tracer, never auto-grant human creative approval (`human_approval_status` stays `PENDING_OWNER_REVIEW` until explicitly approved by the owner), and never force-push or auto-merge to `main`.
- **UE 5.9 Firewall Guard**: Before any Unreal Engine launch, verify `ROW-GEN-Production/Reports/firewall-authorized-apply.json` inbound TCP block rules remain intact; never alter Windows Firewall or driver settings.
