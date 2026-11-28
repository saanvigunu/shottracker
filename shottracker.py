#!/usr/bin/env python3
"""shottracker - a small CLI for logging basketball shooting sessions.

You log makes/attempts by spot on the court after each session. The tool
computes shooting percentages by spot and by zone, and shows trends across
your logged sessions. Every number comes from sessions you logged yourself;
there are no comparisons to other players and no assumed stats.

Data lives in a plain JSON file (default: ~/.shottracker/sessions.json).

Commands:
  log      record a session (one spot per log call; repeat per spot)
  list     show logged sessions
  stats    shooting percentages by spot and zone, with attempt counts
  trend    percentage across sessions, overall or for one spot
  spots    list the court spots you can log against
  sample   write a clearly-labeled FICTIONAL sample data file for trying it out
"""

import argparse
import json
import os
import sys
from datetime import date

DEFAULT_DATA_PATH = os.path.expanduser("~/.shottracker/sessions.json")

# Court spots you can log against. Zone rollups group them for stats.
SPOTS = {
    "layup": "paint",
    "free_throw": "free throw",
    "left_elbow": "midrange",
    "right_elbow": "midrange",
    "left_baseline": "midrange",
    "right_baseline": "midrange",
    "left_corner_3": "three point",
    "right_corner_3": "three point",
    "left_wing_3": "three point",
    "right_wing_3": "three point",
    "top_3": "three point",
}

FICTIONAL_NOTICE = (
    "FICTIONAL sample data for trying out the commands. "
    "These are not anyone's real shooting sessions."
)


def load_data(path):
    if not os.path.exists(path):
        return {"sessions": []}
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if "sessions" not in data or not isinstance(data["sessions"], list):
        raise SystemExit(f"error: {path} does not look like a shottracker data file")
    return data


def save_data(path, data):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, sort_keys=False)
        f.write("\n")


def validate_spot(spot):
    if spot not in SPOTS:
        raise SystemExit(
            f"error: unknown spot '{spot}'. Run `shottracker spots` to see the list."
        )


def validate_counts(makes, attempts):
    if attempts <= 0:
        raise SystemExit("error: attempts must be at least 1")
    if makes < 0:
        raise SystemExit("error: makes cannot be negative")
    if makes > attempts:
        raise SystemExit(
            f"error: makes ({makes}) cannot exceed attempts ({attempts})"
        )


def cmd_log(args):
    validate_spot(args.spot)
    validate_counts(args.makes, args.attempts)
    session_date = args.date or date.today().isoformat()
    try:
        date.fromisoformat(session_date)
    except ValueError:
        raise SystemExit(f"error: date '{session_date}' is not YYYY-MM-DD")

    data = load_data(args.data)
    session = find_session(data, session_date)
    if session is None:
        session = {"date": session_date, "notes": args.notes or "", "shots": {}}
        data["sessions"].append(session)
    elif args.notes:
        session["notes"] = args.notes

    shots = session["shots"].setdefault(args.spot, {"makes": 0, "attempts": 0})
    shots["makes"] += args.makes
    shots["attempts"] += args.attempts
    save_data(args.data, data)
    print(
        f"logged {args.makes}/{args.attempts} from {args.spot} "
        f"for {session_date} (spot total now {shots['makes']}/{shots['attempts']})"
    )


def find_session(data, session_date):
    for s in data["sessions"]:
        if s.get("date") == session_date:
            return s
    return None


def pct(makes, attempts):
    if attempts == 0:
        return None
    return 100.0 * makes / attempts


def fmt_pct(makes, attempts):
    p = pct(makes, attempts)
    if p is None:
        return "  -  "
    return f"{p:5.1f}%"


def cmd_list(args):
    data = load_data(args.data)
    sessions = data["sessions"]
    if not sessions:
        print("no sessions logged yet. Use `shottracker log` after your next run.")
        return
    for s in sorted(sessions, key=lambda x: x.get("date", "")):
        makes = sum(v["makes"] for v in s["shots"].values())
        attempts = sum(v["attempts"] for v in s["shots"].values())
        notes = s.get("notes") or ""
        line = (
            f"{s.get('date', '?')}  {makes:>3}/{attempts:<3} "
            f"{fmt_pct(makes, attempts)}  {len(s['shots'])} spot(s)"
        )
        if notes:
            line += f"  - {notes}"
        print(line)


