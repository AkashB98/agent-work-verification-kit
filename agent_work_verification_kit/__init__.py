"""agent-work-verification-kit: verify a coding agent's final claim against repo state."""
from .verifier import verify_run, FAILURE_CLASSES
__all__ = ["verify_run", "FAILURE_CLASSES"]
