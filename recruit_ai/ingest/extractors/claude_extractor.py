"""Claude Sonnet resume extraction: caching, fallback to the rules and merging of the answer.

Only the redacted resume text is sent. Name, phone, email and address are read
locally by the rule backend."""

import hashlib
import json
import os
import re
import time
from pathlib import Path

from ...claude_sdk.credentials import require_credential, scrub
from ...claude_sdk.structured_request import tokens
from ...project_paths import CACHE
from ...vocabulary.skill_aliases import canonical_skill
from ..candidate_profile import Profile
from ..contact_redaction import redact
from ..experience_years import settle
from .claude_extraction_prompt import PROMPT_VERSION, SCHEMA, SYSTEM, request
from .extractor_interface import Extractor
from .rule_extractor import RuleExtractor

MODEL = "claude-sonnet-5-5"
MODEL_ENV = "RECRUIT_AI_MODEL"
MAX_CONSECUTIVE_FAILURES = 3
MONTH = re.compile(r"(?:19|20)\d\d-(?:0[1-9]|1[0-2])")


class ClaudeExtractor(Extractor):
    name = "claude"

    def __init__(self, model=None, cache_dir=None, as_of=None, ask=None):
        """`ask(prompt, model) -> (data, usage)` replaces the SDK call in tests."""
        if ask is None:
            require_credential("the claude extractor")
        self.model = model or os.environ.get(MODEL_ENV) or MODEL
        self.cache_dir = Path(cache_dir or CACHE / "claude")
        self.rules = RuleExtractor(as_of=as_of)
        self._ask = ask or request
        self._failures = 0
        self.stats = {"calls": 0, "cache_hits": 0, "failures": 0, "fallbacks": 0,
                      "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0, "seconds": 0.0}

    def _cache_path(self, prompt):
        key = json.dumps([self.model, PROMPT_VERSION, SYSTEM, SCHEMA, prompt], sort_keys=True)
        return self.cache_dir / f"{hashlib.sha256(key.encode()).hexdigest()}.json"

    def _answer(self, prompt, emit):
        path = self._cache_path(prompt)
        if path.is_file():
            self.stats["cache_hits"] += 1
            emit("llm.call", "answer read from cache", model=self.model, cached=True)
            return json.loads(path.read_text(encoding="utf-8"))["data"]
        started = time.monotonic()
        self.stats["calls"] += 1
        try:
            data, usage = self._ask(prompt, self.model)
        finally:
            seconds = time.monotonic() - started
            self.stats["seconds"] += seconds
        used_in, used_out = tokens(usage)
        self.stats["input_tokens"] += used_in
        self.stats["output_tokens"] += used_out
        cost = usage.get("cost_usd")
        self.stats["cost_usd"] = round(self.stats["cost_usd"] + (cost or 0), 6)
        emit("llm.call", f"answer from {self.model}", model=self.model, cached=False,
             input_tokens=used_in, output_tokens=used_out,
             cost_usd=None if cost is None else round(cost, 6), seconds=round(seconds, 2))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"model": self.model, "data": data}), encoding="utf-8")
        return data

    def extract(self, document, emit=lambda *args, **kwargs: None):
        local = self.rules.extract(document)
        text = redact(document.sections, local.value("name"))
        if text is None:
            return self._fallback(local, emit, "contact details could not be isolated; "
                                  "nothing was sent to the model")
        if self._failures >= MAX_CONSECUTIVE_FAILURES:
            return self._fallback(local, emit, "model calls stopped after repeated failures")
        try:
            profile = self._merge(local, self._answer(f"<resume>\n{text}\n</resume>", emit))
        except Exception as error:  # a failed call must not lose the candidate
            self._failures += 1
            self.stats["failures"] += 1
            return self._fallback(local, emit,
                                  scrub(f"{type(error).__name__}: {error}")[:300])
        self._failures = 0
        return profile

    def _fallback(self, local, emit, reason):
        self.stats["fallbacks"] += 1
        emit("extract.fallback", "used the rule backend", level="warning", reason=reason)
        local.warnings.append(f"claude extraction not used: {reason}")
        return local

    def _merge(self, local, data):
        """Model answers for the body of the resume, local rules for contact and location."""
        profile = Profile({n: local.fields[n] for n in (
            "name", "email", "phone", "current_city", "preferred_cities", "open_to_relocate")},
            backend=self.name)
        origin = f"model:{self.model}"

        def number(key, kind, high):
            value = data.get(key)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                return
            if 0 <= value <= high:
                profile.set(key, kind(value), origin)

        if isinstance(data.get("headline"), str):
            profile.set("headline", data["headline"].strip(), origin)
        raw = [s.strip() for s in data["skills"] if isinstance(s, str) and s.strip()]
        profile.set("skills", list(dict.fromkeys(map(canonical_skill, raw))), origin, raw)
        number("stated_experience_years", float, 60)
        number("notice_period_days", int, 365)
        number("current_ctc_lpa", float, 1000)
        number("expected_ctc_lpa", float, 1000)
        jobs = []
        for job in data.get("history") or []:
            entry = {k: job.get(k) for k in ("title", "company", "start", "end")}
            for key in ("start", "end"):
                if not (isinstance(entry[key], str) and MONTH.fullmatch(entry[key])):
                    entry[key] = None
            jobs.append(entry)
        profile.set("history", jobs, origin)
        if isinstance(data.get("education"), dict):
            profile.set("education", data["education"], origin)
        profile.set("certifications",
                    [c for c in data.get("certifications") or [] if isinstance(c, str)], origin)
        settle(profile, self.rules.as_of)
        return profile
