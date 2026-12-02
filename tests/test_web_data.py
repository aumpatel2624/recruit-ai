"""The data build of the web UI: what it writes, and that it never opens the answer key."""

import io
import json
import sys

import pytest

from recruit_ai.project_paths import ROOT, SYNTHETIC_DATA

sys.path.insert(0, str(ROOT / "web"))

from data_build.web_data import build_web_data  # noqa: E402

ANSWER_KEY = {p.resolve() for p in SYNTHETIC_DATA.glob("*.jsonl")}


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    """One build into a temporary directory, recording every file it opens."""
    opened, real_open = set(), io.open

    def recording_open(file, *args, **kwargs):
        if not isinstance(file, int):
            opened.add(str(file))
        return real_open(file, *args, **kwargs)

    out = tmp_path_factory.mktemp("web") / "data"
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(io, "open", recording_open)
        patch.setattr("builtins.open", recording_open)
        build_web_data(out)
    return out, opened


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_answer_key_is_never_opened(built):
    _, opened = built
    assert ANSWER_KEY
    assert not {str(p) for p in ANSWER_KEY} & opened


def test_inbox_lists_every_order_with_vms_first(built):
    orders = _read(built[0] / "inbox.json")["orders"]
    assert len(orders) == 42
    flags = [o["vms"] for o in orders]
    assert flags == sorted(flags, reverse=True)
    for order in orders:
        assert (built[0] / "orders" / f"{order['reference']}.json").is_file()
        assert (built[0] / "runs" / "rules" / f"{order['reference']}.json").is_file()


def test_ingestion_replay_counts_people_and_duplicates(built):
    summary = _read(built[0] / "ingestion" / "summary.json")
    assert len(_read(built[0] / "ingestion" / "resumes.json")) == 600
    assert summary["people"] == 570
    assert len(summary["duplicates"]) == 30


def test_a_directory_the_build_did_not_write_is_not_deleted(tmp_path):
    (tmp_path / "keep.txt").write_text("mine")
    with pytest.raises(ValueError):
        build_web_data(tmp_path)
    assert (tmp_path / "keep.txt").is_file()
