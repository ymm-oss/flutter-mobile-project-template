"""正式な参照を使う箇所を現行の Markdown から探す。"""

import argparse
from pathlib import Path

from .. import detail_file, scope_registry, script_output, target_spec
from ..clock import utc_now
from ..markdown_reader import MarkdownDocument, has_scheme, is_dlid, read_document


def sites_of(path: str, document: MarkdownDocument, wanted: set[str]):
    definitions = {
        d.label: d.dlid for d in document.references
        if d.dlid in wanted and not has_scheme(d.href)
    }
    doc_id = document.frontmatter.doc_link_id
    seen = set()
    for link in document.links:
        dlid = definitions.get(link.reference_label)
        if dlid is None or (dlid, link.line) in seen:
            continue
        seen.add((dlid, link.line))
        heading = next((
            h for h in reversed(document.headings)
            if h.start_line <= link.line < h.section_end_line
        ), None)
        yield dlid, {
            "path": path,
            "line": link.line + 1,
            "doc_link_id": doc_id,
            "section_id": heading.section_id if heading else doc_id,
            "heading_line": heading.start_line + 1 if heading else None,
        }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--project-root", type=Path, default=Path.cwd())
    parser.add_argument("--dlids", nargs="+", action="extend", required=True)
    target_spec.add_target_arguments(parser)
    args = parser.parse_args(argv)
    root = args.project_root.resolve()
    found = {dlid: [] for dlid in args.dlids}
    if invalid := [dlid for dlid in found if not is_dlid(dlid)]:
        return script_output.emit_error([f"DLID として認識できない値: {v!r}" for v in invalid])
    try:
        spec = scope_registry.parse_namespace(args, root, allow_all_scopes=True)
    except (target_spec.TargetSpecError, scope_registry.ScopeRegistryError) as exc:
        return script_output.emit_error(exc.errors)
    expansion = target_spec.expand(spec, root)
    checked_at = utc_now()
    scanned = []
    unreadable = []
    wanted = set(found)
    for path in expansion.files:
        try:
            text = (root / path).read_bytes().decode("utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            unreadable.append({"path": path, "reason": str(exc)})
            continue
        scanned.append(path)
        for dlid, site in sites_of(path, read_document(text), wanted):
            found[dlid].append(site)
    referenced = sum(bool(sites) for sites in found.values())
    without_section = sum(
        site["section_id"] is None for sites in found.values() for site in sites
    )
    warnings = list(expansion.warnings)
    if without_section:
        warnings.append(f"節の DLID が無い箇所が {without_section} 件ある")
    return detail_file.emit_with_detail(
        root, "find-referrers", target_spec.label_of(spec),
        {
            "summary": {
                "dlids": len(found),
                "referenced_dlids": referenced,
                "unreferenced_dlids": len(found) - referenced,
                "sites": sum(map(len, found.values())),
                "sites_without_section_id": without_section,
                "scanned_documents": len(scanned),
                "unreadable_documents": len(unreadable),
            },
            "scope": {"target": spec.to_dict(), "checked_at": checked_at},
            "problems": [p.to_dict() for p in expansion.problems],
            "warnings": warnings,
        },
        {
            "referrers": [{"dlid": dlid, "sites": sites} for dlid, sites in found.items()],
            "scanned_documents": scanned,
            "unreadable_documents": unreadable,
        },
    )


if __name__ == "__main__":
    raise SystemExit(main())
