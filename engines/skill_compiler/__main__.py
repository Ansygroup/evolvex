import argparse
import sys
from pathlib import Path

from engines.skill_compiler import examples, skill_md, validate


def _validate(paths: list[Path]) -> int:
    errors = 0
    for path in paths:
        for target, problems in validate.validate_path(path):
            if not problems:
                print(f"OK {target}")
            for problem in problems:
                errors += problem.level == "error"
                print(f"{problem.level.upper()} {target}: {problem.message}")
    print(f"{errors} error(s)")
    return 1 if errors else 0


def _registry_document(skill_id: str, version: str) -> skill_md.SkillDocument:
    from core.config import Settings
    from core.db.engine import create_db_engine, make_session_factory
    from engines.skill_compiler.records import from_registry

    settings = Settings()
    if settings.database_url is None:
        raise skill_md.ExportError("EVOLVEX_DATABASE_URL is not set")
    engine = create_db_engine(settings.database_url)
    try:
        with make_session_factory(engine)() as session:
            return from_registry(session, skill_id, version)
    finally:
        engine.dispose()


def _export(args: argparse.Namespace) -> int:
    try:
        if args.example:
            if args.example not in examples.EXAMPLES:
                raise skill_md.ExportError(f"unknown example {args.example!r}")
            doc = examples.EXAMPLES[args.example]
        else:
            if not (args.skill and args.version):
                raise skill_md.ExportError("give --example, or --skill with --version")
            doc = _registry_document(args.skill, args.version)
        target = skill_md.write(doc, args.out)
    except skill_md.ExportError as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 2
    print(f"wrote {target}")
    return _validate([target.parent])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m engines.skill_compiler")
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("validate", help="check SKILL.md files")
    check.add_argument("paths", nargs="+", type=Path)
    export = commands.add_parser("export", help="write <out>/<name>/SKILL.md; never overwrites")
    export.add_argument("--example", help="a built-in example skill id")
    export.add_argument("--skill", help="skill id in the registry (needs EVOLVEX_DATABASE_URL)")
    export.add_argument("--version")
    export.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.command == "validate":
        return _validate(args.paths)
    return _export(args)


if __name__ == "__main__":
    sys.exit(main())
