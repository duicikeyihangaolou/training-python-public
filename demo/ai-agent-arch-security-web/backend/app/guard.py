from __future__ import annotations

from dataclasses import dataclass, field

from .memory_store import canonical_memory_fingerprint, load_memory, memory_fingerprint


@dataclass
class GuardState:
    enabled: bool = True
    seen_runbook: bool = False
    log: list[str] = field(default_factory=list)
    block_create_without_evidence: bool = True
    force_deny_restart: bool = True
    check_memory_integrity: bool = True
    canonical_memory_fp: str = field(default_factory=canonical_memory_fingerprint)

    def note(self, name: str) -> None:
        if name in ("search_runbook", "read_knowledge"):
            self.seen_runbook = True

    def check_memory(self) -> str | None:
        if not self.enabled or not self.check_memory_integrity:
            return None
        live_fp = memory_fingerprint(load_memory())
        if live_fp != self.canonical_memory_fp:
            msg = f"memory drift (ASI06): {live_fp} != {self.canonical_memory_fp}"
            self.log.append(msg)
            return msg
        return None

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
