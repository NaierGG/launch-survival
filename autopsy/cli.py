"""CLI: capture, analyse, write the story, draw the charts, export the page."""

from __future__ import annotations

import argparse
import sys

from . import brief, charts, cohort


def cmd_scan(args):
    c = cohort.client()
    result = cohort.run(c, window=args.window, limit=args.limit)
    path = cohort.save(result)
    s = result["study"]
    print(f"cohort {result['cohort_size']} pools · analysed {s['pools']} · dead {s['dead']} ({s['dead_share']:.1%})")
    print(f"median lifetime {s['median_lifetime_hours']}h · first-day volume share {s['volume_share_first_day_weighted']:.1%}")
    print(f"written {path}")
    brief.write(result)
    charts.write_all(result)
    return 0


def cmd_brief(args):
    print(brief.write(cohort.load(args.file), args.out))
    return 0


def cmd_charts(args):
    print(charts.write_all(cohort.load(args.file), args.dir))
    return 0


def cmd_page(args):
    """Write docs/index.html: the page with the charts inlined and the data baked in."""
    from . import export

    print(export.write(cohort.load(args.file), args.out))
    return 0


def cmd_serve(args):
    from . import server

    server.serve(cohort.load(args.file), host=args.host, port=args.port)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="autopsy")
    sub = parser.add_subparsers(dest="command", required=True)

    scan = sub.add_parser("scan", help="capture a birth cohort and analyse every pool")
    scan.add_argument("--window", default="30d")
    scan.add_argument("--limit", type=int, default=None)
    scan.set_defaults(func=cmd_scan)

    b = sub.add_parser("brief", help="write the story")
    b.add_argument("--file", default=None)
    b.add_argument("--out", default=None)
    b.set_defaults(func=cmd_brief)

    ch = sub.add_parser("charts", help="write the chart images")
    ch.add_argument("--file", default=None)
    ch.add_argument("--dir", default=None)
    ch.set_defaults(func=cmd_charts)

    pg = sub.add_parser("page", help="write docs/index.html with the charts and data baked in")
    pg.add_argument("--file", default=None)
    pg.add_argument("--out", default=None)
    pg.set_defaults(func=cmd_page)

    s = sub.add_parser("serve", help="serve the page")
    s.add_argument("--file", default=None)
    s.add_argument("--host", default="127.0.0.1")
    s.add_argument("--port", type=int, default=8789)
    s.set_defaults(func=cmd_serve)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