def cmd_stats(args):
    data = load_data(args.data)
    if not data["sessions"]:
        print("no sessions logged yet. Use `shottracker log` after your next run.")
        return
    by_spot = {}
    for s in data["sessions"]:
        for spot, v in s["shots"].items():
            agg = by_spot.setdefault(spot, {"makes": 0, "attempts": 0})
            agg["makes"] += v["makes"]
            agg["attempts"] += v["attempts"]

    by_zone = {}
    for spot, agg in by_spot.items():
        zone = SPOTS.get(spot, "other")
        z = by_zone.setdefault(zone, {"makes": 0, "attempts": 0})
        z["makes"] += agg["makes"]
        z["attempts"] += agg["attempts"]

    print("by spot (only spots you have logged appear here):")
    for spot in sorted(by_spot, key=lambda s: -by_spot[s]["attempts"]):
        a = by_spot[spot]
        print(f"  {spot:<16} {a['makes']:>3}/{a['attempts']:<3}  {fmt_pct(a['makes'], a['attempts'])}")
    print("\nby zone:")
    for zone in ("paint", "midrange", "three point", "free throw", "other"):
        if zone in by_zone:
            a = by_zone[zone]
            print(f"  {zone:<12} {a['makes']:>3}/{a['attempts']:<3}  {fmt_pct(a['makes'], a['attempts'])}")


def cmd_trend(args):
    data = load_data(args.data)
    sessions = sorted(data["sessions"], key=lambda x: x.get("date", ""))
    if not sessions:
        print("no sessions logged yet.")
        return
    spot = args.spot
    if spot:
        validate_spot(spot)
    print(f"trend for {'spot: ' + spot if spot else 'all spots'} (per session):")
    for s in sessions:
        if spot:
            v = s["shots"].get(spot)
            if not v:
                print(f"  {s.get('date', '?')}  no shots logged from {spot}")
                continue
            print(
                f"  {s.get('date', '?')}  {v['makes']:>3}/{v['attempts']:<3}  "
                f"{fmt_pct(v['makes'], v['attempts'])}"
            )
        else:
            makes = sum(v["makes"] for v in s["shots"].values())
            attempts = sum(v["attempts"] for v in s["shots"].values())
            print(f"  {s.get('date', '?')}  {makes:>3}/{attempts:<3}  {fmt_pct(makes, attempts)}")


def cmd_spots(_args):
    print("court spots (zone):")
    for spot, zone in SPOTS.items():
        print(f"  {spot:<16} {zone}")


def cmd_sample(args):
    """Write a small FICTIONAL sample data file so you can try the commands."""
    if os.path.exists(args.data):
        raise SystemExit(
            f"error: {args.data} already exists; not overwriting a data file. "
            "Point --data at a fresh path for the sample."
        )
    sample = {
        "notice": FICTIONAL_NOTICE,
        "sessions": [
            {
                "date": "2026-11-01",
                "notes": "fictional sample session",
                "shots": {
                    "layup": {"makes": 8, "attempts": 10},
                    "free_throw": {"makes": 6, "attempts": 10},
                    "left_wing_3": {"makes": 3, "attempts": 10},
                },
            },
            {
                "date": "2026-11-08",
                "notes": "fictional sample session",
                "shots": {
                    "layup": {"makes": 9, "attempts": 10},
                    "free_throw": {"makes": 7, "attempts": 10},
                    "left_wing_3": {"makes": 4, "attempts": 10},
                    "right_elbow": {"makes": 5, "attempts": 10},
                },
            },
            {
                "date": "2026-11-15",
                "notes": "fictional sample session",
                "shots": {
                    "layup": {"makes": 9, "attempts": 10},
                    "free_throw": {"makes": 8, "attempts": 10},
                    "left_wing_3": {"makes": 5, "attempts": 10},
                    "right_elbow": {"makes": 6, "attempts": 10},
                    "top_3": {"makes": 2, "attempts": 10},
                },
            },
        ],
    }
    save_data(args.data, sample)
    print(f"wrote fictional sample data to {args.data}")
    print("note: " + FICTIONAL_NOTICE)


def build_parser():
    p = argparse.ArgumentParser(
        prog="shottracker",
        description="Log basketball shooting sessions and see your own percentages.",
    )
    p.add_argument(
        "--data",
        default=DEFAULT_DATA_PATH,
        help=f"path to the data file (default: {DEFAULT_DATA_PATH})",
    )
    sub = p.add_subparsers(dest="command", required=True)

    pl = sub.add_parser("log", help="record makes/attempts for one spot in a session")
    pl.add_argument("--spot", required=True, help="court spot (see `spots`)")
    pl.add_argument("--makes", type=int, required=True)
    pl.add_argument("--attempts", type=int, required=True)
    pl.add_argument("--date", help="session date YYYY-MM-DD (default: today)")
    pl.add_argument("--notes", help="short note for the session")
    pl.set_defaults(func=cmd_log)

    sub.add_parser("list", help="list logged sessions").set_defaults(func=cmd_list)
    sub.add_parser("stats", help="percentages by spot and zone").set_defaults(func=cmd_stats)

    pt = sub.add_parser("trend", help="percentage across sessions")
    pt.add_argument("--spot", help="limit to one spot")
    pt.set_defaults(func=cmd_trend)

    sub.add_parser("spots", help="list court spots").set_defaults(func=cmd_spots)

    ps = sub.add_parser("sample", help="write a fictional sample data file")
    ps.set_defaults(func=cmd_sample)

    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
