"""Shared experiment ceiling. Reservations remain counted after interruption."""
import json
from pathlib import Path
import time
if __package__:
    from . import install
else:
    import install

def _load(path):
    try:
        data=json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise ValueError("Initialize the shared benchmark budget before running.") from error
    if not isinstance(data,dict):
        raise ValueError("The benchmark budget ledger is invalid.")
    limit=data.get("maximum_sessions")
    sessions=data.get("sessions")
    if type(limit) is not int or limit<1 or not isinstance(sessions,list) or len(sessions)>limit:
        raise ValueError("The benchmark budget ledger is invalid.")
    for number,item in enumerate(sessions,1):
        if not isinstance(item,dict) or item.get("number")!=number:
            raise ValueError("The benchmark budget ledger has a broken session sequence.")
    return data

def initialize(path,maximum_sessions,prior_sessions):
    """Create a ledger once, optionally importing already reserved sessions."""
    if type(maximum_sessions) is not int or maximum_sessions<1:
        raise ValueError("The authorized session ceiling must be a positive integer.")
    if not isinstance(prior_sessions,(list,tuple)):
        raise ValueError("Prior sessions must be a list or tuple.")
    sessions=[]
    for number,previous in enumerate(prior_sessions,1):
        if not isinstance(previous,dict):
            raise ValueError("Each prior session must be a JSON object.")
        item=dict(previous)
        item["number"]=number
        sessions.append(item)
    if len(sessions)>maximum_sessions:
        raise ValueError("Prior sessions exceed the authorized session ceiling.")
    path=Path(path).resolve()
    with install.locked(path.parent/"budget-lock"):
        if path.exists():
            raise ValueError("The benchmark budget ledger already exists and will not be reset.")
        data=dict(schema_version=1,maximum_sessions=maximum_sessions,sessions=sessions)
        install.write_json(path,data)
    return dict(maximum_sessions=maximum_sessions,reserved=len(sessions),remaining=maximum_sessions-len(sessions))

def remaining(path):
    path=Path(path).resolve()
    with install.locked(path.parent/"budget-lock"):
        data=_load(path)
        return data["maximum_sessions"]-len(data["sessions"])

def reserve(path,case,variant):
    if not isinstance(case,str) or not case.strip() or not isinstance(variant,str) or not variant.strip():
        raise ValueError("A case and variant are required for each reservation.")
    path=Path(path).resolve()
    with install.locked(path.parent/"budget-lock"):
        data=_load(path)
        limit=data["maximum_sessions"]
        sessions=data["sessions"]
        if len(sessions)>=limit:
            raise ValueError("Authorized benchmark session ceiling reached.")
        item=dict(number=len(sessions)+1,case=case,variant=variant,reserved=time.time(),state="reserved")
        sessions.append(item)
        install.write_json(path,data)
        return item["number"]
