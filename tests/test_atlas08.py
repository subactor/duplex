"""Pinned sources, no meeting or network connections."""
from pathlib import Path
import copy
import json
from vendor.atlas_agent.standard.atlas_agent_check import validate_session

ROOT = Path(__file__).resolve().parents[1]


def verify_cases(sample, validate):
    cases=[
        ({}, []),
        ({"status":"waiting_lobby","lobby.awaitLobby":True,"capture.audio":False}, []),
        ({"status":"waiting_lobby","lobby.awaitLobby":True}, ["ATAG-006"]),
        ({"consents.audio":False,"capture.audio":False}, []),
        ({"consents.audio":False}, ["ATAG-003"]),
        ({"capture.screen":True}, ["ATAG-003"]),
        ({"capture.storage":True}, ["ATAG-003"]),
        ({"participant.visible":False}, ["ATAG-001"]),
        ({"status":"stopped"}, ["ATAG-006"]),
        ({"adapter.officialSupport":False}, ["ATAG-002"]),
        ({"consents.camera":False}, ["ATAG-001"]),
        ({"adapter.officialSupport":False,"status":"no_fit",
          "urgGapId":"lab-no-fit","capture.audio":False}, []),
        ({"lobby.awaitLobby":True}, ["ATAG-005"]),
        ({"executionAuthorized":True}, ["ATAG-001"]),
    ]
    for patch, expected in cases:
        row=copy.deepcopy(sample)
        for key,value in patch.items():
            first,sep,last=key.partition(".")
            if sep:
                row[first][last]=value
            else:
                row[first]=value
        assert [x["code"] for x in validate(row)]==expected, patch
    return len(cases)


def test_native_session_v2():
    d=json.loads((ROOT/"examples/webrtc/session-v2.json").read_bytes())
    assert verify_cases(d, validate_session)==14


def test_atlas_scope():
    rows=json.loads((ROOT/"duplex/projects.json").read_bytes())
    assert len({x["repo"] for x in rows})==116
    assert sum(len(x["tasks"]) for x in rows)==256
    assert sum(x["criteria"] for x in rows)==564
    assert sum(not x["revision"] for x in rows)==39
