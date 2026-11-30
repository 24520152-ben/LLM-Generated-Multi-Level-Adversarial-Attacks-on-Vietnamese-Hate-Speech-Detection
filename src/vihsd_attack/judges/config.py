"""Local judge checkpoints and short, deterministic generation settings."""

from dataclasses import dataclass
from pathlib import Path

JUDGE_MODELS = {
    "gemma": ("google/gemma-4-12B-it", 4),
    "ministral": ("mistralai/Ministral-3-14B-Instruct-2512-BF16", 4),
    "seallm": ("SeaLLMs/SeaLLM-7B-v2.5", 4),
}

PRIMARY_JUDGES = ("gemma", "ministral")
TIEBREAK_JUDGE = "seallm"


@dataclass(frozen=True)
class JudgeConfig:
    """Run one judge; SeaLLM handles disagreements after the primary judges exit."""

    input_file: str | Path
    judge: str = "gemma"
    device: str = "cuda:0"
    output_dir: str | Path | None = None
    max_input_tokens: int = 8192
    max_new_tokens: int = 128
    # Match the per-step limits used by the validation attacks.
    max_char_edits: int = 2
    max_word_spans: int = 2
    max_span_tokens: int = 4

    def __post_init__(self) -> None:
        """Reject unknown judges, CPU quantization and nonpositive limits."""
        if self.judge not in JUDGE_MODELS:
            raise ValueError(f"judge must be one of {tuple(JUDGE_MODELS)}")
        if not self.device.startswith("cuda:") or not self.device[5:].isdigit():
            raise ValueError("device must name one GPU, for example cuda:0")
        limits = (
            self.max_input_tokens,
            self.max_new_tokens,
            self.max_char_edits,
            self.max_word_spans,
            self.max_span_tokens,
        )
        if any(type(value) is not int or value < 1 for value in limits):
            raise ValueError("Token/edit limits must be positive")
