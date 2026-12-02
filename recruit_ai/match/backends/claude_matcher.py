"""Claude Opus matching through the Claude Agent SDK: it writes the queries, scores the
candidates and writes the external search strings.

Candidates are sent under temporary labels (C01, C02, ...) with no name, phone, email,
address or city; the location check is computed locally and sent as a result. The client's
name and reference are not sent. A failed or unusable answer falls back to the rules."""

import json
import os
from pathlib import Path

from ...call_timing import timed
from ...claude_sdk.answer_cache import Cache
from ...claude_sdk.credentials import require_credential, scrub
from ...claude_sdk.structured_request import ModelError, request, tokens
from ...project_paths import MATCH_CACHE
from ...vocabulary.skill_aliases import canonical_skill
from ..external_search_strings import build, problems
from .claude_answer_checks import _items, read_plan
from .claude_candidate_view import describe
from .claude_matching_prompts import (
    EXTERNAL_SCHEMA, EXTERNAL_SYSTEM, PLAN_SCHEMA, PLAN_SYSTEM, SCORE_SCHEMA, SCORE_SYSTEM)
from .matcher_interface import Matcher, quiet
from .rule_matcher import RuleMatcher

MODEL = "claude-opus-5-5"
MODEL_ENV = "RECRUIT_AI_MATCH_MODEL"
EFFORT = "medium"
PROMPT_VERSION = 1
MAX_CONSECUTIVE_FAILURES = 3
BATCH = 10


class ClaudeMatcher(Matcher):
    name = "claude"

    def __init__(self, model=None, cache_dir=None, ask=None):
        """`ask(prompt, model, system, schema, effort) -> (data, usage, cost)` replaces
        the SDK call in tests."""
        if ask is None:
            require_credential("the claude backend")
        self.model = model or os.environ.get(MODEL_ENV) or MODEL
        self.cache = Cache(Path(cache_dir or MATCH_CACHE))
        self.rules = RuleMatcher()
        self._ask = ask or request
        self._failures = 0
        self.stats = {"calls": 0, "cache_hits": 0, "failures": 0, "fallbacks": 0,
                      "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0, "seconds": 0.0}

    def _answer(self, task, prompt, system, schema, emit):
        """(answer, cache path, entry to store once the answer proves usable or None)."""
        path = self.cache.path(self.model, EFFORT, PROMPT_VERSION, system, schema, prompt)
        stored = self.cache.read(path)
        if stored:
            self.stats["cache_hits"] += 1
            emit("llm.call", f"{task} answer read from cache", task=task, model=self.model,
                 cached=True, input_tokens=0, output_tokens=0, cost_usd=0.0, seconds=0.0)
            return stored["data"], path, None
        self.stats["calls"] += 1
        spent = {}

        def call():
            return self._ask(prompt, self.model, system, schema, EFFORT)

        try:
            (data, usage, cost), seconds = timed(call)
        except Exception:
            emit("llm.call", f"{task} request failed", level="warning", task=task,
                 model=self.model, cached=False, input_tokens=None, output_tokens=None,
                 cost_usd=None, seconds=None)
            raise
        used_in, used_out = tokens(usage)
        spent = {"input_tokens": used_in, "output_tokens": used_out,
                 "cost_usd": None if cost is None else round(cost, 6),
                 "seconds": round(seconds, 2)}
        self.stats["input_tokens"] += used_in
        self.stats["output_tokens"] += used_out
        self.stats["cost_usd"] = round(self.stats["cost_usd"] + (cost or 0), 6)
        self.stats["seconds"] = round(self.stats["seconds"] + seconds, 2)
        emit("llm.call", f"{task} answer from {self.model}", task=task, model=self.model,
             cached=False, **spent)
        return data, path, {"model": self.model, "data": data, **spent}

    def _try(self, task, payload, system, schema, read, fallback, emit):
        """read(answer) of one request, or fallback() when it cannot be had."""
        if self._failures < MAX_CONSECUTIVE_FAILURES:
            try:
                prompt = json.dumps(payload, ensure_ascii=False, indent=1)
                data, path, entry = self._answer(task, prompt, system, schema, emit)
                result = read(data)
                if entry:
                    self.cache.write(path, entry)
                self._failures = 0
                return result
            except Exception as error:  # a failed call must not lose the order
                self._failures += 1
                self.stats["failures"] += 1
                reason = scrub(f"{type(error).__name__}: {error}")[:300]
        else:
            reason = "model calls stopped after repeated failures"
        self.stats["fallbacks"] += 1
        emit("match.fallback", f"used the rule backend to {task}", level="warning", task=task,
             reason=reason)
        return fallback()

    def plan(self, brief, rounds, emit=quiet):
        payload = {"role": brief, "earlier_rounds": rounds}
        return self._try(
            "plan", payload, PLAN_SYSTEM, PLAN_SCHEMA,
            lambda data: read_plan(data, brief, self.model),
            lambda: self.rules.plan(brief, rounds), emit)

    def score(self, brief, candidates, emit=quiet):
        results = []
        for start in range(0, len(candidates), BATCH):
            batch = candidates[start:start + BATCH]
            results += self._score_batch(brief, batch, emit)
        return results

    def _score_batch(self, brief, batch, emit):
        labels = [f"C{n:02d}" for n in range(1, len(batch) + 1)]
        payload = {"role": brief,
                   "candidates": [describe(label, c) for label, c in zip(labels, batch)]}
        must = {s.casefold(): s for s in brief.get("must_have") or []}

        def read(data):
            answers = {a["id"]: a for a in data["assessments"]}
            if not set(labels) <= set(answers):
                raise ModelError("the answer does not cover every candidate")
            results = []
            for label in labels:
                answer = answers[label]
                score = answer["score"]
                if isinstance(score, bool) or not isinstance(score, int) or not 0 <= score <= 100:
                    raise ModelError("a score is not between 0 and 100")
                rejected = [must.get(canonical_skill(s).casefold())
                            for s in _items(answer["unsupported"])]
                results.append({"score": score, "reasons": _items(answer["reasons"]),
                                "gaps": _items(answer["gaps"]),
                                "unsupported": list(filter(None, rejected)),
                                "scored_by": f"model:{self.model}"})
            return results

        return self._try("score", payload, SCORE_SYSTEM, SCORE_SCHEMA, read,
                         lambda: self.rules.score(brief, batch), emit)

    def external(self, brief, rounds, emit=quiet):
        def read(data):
            strings = build(brief)
            for key, text in (("linkedin", data["linkedin_boolean"]),
                              ("naukri", data["naukri_keywords"])):
                wrong = problems(text, brief)
                if wrong:
                    raise ModelError(f"{key} string unusable: {'; '.join(wrong)}")
            strings["linkedin"]["boolean"] = data["linkedin_boolean"].strip()
            strings["naukri"]["keywords"] = data["naukri_keywords"].strip()
            return dict(strings, written_by=f"model:{self.model}")

        payload = {"role": brief, "internal_rounds": rounds}
        return self._try("write external searches", payload, EXTERNAL_SYSTEM, EXTERNAL_SCHEMA,
                         read, lambda: self.rules.external(brief, rounds), emit)
