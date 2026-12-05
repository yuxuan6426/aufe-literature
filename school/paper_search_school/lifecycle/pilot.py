"""Institutional browser observations and per-provider pacing."""
from collections import Counter
from datetime import timedelta
from pathlib import Path
import uuid

from common import SKILL, digest, identifier, now, public_url, read_json, timestamp, write_json, writer_lock

CATALOG = SKILL / "assets" / "databases.json"
MAX_PROVIDERS = 2
MIN_SECONDS = 60
STOP = {"captcha", "rate_limited", "access_denied", "session_expired", "security_interstitial"}
MODES = {"full-text", "index", "discovery", "open", "unclassified"}
STAGES = {"entry", "institution", "search", "metadata", "full_text"}
OUTCOMES = {"ok", "not_attempted", "unavailable", "not_subscribed", "manual_required",
            "no_result", "abstract_only", "not_applicable", "error"} | STOP
DIRECT = {"manual", "browser_sample", "authorized_browser"}


def registry():
    rows = read_json(CATALOG)["resources"]
    return {row["id"]: row for row in rows}


def passed_round(resource, row, kind):
    stages = row["stages"]
    public = kind == "open" or resource.get("access") == "public"
    last_stage = "full_text" if kind in {"full-text", "open"} else "metadata"
    return (kind != "unclassified" and row["kind"] == kind
            and all(stages.get(name) == "ok" for name in ("entry", "search", last_stage))
            and (public or stages.get("institution") == "ok"))


