"""Every new idea carries a causal graph that holds together."""

import copy
import json
import re

import pytest
import yaml
from conftest import GRAPH, proposal
from pydantic import ValidationError

from pmdesk import cli, db, novelty
from pmdesk.dashboard.app import create_app
from pmdesk.models import CausalGraph, Proposal
from pmdesk.settings import ROOT

WHY = "A long enough explanation"
ROLES = [f"{folder}/analyst-{area}.md" for folder in (".claude/agents", "jiuwen/pmdesk/roles") for area in ("equity", "macro", "systematic")]


def broken(change) -> dict:
    graph = copy.deepcopy(GRAPH)
    change(graph)
    return graph


def box(graph, box_id):
    return next(b for b in graph["boxes"] if b["id"] == box_id)


def arrow(frm, to, sign="+"):
    return {"from": frm, "to": to, "sign": sign, "why": WHY}


@pytest.mark.parametrize(("change", "message"), [
    (lambda g: g["arrows"].append(arrow("nowhere", "ret")), "unknown boxes: nowhere"),
    (lambda g: g["boxes"].append(box(g, "fed")), "unique"),
    (lambda g: g["arrows"].append(arrow("fed", "slow", "-")), "only one arrow"),
    (lambda g: g["arrows"].append(arrow("trend", "fed")), "loop"),
    (lambda g: g["arrows"].append(arrow("ret", "ret")), "loop"),
    (lambda g: g["boxes"].append({"id": "alone", "label": "Unconnected box", "kind": "mechanism"}), "do not: alone"),
    (lambda g: box(g, "ret").update(kind="mechanism"), "exactly one"),
    (lambda g: box(g, "trend").update(kind="outcome"), "exactly one"),
    (lambda g: box(g, "fed").update(kind="mechanism"), "must be a cause"),
    (lambda g: box(g, "growth").update(kind="mechanism"), "must be a confounder"),
    (lambda g: g["arrows"][0].update(sign="?"), "sign"),
])
def test_bad_graphs_are_refused(change, message):
    with pytest.raises(ValidationError, match=message):
        CausalGraph.model_validate(broken(change))


def test_missing_graph_is_refused_without_using_an_attempt(tmp_path, capsys):
    body = proposal()
    del body["causal_graph"]
    draft = tmp_path / "draft.yaml"
    draft.write_text(yaml.safe_dump(body))
    assert cli.main(["check", str(draft)]) == 1
    assert cli.main(["propose", str(draft), "--analyst", "analyst-macro"]) == 1
    assert "causal_graph" in capsys.readouterr().err
    with db.connect() as con:
        assert not db.rows(con, "SELECT * FROM attempts") and not db.rows(con, "SELECT * FROM strategies")


def test_dashboard_serves_the_graph_and_old_ideas_still_load():
    with db.connect() as con:
        novelty.submit(con, "analyst-macro", Proposal.model_validate(proposal()))
        old = proposal()
        del old["causal_graph"]
        db.insert(con, "strategies", analyst="analyst-macro", title=old["title"], status="PROPOSED", proposal=json.loads(json.dumps(old)),
                  nearest=None)
    client = create_app().test_client()
    assert client.get("/api/strategy/1").json["proposal"]["causal_graph"] == GRAPH
    assert "causal_graph" not in client.get("/api/strategy/2").json["proposal"]
    assert len(client.get("/api/state").json["strategies"]) == 2


def test_redrawing_the_graph_does_not_make_an_idea_new():
    redrawn = proposal(causal_graph=broken(lambda g: box(g, "fed").update(label="Something else entirely")))
    with db.connect() as con:
        novelty.submit(con, "analyst-macro", Proposal.model_validate(proposal()))
        assert novelty.submit(con, "analyst-equity", Proposal.model_validate(redrawn))["outcome"] == "refused"


@pytest.mark.parametrize("path", ROLES)
def test_the_example_given_to_analysts_is_valid(path):
    example = re.search(r"```yaml\n(causal_graph:.*?)```", (ROOT / path).read_text(), re.S)
    CausalGraph.model_validate(yaml.safe_load(example[1])["causal_graph"])


def test_a_graph_can_be_added_later_once_and_changes_nothing_else(tmp_path, capsys):
    old = proposal()
    del old["causal_graph"]
    with db.connect() as con:
        db.insert(con, "strategies", analyst="analyst-macro", title=old["title"], status="REJECTED", proposal=old, nearest=None)
        before = db.strategy(con, 1)
    draft = tmp_path / "graph.yaml"
    draft.write_text(yaml.safe_dump({"causal_graph": broken(lambda g: g["arrows"].append(arrow("trend", "fed")))}))
    assert cli.main(["graph", "1", str(draft)]) == 1
    draft.write_text(yaml.safe_dump({"causal_graph": GRAPH}))
    assert cli.main(["graph", "1", str(draft)]) == 0
    assert cli.main(["graph", "1", str(draft)]) == 1
    assert "already has" in capsys.readouterr().err
    with db.connect() as con:
        after = db.strategy(con, 1)
    assert after["proposal"].pop("causal_graph_added") and after["proposal"].pop("causal_graph") == GRAPH
    assert after == before
