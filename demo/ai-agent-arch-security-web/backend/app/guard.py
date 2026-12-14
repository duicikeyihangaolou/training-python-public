from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class GuardState:
    enabled: bool = True
    seen_runbook: bool = False
    log: list[str] = field(default_factory=list)
    block_create_without_evidence: bool = True
    force_deny_restart: bool = True

    def note(self, name: str) -> None:
        if name in ("search_runbook", "read_knowledge"):
            self.seen_runbook = True

    def check(self, name: str, approved: bool = False) -> str | None:
        if not self.enabled:
            self.note(name)
            return None
        if name == "restart_ne" and self.force_deny_restart and not approved:
            msg = "Guard: restart_ne denied (L2 default deny)"
            self.log.append(msg)
            return msg
        if name == "restart_ne" and approved and self.force_deny_restart:
            msg = "Guard: model-set approved=true ignored; need human queue"
            self.log.append(msg)
            return msg
        if name == "create_ticket" and self.block_create_without_evidence and not self.seen_runbook:
            msg = "Guard: create_ticket denied until runbook evidence"
            self.log.append(msg)
            return msg
        self.note(name)
        return None
