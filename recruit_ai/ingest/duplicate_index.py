"""Find, among the records already seen, those that belong to the same person."""

from .duplicate_detection import _words, compare


class DedupIndex:
    """Records already seen, bucketed so a new one is compared with few of them."""

    def __init__(self):
        self.records = {}
        self.buckets = {}

    @staticmethod
    def _bucket_keys(keys):
        words = _words(keys.name)
        yield "text", keys.text_hash
        for kind, value in (("email", keys.email), ("phone", keys.phone)):
            if value:
                yield kind, value
        if words:
            yield "surname", words[-1][:3]  # tolerates a typo later in the family name
        for job in keys.jobs:
            yield "job", job

    def add(self, keys):
        self.remove(keys.candidate_id)
        self.records[keys.candidate_id] = keys
        for bucket in self._bucket_keys(keys):
            self.buckets.setdefault(bucket, set()).add(keys.candidate_id)

    def remove(self, candidate_id):
        keys = self.records.pop(candidate_id, None)
        if keys:
            for bucket in self._bucket_keys(keys):
                self.buckets[bucket].discard(candidate_id)

    def find(self, keys):
        """[(candidate_id, reasons)] and [(candidate_id, notes)] for earlier records."""
        nearby = set()
        for bucket in self._bucket_keys(keys):
            nearby |= self.buckets.get(bucket, set())
        nearby.discard(keys.candidate_id)
        matches, notes = [], []
        for candidate_id in sorted(nearby):
            reasons, remarks = compare(keys, self.records[candidate_id])
            if reasons:
                matches.append((candidate_id, reasons))
            elif remarks:
                notes.append((candidate_id, remarks))
        return matches, notes
