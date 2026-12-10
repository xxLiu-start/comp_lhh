"""Count final serialized prompts with an explicit local tokenizer when available."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=4)
def local_tokenizer(path):
    from tokenizers import Tokenizer
    file = Path(path).expanduser()
    if file.is_dir():
        file = file / 'tokenizer.json'
    if not file.is_file():
        raise ValueError('configured local tokenizer is unavailable')
    return Tokenizer.from_file(str(file))


class PromptTokenBudget:
    def __init__(self, config, role, mandatory, original, *, count=None, render_prompt=None):
        self.config = config
        self.mode = 'provided_tokenizer' if count else 'utf8_upper_bound'
        if count is None and config.tokenizer_path:
            tokenizer = local_tokenizer(config.tokenizer_path)
            count = lambda text: len(tokenizer.encode(text, add_special_tokens=False).ids)
            self.mode = 'local_tokenizer'
        if count is None and config.require_exact_tokens:
            raise ValueError('exact token budget requires the model local tokenizer; refusing estimated retrieval')
        if config.require_exact_tokens and config.context_window is None:
            raise ValueError('strict V2 budgeting requires the actual serving context window; no default is assumed')
        # No context window is inferred from a model name. Without a tokenizer,
        # byte count is a conservative engineering bound, explicitly NOT usage.
        self.count = count or (lambda text: len(text.encode('utf-8')))
        self.render_prompt = render_prompt or (lambda history: mandatory + ('\n\n' + history if history else ''))
        self.mandatory = self.render_prompt('')
        configured = getattr(config, f'{role}_budget')
        self.limit = None if configured == 'auto' and not original else self.count(original) if configured == 'auto' else configured
        self.prompt_limit = None
        if config.context_window is not None:
            self.prompt_limit = max(0, config.context_window - config.output_reserve - config.safety_margin)

    def fits(self, history):
        # Evaluate the actual serialized wrapper AND the final role prompt.
        return ((self.limit is None or self.count(history) <= self.limit) and
                (self.prompt_limit is None or self.count(self.render_prompt(history)) <= self.prompt_limit))

    def report(self, history):
        historical = self.count(history)
        available = self.limit
        if self.prompt_limit is not None:
            remaining = max(0, self.prompt_limit - self.count(self.mandatory))
            available = remaining if available is None else min(available, remaining)
        return {'token_count_mode': self.mode, 'mandatory_tokens': self.count(self.mandatory),
                'historical_context_tokens': historical, 'final_prompt_tokens': self.count(self.render_prompt(history)),
                'history_budget': available, 'context_window_known': self.config.context_window is not None,
                'context_budget_utilization': historical / available if available else 0.0}
