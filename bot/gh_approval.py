"""Approval through GitHub itself (no Telegram needed).

daily.py opens an Issue with the videos. The owner gets a notification in the GitHub mobile app
(and by email), watches the videos, and comments:  ok  /  redo  /  cancel
That comment starts the 'Approvals' workflow instantly, which publishes (or remakes / cancels)."""
import json
import os
import subprocess

REPO = os.environ.get("GITHUB_REPOSITORY", "")


def gh(*args, capture=True):
    r = subprocess.run(["gh", *args], capture_output=capture, text=True, check=True)
    return r.stdout


def asset_url(batch, name):
    return f"https://github.com/{REPO}/releases/download/batch-{batch}/{name}"


def open_issue(batch, meta, times, topics_line):
    lines = [f"<!-- batch:{batch} -->",
             f"## 🎬 Aaj ki videos tayyar hain ({batch})", "",
             f"🔎 **Research:** {topics_line}", "",
             f"![thumbnail]({asset_url(batch, 'thumb.jpg')})", "",
             "| Video | Post time (PKT) | Title | Dekhein |", "|---|---|---|---|"]
    for key, item in meta["items"].items():
        lines.append(f"| {key} | {times.get(key, '')} | {item['title']} | [▶️ video]({asset_url(batch, item['file'])}) |")
    if meta.get("problems"):
        lines += ["", f"⚠️ Reviewer notes: `{meta['problems']}`"]
    lines += ["", f"[Saare scenes ek nazar mein]({asset_url(batch, 'review.png')})", "",
              "---", "### Jawab neeche comment mein likhein:",
              "- **ok**: YouTube + Facebook par schedule kar do",
              "- **redo**: naya set banao",
              "- **cancel**: aaj kuch post nahi karna",
              "", "_Aap ke 'ok' ke baghair kuch bhi post nahi hoga._"]
    try:
        gh("label", "create", "approval", "--color", "FFD93B", "--force")
    except Exception:
        pass
    return gh("issue", "create", "--title", f"🎬 Approval: {batch}", "--body", "\n".join(lines), "--label", "approval").strip()


def comment(number, text):
    gh("issue", "comment", str(number), "--body", text)


def close(number):
    gh("issue", "close", str(number))


def read_event():
    """Returns (issue_number, batch, command) for an owner's command, else None.
    Two ways: a comment on an approval issue, or a new issue titled 'APPROVE <batch>' /
    'REDO <batch>' / 'CANCEL <batch>' (that is what the dashboard buttons open)."""
    path = os.environ.get("GITHUB_EVENT_PATH")
    if not path or not os.path.exists(path):
        return None
    ev = json.load(open(path))
    issue, c = ev.get("issue", {}), ev.get("comment", {})
    if issue and not c and ev.get("action") == "opened":
        if issue.get("author_association") not in ("OWNER", "MEMBER", "COLLABORATOR"):
            return None
        parts = (issue.get("title") or "").strip().split()
        if len(parts) >= 2:
            cmd = {"APPROVE": "ok", "REDO": "redo", "CANCEL": "no"}.get(parts[0].upper())
            if cmd:
                return issue["number"], parts[1], cmd
        return None
    if not issue or not c:
        return None
    if c.get("author_association") not in ("OWNER", "MEMBER", "COLLABORATOR"):
        return None  # only the channel owner may approve
    body = issue.get("body") or ""
    if "<!-- batch:" not in body:
        return None
    batch = body.split("<!-- batch:")[1].split(" -->")[0].strip()
    txt = (c.get("body") or "").strip().lower()
    word = txt.split()[0] if txt else ""
    cmd = {"ok": "ok", "okay": "ok", "post": "ok", "haan": "ok", "yes": "ok", "✅": "ok",
           "redo": "redo", "naya": "redo", "dobara": "redo",
           "cancel": "no", "no": "no", "nahi": "no"}.get(word.strip("!.,"))
    return (issue["number"], batch, cmd) if cmd else None


def close_batch_issues(batch, skip=None):
    """Close the day's approval issue once a decision was made from the dashboard."""
    try:
        rows = json.loads(gh("issue", "list", "--label", "approval", "--state", "open", "--json", "number,body"))
        for r in rows:
            if f"<!-- batch:{batch} -->" in (r.get("body") or "") and r["number"] != skip:
                close(r["number"])
    except Exception as e:
        print("could not close approval issue:", e)
