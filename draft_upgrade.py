#!/usr/bin/env python3
"""Throwaway DRAFT for upgrade tests: copies a published listing's config with fresh
template/service/volume UUIDs, points the service source at BRANCH, upserts it into
Auromations, and deploys the draft into My Projects (no projectId). Never deploys
the published id, so public stats stay clean.

Env: SRC_TEMPLATE (published id, default w/ Dashboard), BRANCH (default hermes-v1.0.3),
EXTRA_VARS_FILE (JSON of scratch-only variable values, e.g. ANTHROPIC_API_KEY).
"""
import json, os, pathlib, secrets, sys, time, uuid
sys.path.insert(0, str(pathlib.Path("~/.claude/skills/create-template-for-railway/scripts").expanduser()))
import rw  # noqa: E402

AUROMATIONS = "fc4796db-2c6c-4354-a564-d4a1d900af53"
MY_PROJECTS = "d10da65a-297f-4ba4-8cef-2fa9bb45fdef"
SRC = os.environ.get("SRC_TEMPLATE", "4817ec8c-5b12-4b0f-a2d6-7daa2cb9a6d9")
BRANCH = os.environ.get("BRANCH", "hermes-v1.0.3")

live = rw.gql("query($id: String!){ template(id:$id){ serializedConfig canvasConfig } }", {"id": SRC})["template"]
cfg = live["serializedConfig"]
services = {}
for sid, svc in cfg["services"].items():
    svc = json.loads(json.dumps(svc))
    new = str(uuid.uuid4())
    svc["volumeMounts"] = {new: list(svc["volumeMounts"].values())[0]}
    svc["source"]["branch"] = BRANCH
    answers = {"HERMES_DASHBOARD_BASIC_AUTH_USERNAME": "admin",
               "HERMES_DASHBOARD_BASIC_AUTH_PASSWORD": secrets.token_urlsafe(16)}
    if os.environ.get("EXTRA_VARS_FILE"):
        answers.update(json.loads(pathlib.Path(os.environ["EXTRA_VARS_FILE"]).read_text()))
    for k, v in answers.items():
        svc["variables"].setdefault(k, {})["defaultValue"] = v
    services[new] = svc
cfg = {"buckets": cfg.get("buckets", {}), "services": services}
tid = str(uuid.uuid4())
name = "zz-hermes-bump-draft-" + time.strftime("%m%d%H%M")
canvas = {"groups": {}, "groupRefs": {s: None for s in services}, "positions": {}}
saved = rw.gql("mutation($id: String!, $input: TemplateUpsertConfigInput!){ templateUpsertConfig(id:$id, input:$input){ id code } }",
               {"id": tid, "input": {"name": name, "workspaceId": AUROMATIONS, "serializedConfig": cfg, "canvasConfig": canvas}},
               internal=True)["templateUpsertConfig"]
print("draft template", saved)
back = rw.gql("query($id: String!){ template(id:$id){ serializedConfig } }", {"id": tid})["template"]["serializedConfig"]
print("source readback", [s["source"] for s in back["services"].values()])
res = rw.gql("mutation($input: TemplateDeployV2Input!){ templateDeployV2(input:$input){ projectId workflowId } }",
             {"input": {"templateId": tid, "workspaceId": MY_PROJECTS, "serializedConfig": cfg}})["templateDeployV2"]
print("scratch project", res["projectId"])
