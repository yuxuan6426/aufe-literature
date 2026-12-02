"""Persist browser observations and bind completed downloads to PDF intake."""

from pathlib import Path

from common import identifier, now, pdf_digest, public_url, read_json, write_json, writer_lock


def browser_download(job, download_id, observation=None):
    folder = Path(job) / "browser-downloads"
    path = folder / (identifier(download_id) + ".json")
    if observation is None:
        return read_json(path)

    browser = observation["browser"]
    state = observation["state"]
    if browser not in {"chrome", "edge"} or state not in {"pending", "blocked", "completed"}:
        raise ValueError("Record a Chrome or Edge download as pending, blocked or completed.")
    title = observation["title"].strip()
    note = observation["note"].strip()
    if not title or not note:
        raise ValueError("Record the article title and a non-sensitive browser observation.")
    identity = {"id": download_id, "browser": browser, "title": title,
                "source_url": public_url(observation["source_url"])}
    event = {"state": state, "note": note}
    if state == "completed":
        file = Path(observation["file"])
        if not file.is_absolute():
            raise ValueError("Use the browser's absolute path for the completed PDF.")
        event.update(file=str(file), sha256=pdf_digest(file))
    elif "file" in observation:
        raise ValueError("Provide a local PDF only for a completed browser download.")

    with writer_lock(folder):
        receipt = read_json(path) if path.exists() else {**identity, "observations": []}
        if any(receipt[key] != value for key, value in identity.items()):
            raise ValueError("Use the same browser and article when resuming this download.")
        previous = receipt["observations"][-1] if receipt["observations"] else {}
        if previous and all(previous.get(key) == value for key, value in event.items()):
            return receipt
        if previous.get("state") == "completed":
            raise ValueError("This download already has a completed PDF receipt.")
        receipt["observations"].append({**event, "observed_at": now()})
        write_json(path, receipt)
        return receipt


def require_completed_download(job, download_id, source_url, sha256):
    receipt = browser_download(job, download_id)
    last = receipt["observations"][-1]
    if last["state"] != "completed":
        raise ValueError("Wait for the original browser to show this download as completed.")
    if receipt["source_url"] != source_url or last["sha256"] != sha256:
        raise ValueError("The article URL or PDF hash differs from the completed browser receipt.")
    return receipt, last
