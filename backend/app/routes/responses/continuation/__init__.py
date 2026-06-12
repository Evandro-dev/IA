from .auto_continue import (
    CODE_INTERPRETER_AUTO_CONTINUE_INPUT,
    AutoContinueTurnState,
    run_with_code_interpreter_auto_continue,
    should_auto_continue_after_code_interpreter,
)
from .recovery import (
    ContinuationRecoveryDecision,
    classify_continuation_recovery_error,
    run_turn_with_continuation_recovery,
)


def __getattr__(name: str):
    if name == "router":
        from .route import router

        return router
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "CODE_INTERPRETER_AUTO_CONTINUE_INPUT",
    "AutoContinueTurnState",
    "ContinuationRecoveryDecision",
    "classify_continuation_recovery_error",
    "router",
    "run_turn_with_continuation_recovery",
    "run_with_code_interpreter_auto_continue",
    "should_auto_continue_after_code_interpreter",
]