class Pilot:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.file = self.folder / "pilot.json"
        self.resources = registry()

    def load(self):
        if self.file.exists():
            return read_json(self.file)
        return {"schema": 1, "actions": [], "observations": [], "stops": {}}

    def change(self, callback):
        with writer_lock(self.folder):
            state = self.load()
            answer = callback(state)
            write_json(self.file, state)
            return answer

    def claim(self, database, action, policy, instant=None):
        if action not in {"search", "download"}:
            raise ValueError("Use search or download.")
        if policy.get("automation_allowed") is not True:
            raise ValueError("Document permission for this automated operation, or record a manual observation.")
        public_url(policy["url"])
        if not policy.get("note"):
            raise ValueError("Record what the provider or institution permits.")
        requested = policy.get("min_interval_seconds", MIN_SECONDS)
        if not isinstance(requested, int) or isinstance(requested, bool) or requested < 0:
            raise ValueError("Provider interval must be a non-negative integer.")
        round_number = policy.get("round")
        if round_number is not None and (type(round_number) is not int or round_number not in (1, 2)):
            raise ValueError("Use pilot round 1 or 2, or omit round for a regular research action.")
        kind = self.resources[database].get("kind", "unclassified")
        if action == "download" and kind not in {"full-text", "open"}:
            raise ValueError("Only a confirmed full-text route can reserve a download.")
        provider = self.resources[database]["provider"]
        when = timestamp(instant or now())

        def mutate(state):
            if "webvpn" in state["stops"] or provider in state["stops"]:
                raise ValueError("Route paused by an earlier observation. Record recovery before resuming.")
            active = [event for event in state["actions"] if event["outcome"] == "in_flight"]
            if any(item["provider"] == provider for item in active) or len(active) >= MAX_PROVIDERS:
                raise ValueError("Provider or global concurrency limit reached.")
            prior = [event for event in state["actions"] if event["provider"] == provider]
            quota = policy.get("max_actions_per_24h")
            if quota is not None:
                if type(quota) is not int or quota < 1:
                    raise ValueError("Provider 24-hour budget must be a positive integer.")
                recent = sum(when - timestamp(event["started_at"]) < timedelta(hours=24) for event in prior)
                if recent >= quota:
                    raise ValueError("The provider's recorded 24-hour budget is exhausted.")
            if round_number is not None and any(
                event.get("round") == round_number and event["database"] == database and event["action"] == action
                for event in prior
            ):
                raise ValueError("This database already has that action reserved for the specified round.")
            interval = max(MIN_SECONDS, requested, *(event["min_interval_seconds"] for event in prior[-1:]))
            if prior and when < timestamp(prior[-1]["started_at"]) + timedelta(seconds=interval):
                raise ValueError(f"Wait at least {interval} seconds between provider actions.")
            entry = {"id": uuid.uuid4().hex, "database": database, "provider": provider, "action": action,
                     "started_at": when.isoformat(), "outcome": "in_flight",
                     "min_interval_seconds": interval, "round": round_number,
                     "policy": {field: policy[field] for field in ("url", "note", "automation_allowed")},
                     "official_max_actions_per_24h": quota}
            state["actions"].append(entry)
            return entry

        return self.change(mutate)

    def finish(self, lease, outcome, note, instant=None):
        if outcome not in OUTCOMES | {"unknown_result"} or not note:
            raise ValueError("Record the observed outcome and explanation.")
        when = timestamp(instant or now())

        def mutate(state):
            event = next((row for row in state["actions"] if row["id"] == lease), None)
            if event is None or event["outcome"] != "in_flight":
                raise ValueError("Lease is unknown or already closed.")
            if when < timestamp(event["started_at"]):
                raise ValueError("Finish time cannot precede action start.")
            event.update(outcome=outcome, note=note, finished_at=when.isoformat())
            if outcome in STOP or outcome == "unknown_result":
                scope = "webvpn" if outcome == "session_expired" else event["provider"]
                state["stops"][scope] = {"since": when.isoformat(), "outcome": outcome, "note": note}
            return event

        return self.change(mutate)

    def recover(self, scope, note):
        if not note.strip():
            raise ValueError("Record observed recovery and how it was established.")

        def mutate(state):
            event = state["stops"].pop(scope, None)
            if event is None:
                raise ValueError("The specified route is already unpaused.")
            entry = {"scope": scope, "recovered_at": now(), "note": note, "previous": event}
            state.setdefault("recoveries", []).append(entry)
            return entry

        return self.change(mutate)

    def record(self, observation):
        resource = self.resources[observation["database"]]
        valid_round = observation["round"] in (1, 2) and type(observation["round"]) is int
        if not valid_round or not observation.get("note") or observation.get("mode") not in (
                DIRECT | {"catalog", "historical"}):
            raise ValueError("Record round, mode and what was actually observed.")
        if observation.get("source_url"):
            public_url(observation["source_url"])
        stamp = timestamp(observation["observed_at"])
        stages = observation["stages"]
        if not stages or set(stages) - STAGES or set(stages.values()) - OUTCOMES:
            raise ValueError("Provide observed stages and defined outcomes.")
        for field in ("search_submissions", "download_submissions"):
            count = observation.get(field, 0)
            if type(count) is not int or not 0 <= count <= 1:
                raise ValueError("Each pilot observation allows up to one search and one download submission.")
        if observation["mode"] == "browser_sample" and stages.get("search") in {"ok", "no_result"}:
            if observation.get("search_submissions") != 1:
                raise ValueError("Record the single supervised search submission.")
        kind = observation.get("kind", resource.get("kind", "unclassified"))
        if kind not in MODES:
            raise ValueError("Unknown resource type.")
        if observation["mode"] in {"catalog", "historical"} and stages.get("search") == "ok":
            raise ValueError("Current search success requires direct current browser observation.")
        if observation["mode"] == "authorized_browser" and stages.get("search") == "ok" and not observation.get("search_lease"):
            raise ValueError("Link the authorized automated search event.")
        if stages.get("search") == "ok":
            if not observation.get("sample") or not observation.get("sample_source"):
                raise ValueError("Successful search requires a known sample and its independent source.")
            public_url(observation["sample_source"])
        if stages.get("full_text") == "ok":
            if (kind not in {"full-text", "open"} or not observation.get("sample")
                    or stages.get("metadata") != "ok" or stages.get("search") != "ok"):
                raise ValueError("Full-text success requires matching bibliographic and search evidence.")
            item = identifier(observation.get("paper_id", "missing"))
            folder = self.folder / "papers" / item
            pdf = read_json(folder / "evidence.json") if (folder / "evidence.json").is_file() else {}
            if not pdf.get("identity_verified") or pdf.get("title") != observation["sample"]:
                raise ValueError("Full-text success requires a matching verified task PDF.")
            if digest(folder / "source.pdf") != pdf["sha256"]:
                raise ValueError("The acquired PDF has changed.")
            observation = {**observation, "pdf_sha256": pdf["sha256"]}

        def mutate(state):
            if observation["round"] == 2:
                matching = [row for row in state["observations"] if row["database"] == resource["id"] and row["round"] == 1
                            and row["mode"] in DIRECT]
                first = matching[-1] if matching else None
                if not first or not passed_round(resource, first, kind):
                    raise ValueError("The second round requires a passing first observation.")
                if stamp < timestamp(first["observed_at"]) + timedelta(days=7):
                    raise ValueError("The second round needs a first passing observation at least seven days earlier.")
            for stage, lease_field, activity in (("search", "search_lease", "search"),
                                                  ("full_text", "download_lease", "download")):
                if observation["mode"] == "authorized_browser" and stages.get(stage) == "ok":
                    if not any(event["id"] == observation.get(lease_field) and event["database"] == resource["id"]
                               and event["round"] == observation["round"]
                               and event["action"] == activity and event["outcome"] == "ok"
                               for event in state["actions"]):
                        raise ValueError(f"Successful {activity} requires a closed matching lease.")
            entry = {**observation, "kind": kind, "observed_at": stamp.isoformat()}
            if entry not in state["observations"]:
                state["observations"].append(entry)
            for outcome in set(stages.values()) & STOP:
                scope = "webvpn" if outcome == "session_expired" else resource["provider"]
                state["stops"][scope] = {"since": stamp.isoformat(), "outcome": outcome, "note": observation["note"]}
            return entry

        return self.change(mutate)

    def report(self):
        state = self.load()
        items, route_counter, completed = [], Counter(), Counter()
        for resource in self.resources.values():
            if not resource["journal_scope"]:
                continue
            records = [row for row in state["observations"] if row["database"] == resource["id"]]
            direct = {rnd: [row for row in records if row["round"] == rnd and row["mode"] in DIRECT]
                      for rnd in (1, 2)}
            definition = resource.get("kind", "unclassified")
            kind = direct[2][-1]["kind"] if direct[2] else direct[1][-1]["kind"] if direct[1] else definition
            public = kind == "open" or resource.get("access") == "public"
            pass_round = {rnd: bool(direct[rnd]) and passed_round(resource, direct[rnd][-1], kind)
                          for rnd in (1, 2)}
            completed.update(rnd for rnd, passed in pass_round.items() if passed)
            route = "pending"
            if all(pass_round.values()):
                route = "open" if public else "institutional"
            if resource["provider"] in state["stops"] or ("webvpn" in state["stops"] and kind != "open"):
                route = "paused"
            route_counter[route] += 1
            first = direct[1][-1]["observed_at"] if pass_round[1] else None
            policy_events = [event for event in state["actions"] if event["provider"] == resource["provider"]]
            applicable_policy = policy_events[-1] if policy_events else {}
            items.append({"database": resource["id"], "name": resource["name"], "kind": kind,
                          "round_1": len(direct[1]), "round_2": len(direct[2]), "route": route,
                          "round_1_passed": pass_round[1], "round_2_passed": pass_round[2],
                          "official_max_actions_per_24h": applicable_policy.get("official_max_actions_per_24h"),
                          "policy_evidence": applicable_policy.get("policy"),
                          "earliest_round_2": (timestamp(first) + timedelta(days=7)).isoformat() if first else None,
                          "latest": records[-1] if records else None})
        return {"journal_resources": len(items), "route_counts": dict(route_counter),
                "periods": {str(n): sum(row[f"round_{n}"] > 0 for row in items) for n in (1, 2)},
                "completed_rounds": {str(n): completed[n] for n in (1, 2)},
                "project_defaults": {"max_providers_in_flight": MAX_PROVIDERS, "min_provider_interval_seconds": MIN_SECONDS},
                "observed_submissions": {
                    field: sum(row.get(field, 0) for row in state["observations"] if row["mode"] != "authorized_browser")
                    for field in ("search_submissions", "download_submissions")
                },
                "provider_actions": dict(Counter(entry["provider"] for entry in state["actions"])),
                "stops": state["stops"], "resources": items}
