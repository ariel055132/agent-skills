#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["tree-sitter==0.25.2", "tree-sitter-java==0.23.5"]
# ///
"""Extract a bounded, source-only Java type graph. See references/java-class-graph.md."""

from __future__ import annotations

import argparse
from collections import Counter, deque
from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import sys
from typing import Any


TYPE_KINDS = {
    "class_declaration": "class", "interface_declaration": "interface",
    "enum_declaration": "enum", "record_declaration": "record",
    "annotation_type_declaration": "annotation",
}
PRIORITY = {"extends": 0, "implements": 0, "field_type": 1,
            "parameter_type": 2, "return_type": 2, "type_argument": 2}
EXCLUDED_DIRS = {".git", ".hg", ".svn", ".gradle", ".idea", ".venv", "venv",
                 "node_modules", "target", "build", "out", "dist", "test", "tests",
                 "generated", "generated-sources", "generated-test-sources"}
DIAGNOSTIC_SAMPLE_LIMIT = 20


class InputError(Exception):
    """A request cannot produce an entry graph (CLI exit 2)."""


@dataclass(frozen=True)
class Issue:
    code: str
    message: str
    path: str | None = None


@dataclass
class Diagnostics:
    counts: Counter = field(default_factory=Counter)
    samples: list[dict] = field(default_factory=list)
    seen: set[tuple] = field(default_factory=set)

    def add(self, issue: Issue, **context: Any) -> None:
        key = (issue.code, issue.path, tuple(sorted(context.items())))
        if key in self.seen:
            return
        self.seen.add(key)
        self.counts[issue.code] += 1
        if len(self.samples) < DIAGNOSTIC_SAMPLE_LIMIT:
            sample = {"code": issue.code, "message": issue.message, **context}
            if issue.path is not None:
                sample["file"] = issue.path
            self.samples.append(sample)


def text(node: Any) -> str:
    return node.text.decode("utf-8") if node is not None else ""


def compact(value: str) -> str:
    return " ".join(value.split())


def modifiers(node: Any) -> list[str]:
    mod = next((c for c in node.named_children if c.type == "modifiers"), None)
    if mod is None:
        return []
    return [text(c) for c in mod.children if not c.is_named]


def body_children(node: Any) -> list[Any]:
    body = node.child_by_field_name("body")
    if body is None:
        return []
    result = []
    for child in body.named_children:
        if child.type == "enum_body_declarations":
            result.extend(child.named_children)
        else:
            result.append(child)
    return result


def type_parameters(node: Any) -> set[str]:
    params = node.child_by_field_name("type_parameters")
    if params is None:
        return set()
    return {text(name) for p in params.named_children if p.type == "type_parameter"
            for name in p.named_children if name.type == "type_identifier"}


def type_base(node: Any) -> str:
    """The raw qualified name, without type arguments or type annotations."""
    if node.type in {"type_identifier", "identifier"}:
        return text(node)
    if node.type == "generic_type":
        return type_base(node.named_children[0])
    if node.type == "scoped_type_identifier":
        return ".".join(filter(None, (type_base(c) for c in node.named_children
                                     if c.type not in {"type_arguments", "annotation", "marker_annotation"})))
    return ""


def type_references(node: Any, argument: bool = False) -> list[tuple[str, bool]]:
    """Read type nodes only; annotations and expressions cannot become types."""
    if node is None:
        return []
    if node.type in {"annotation", "marker_annotation", "dimensions"}:
        return []
    if node.type in {"type_identifier", "identifier"}:
        return [(text(node), argument)]
    if node.type in {"scoped_type_identifier", "generic_type"}:
        result = [(type_base(node), argument)]
        pending = list(node.named_children)
        while pending:
            current = pending.pop(0)
            if current.type == "type_arguments":
                for child in current.named_children:
                    result.extend(type_references(child, True))
            elif current.type in {"scoped_type_identifier", "generic_type"}:
                pending.extend(current.named_children)
        return result
    result = []
    for child in node.named_children:
        result.extend(type_references(child, argument))
    return result


@dataclass
class Unit:
    path: Path
    relative_path: str
    tree: Any
    package: str
    imports: dict[str, list[str]]
    wildcards: list[str]

    def find(self, fqn: str) -> Located | None:
        prefix = self.package + "." if self.package else ""
        if not fqn.startswith(prefix):
            return None
        parts = fqn[len(prefix):].split(".")
        children = self.tree.root_node.named_children
        ancestors = []
        for part in parts:
            matches = [n for n in children if n.type in TYPE_KINDS
                       and text(n.child_by_field_name("name")) == part]
            if len(matches) != 1:
                return None
            node = matches[0]
            ancestors.append(node)
            children = body_children(node)
        return Located(fqn, self, ancestors[-1], tuple(ancestors))


@dataclass
class Located:
    fqn: str
    unit: Unit
    node: Any
    ancestors: tuple[Any, ...]


class SourceStore:
    def __init__(self, options: argparse.Namespace):
        from tree_sitter import Language, Parser
        import tree_sitter_java

        self.options = options
        self.project = options.project
        self.parser = Parser(Language(tree_sitter_java.language()))
        self.units: dict[Path, Unit | Issue] = {}
        self.parsed_files = 0
        self.bytes_read = 0
        self.roots = self._roots()
        self.paths: dict[str, list[Path]] = {}
        for root in self.roots:
            for base, dirs, files in os.walk(root, onerror=self._walk_error):
                relative = Path(base).relative_to(root)
                excluded = set()
                if not self.known_source_roots:
                    if relative == Path("."):
                        excluded = EXCLUDED_DIRS
                    elif relative == Path("src"):
                        excluded = {"test", "tests"}
                # Within a confirmed source root, build/test/out can be legal packages.
                dirs[:] = sorted(d for d in dirs if d not in excluded and not d.startswith(".")
                                 and not (Path(base) / d).is_symlink())
                for name in sorted(files):
                    path = Path(base) / name
                    if name.endswith(".java") and not path.is_symlink():
                        self.paths.setdefault(name, []).append(path)
        self.paths = {key: sorted(set(paths)) for key, paths in self.paths.items()}

    @staticmethod
    def _walk_error(error: OSError) -> None:
        raise error

    def _roots(self) -> list[Path]:
        if self.options.source_root:
            self.known_source_roots = True
            roots = []
            for value in self.options.source_root:
                path = Path(value)
                path = (self.project / path).resolve() if not path.is_absolute() else path.resolve()
                if not path.is_dir() or not path.is_relative_to(self.project):
                    raise InputError(f"source root must be a directory inside --project: {value}")
                roots.append(path)
            # Collapse overlapping roots so discovery and ambiguity counts remain stable.
            return [p for p in sorted(set(roots))
                    if not any(p != q and p.is_relative_to(q) for q in roots)]
        roots = []
        for base, dirs, _ in os.walk(self.project, onerror=self._walk_error):
            path = Path(base)
            if path.parts[-3:] == ("src", "main", "java"):
                roots.append(path)
                dirs[:] = []
            else:
                dirs[:] = sorted(d for d in dirs if d not in EXCLUDED_DIRS
                                 and not (path / d).is_symlink())
        # A path index in a plain Java project still does not read source contents.
        self.known_source_roots = bool(roots)
        return sorted(roots) or [self.project]

    def candidates(self, fqn: str) -> list[Path]:
        parts = fqn.split(".")
        result = set()
        # A.B.Inner may be declared in A/B.java, rather than A/B/Inner.java.
        for count in range(len(parts), 0, -1):
            suffix = tuple(parts[:count - 1] + [parts[count - 1] + ".java"])
            for path in self.paths.get(suffix[-1], []):
                if path.parts[-len(suffix):] == suffix:
                    result.add(path)
        return sorted(result)

    def unit(self, path: Path, allow_parse: bool) -> Unit | Issue:
        if path in self.units:
            return self.units[path]
        relative = path.relative_to(self.project).as_posix()
        if not allow_parse:
            return Issue("max_classes", "Class budget reached; this candidate was not parsed.", relative)
        if self.parsed_files >= self.options.max_files:
            return Issue("max_files", "Parser file budget reached; this candidate was not parsed.", relative)
        try:
            if path.stat().st_size > self.options.max_file_bytes:
                result = Issue("max_file_bytes", "Source exceeds the per-file byte budget.", relative)
                self.units[path] = result
                return result
            with path.open("rb") as stream:
                source = stream.read(self.options.max_file_bytes + 1)
            self.bytes_read += len(source)
            if len(source) > self.options.max_file_bytes:
                result = Issue("max_file_bytes", "Source grew beyond the per-file byte budget.", relative)
                self.units[path] = result
                return result
            source.decode("utf-8")
        except (OSError, UnicodeError) as error:
            result = Issue("source_read_error", str(error), relative)
            self.units[path] = result
            return result
        self.parsed_files += 1
        tree = self.parser.parse(source)
        if tree.root_node.has_error:
            stack = [tree.root_node]
            first = tree.root_node
            while stack:
                current = stack.pop()
                if current.type == "ERROR" or current.is_missing:
                    first = current
                    break
                stack.extend(reversed([c for c in current.children if c.has_error or c.is_missing]))
            result = Issue("syntax_error", f"Java syntax error at line {first.start_point.row + 1}.", relative)
            self.units[path] = result
            return result
        package = ""
        imports: dict[str, list[str]] = {}
        wildcards = []
        for child in tree.root_node.named_children:
            if child.type not in {"package_declaration", "import_declaration"}:
                continue
            name = next((c for c in child.named_children
                         if c.type in {"identifier", "scoped_identifier"}), None)
            if name is None:
                continue
            value = text(name)
            if child.type == "package_declaration":
                package = value
            elif any(c.type == "asterisk" for c in child.named_children):
                wildcards.append(value)
            else:
                imports.setdefault(value.rsplit(".", 1)[-1], []).append(value)
        result = Unit(path, relative, tree, package, imports, sorted(set(wildcards)))
        self.units[path] = result
        return result

    def locate(self, fqn: str, allow_parse: bool = True) -> Located | Issue | None:
        found = []
        issues = []
        for path in self.candidates(fqn):
            unit = self.unit(path, allow_parse)
            if isinstance(unit, Issue):
                issues.append(unit)
            else:
                located = unit.find(fqn)
                if located is not None:
                    found.append(located)
        if len(found) > 1:
            return Issue("ambiguous_type", f"Multiple source declarations match {fqn}; narrow --source-root.")
        if issues:
            # Never choose one candidate when another candidate could not be checked.
            return issues[0]
        return found[0] if found else None


@dataclass(frozen=True)
class Reference:
    name: str
    kind: str
    member: str
    line: int
    expression: str


def extract_type(located: Located, max_members: int) -> tuple[dict, list[Reference]]:
    node = located.node
    refs: set[Reference] = set()
    members = []
    class_params = set().union(*(type_parameters(n) for n in located.ancestors))

    def add_type(type_node: Any, kind: str, member: str, params: set[str]) -> None:
        if type_node is None:
            return
        expression = compact(text(type_node))
        for name, argument in type_references(type_node):
            if not name or name.split(".")[0] in params:
                continue
            relation = "type_argument" if argument and kind in {"extends", "implements"} else kind
            refs.add(Reference(name, relation, member, type_node.start_point.row + 1, expression))

    def add_bounds(declaration: Any, member: str, params: set[str]) -> None:
        declarations = declaration.child_by_field_name("type_parameters")
        if declarations is not None:
            for parameter in declarations.named_children:
                for bound in parameter.named_children:
                    if bound.type == "type_bound":
                        add_type(bound, "type_argument", member, params)

    def parameters(parameters_node: Any, kind: str, owner: str, params: set[str]) -> list[str]:
        result = []
        if parameters_node is None:
            return result
        for param in parameters_node.named_children:
            if param.type == "receiver_parameter":
                # A receiver is not an argument supplied by the caller.
                continue
            if param.type not in {"formal_parameter", "spread_parameter", "receiver_parameter"}:
                continue
            type_node = param.child_by_field_name("type")
            name_node = param.child_by_field_name("name")
            if param.type == "spread_parameter":
                type_node = next((c for c in param.named_children if c.type not in {"modifiers", "variable_declarator"}), None)
                declarator = next((c for c in param.named_children if c.type == "variable_declarator"), None)
                name_node = declarator.child_by_field_name("name") if declarator else None
            typename = compact(text(type_node))
            dimensions = compact(text(param.child_by_field_name("dimensions")))
            suffix = "..." if param.type == "spread_parameter" else dimensions
            name = text(name_node)
            result.append(f"{typename}{suffix} {name}".strip())
            add_type(type_node, kind, owner, params)
            if kind == "field_type":
                members.append({"kind": "record_component", "name": name,
                                "signature": result[-1], "line": param.start_point.row + 1})
        return result

    for child in node.named_children:
        if child.type in {"superclass", "extends_interfaces"}:
            add_type(child, "extends", "", class_params)
        elif child.type == "super_interfaces":
            add_type(child, "implements", "", class_params)
    add_bounds(node, "", class_params)
    if node.type == "record_declaration":
        parameters(node.child_by_field_name("parameters"), "field_type", "<record>", class_params)
    for child in body_children(node):
        if child.type in {"field_declaration", "constant_declaration"}:
            type_node = child.child_by_field_name("type")
            prefix = " ".join(modifiers(child) + [compact(text(type_node))])
            for variable in child.named_children:
                if variable.type != "variable_declarator":
                    continue
                name = text(variable.child_by_field_name("name"))
                dims = compact(text(variable.child_by_field_name("dimensions")))
                members.append({"kind": "field", "name": name, "signature": f"{prefix} {name}{dims}",
                                "line": variable.start_point.row + 1})
                add_type(type_node, "field_type", name, class_params)
        elif child.type in {"method_declaration", "constructor_declaration", "compact_constructor_declaration",
                            "annotation_type_element_declaration"}:
            name = text(child.child_by_field_name("name"))
            method_params = class_params | type_parameters(child)
            parameter_node = child.child_by_field_name("parameters")
            if child.type == "compact_constructor_declaration":
                parameter_node = node.child_by_field_name("parameters")
            param_text = parameters(parameter_node, "parameter_type", name, method_params)
            add_bounds(child, name, method_params)
            return_node = child.child_by_field_name("type")
            add_type(return_node, "return_type", name, method_params)
            method_type = "constructor" if "constructor" in child.type else "method"
            pieces = modifiers(child)
            for attr in ("type_parameters", "type"):
                value = compact(text(child.child_by_field_name(attr)))
                if value:
                    pieces.append(value)
            pieces.append(f"{name}({', '.join(param_text)})")
            dimensions = text(child.child_by_field_name("dimensions"))
            if dimensions:
                pieces[-1] += compact(dimensions)
            throws = next((c for c in child.named_children if c.type == "throws"), None)
            if throws:
                pieces.append(compact(text(throws)))
            member = {"kind": method_type, "name": name, "signature": " ".join(pieces),
                      "line": child.start_point.row + 1}
            if parameter_node is not None:
                receiver = next((p for p in parameter_node.named_children if p.type == "receiver_parameter"), None)
                if receiver is not None:
                    member["receiver"] = compact(text(receiver))
            members.append(member)
        elif child.type == "enum_constant":
            name = text(child.child_by_field_name("name"))
            members.append({"kind": "enum_constant", "name": name, "signature": name,
                            "line": child.start_point.row + 1})
    result = {"id": located.fqn, "kind": TYPE_KINDS[node.type], "modifiers": modifiers(node),
              "file": located.unit.relative_path, "line": node.start_point.row + 1,
              "type_parameters": sorted(type_parameters(node)), "members": members[:max_members],
              "members_omitted": max(0, len(members) - max_members)}
    return result, sorted(refs, key=lambda r: (PRIORITY[r.kind], r.name, r.kind, r.line, r.member))


class Resolver:
    def __init__(self, store: SourceStore):
        self.store = store

    def resolve(self, source: Located, name: str, allow_parse: bool,
                search_inherited: bool = True) -> Located | Issue:
        unit = source.unit
        # Lexical members and compilation-unit declarations precede imported names.
        prefix = unit.package + "." if unit.package else ""
        local_parts = source.fqn[len(prefix):].split(".")
        for count in range(len(local_parts), -1, -1):
            candidate = prefix + ".".join(local_parts[:count] + [name])
            local = unit.find(candidate)
            if local is not None:
                return local
            if count and search_inherited:
                owner = unit.find(prefix + ".".join(local_parts[:count]))
                if owner is not None:
                    inherited = self._inherited(owner, name, allow_parse, set())
                    if inherited is not None:
                        return inherited
        head, separator, tail = name.partition(".")
        if head in unit.imports:
            names = [item + ("." + tail if separator else "") for item in unit.imports[head]]
            if len(set(names)) > 1:
                return Issue("ambiguous_type", "Conflicting explicit imports share this type name.")
            return self._group(names, allow_parse) or Issue(
                "not_in_source_scope", "Explicitly imported type has no located source declaration.")
        same_package = prefix + name
        match = self.store.locate(same_package, allow_parse)
        if match is not None:
            return match
        if "." in name and name != same_package:
            match = self.store.locate(name, allow_parse)
            if match is not None:
                return match
        # java.lang is an implicit on-demand import, not proof that a symbol exists.
        explicit_names = {namespace + "." + name for namespace in unit.wildcards}
        names = sorted(explicit_names | {"java.lang." + name})
        match = self._group(names, allow_parse, explicit_wildcards=explicit_names)
        return match or Issue("not_in_source_scope",
                              "No unique source declaration located; may be external, inherited, or outside the source layout.")

    def _inherited(self, source: Located, name: str, allow_parse: bool,
                   visited: set[str]) -> Located | Issue | None:
        if source.fqn in visited:
            return Issue("unresolved_inheritance", "Cyclic source inheritance prevents member-type resolution.")
        visited = visited | {source.fqn}
        parents = []
        for child in source.node.named_children:
            if child.type in {"superclass", "super_interfaces", "extends_interfaces"}:
                parents.extend(ref for ref, argument in type_references(child) if not argument)
        found = {}
        uncertain = False
        for parent_name in sorted(set(parents)):
            parent = self.resolve(source, parent_name, allow_parse, search_inherited=False)
            if isinstance(parent, Issue):
                uncertain = True
                continue
            member = parent.unit.find(parent.fqn + "." + name)
            if member is not None:
                visibility = modifiers(member.node)
                if "private" in visibility or (
                    parent.unit.package != source.unit.package
                    and not ({"public", "protected"} & set(visibility))
                    and parent.node.type not in {"interface_declaration", "annotation_type_declaration"}
                ):
                    uncertain = True
                else:
                    found[member.fqn] = member
                continue
            inherited = self._inherited(parent, name, allow_parse, visited)
            if isinstance(inherited, Located):
                found[inherited.fqn] = inherited
            elif isinstance(inherited, Issue):
                uncertain = True
        if len(found) > 1:
            return Issue("ambiguous_type", "Multiple inherited member types match this reference.")
        if uncertain:
            return Issue("unresolved_inheritance", "An ancestor or member visibility could not be verified; inherited type shadowing cannot be excluded.")
        return next(iter(found.values()), None)

    def _group(self, names: list[str], allow_parse: bool,
               explicit_wildcards: set[str] | None = None) -> Located | Issue | None:
        found = {}
        issues = []
        missing_explicit = 0
        for name in sorted(set(names)):
            match = self.store.locate(name, allow_parse)
            if isinstance(match, Located):
                found[match.fqn] = match
            elif isinstance(match, Issue):
                issues.append(match)
            elif explicit_wildcards and name in explicit_wildcards:
                missing_explicit += 1
        if len(found) > 1:
            return Issue("ambiguous_type", "Multiple imported source types match this reference.")
        if issues:
            return issues[0]
        if found and explicit_wildcards and len(explicit_wildcards) > 1 and missing_explicit:
            return Issue("unverified_wildcard", "Another wildcard namespace has no matching source; external candidates cannot be excluded.")
        return next(iter(found.values()), None)


def extract_graph(options: argparse.Namespace) -> dict:
    store = SourceStore(options)
    root = store.locate(options.entry)
    if isinstance(root, Issue):
        raise InputError(f"entry {options.entry}: {root.code}: {root.message}" + (f" ({root.path})" if root.path else ""))
    if root is None:
        raise InputError(f"entry {options.entry} was not found; check --project, --source-root and package/file layout")
    resolver = Resolver(store)
    queue = deque([root])
    selected = {root.fqn: root}
    classes = []
    edges: dict[tuple, dict] = {}
    diagnostics = Diagnostics()
    reasons = set()
    while queue:
        source = queue.popleft()
        metadata, references = extract_type(source, options.max_members)
        classes.append(metadata)
        for ref in references:
            target = resolver.resolve(source, ref.name, len(selected) < options.max_classes,
                                      search_inherited=ref.kind not in {"extends", "implements"})
            if isinstance(target, Issue):
                diagnostics.add(target, source=source.fqn, reference=ref.name,
                                relation=ref.kind, member=ref.member, line=ref.line)
                if target.code in {"max_classes", "max_files", "max_file_bytes"}:
                    reasons.add(target.code)
                continue
            if target.fqn not in selected:
                if len(selected) >= options.max_classes:
                    reasons.add("max_classes")
                    diagnostics.add(Issue("max_classes", "Located type was not expanded because the class budget was reached."),
                                    source=source.fqn, reference=ref.name, relation=ref.kind,
                                    member=ref.member, line=ref.line)
                    continue
                selected[target.fqn] = target
                queue.append(target)
            key = (source.fqn, target.fqn, ref.kind)
            if key not in edges:
                edges[key] = {"source": source.fqn, "target": target.fqn, "kind": ref.kind,
                              "evidence": {"file": source.unit.relative_path, "line": ref.line,
                                           "member": ref.member, "type_expression": ref.expression},
                              "occurrences": 1}
            else:
                edges[key]["occurrences"] += 1
    limits = {name: getattr(options, name) for name in (
        "max_classes", "max_files", "max_file_bytes", "max_members", "max_output_bytes")}
    member_omissions = sum(c["members_omitted"] for c in classes)
    count = sum(diagnostics.counts.values())
    return {
        "schema_version": 1, "entry": options.entry,
        "classes": classes, "relations": [edges[k] for k in sorted(edges)],
        "scope": {"source_roots": [p.relative_to(store.project).as_posix() for p in store.roots],
                  "direction": "outgoing", "limits": limits, "partial": bool(count or reasons),
                  "truncated": bool(reasons), "truncation_reasons": sorted(reasons),
                  "summary_truncated": bool(member_omissions or count > len(diagnostics.samples)),
                  "summary_omissions": {"members": member_omissions, "diagnostic_samples": count - len(diagnostics.samples),
                                        "relations": 0, "classes": 0}},
        "diagnostics": {"counts": dict(sorted(diagnostics.counts.items())), "samples": diagnostics.samples},
        "stats": {"source_files_discovered": sum(map(len, store.paths.values())),
                  "parsed_files": store.parsed_files, "source_bytes_read": store.bytes_read,
                  "classes_selected": len(classes), "classes_emitted": len(classes),
                  "relations_discovered": len(edges), "relations_emitted": len(edges)},
    }


def encode(document: dict) -> bytes:
    return (json.dumps(document, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")


def bounded_output(document: dict, limit: int) -> bytes:
    """Remove whole optional records, always retaining entry and valid edge endpoints."""
    scope = document["scope"]
    omissions = scope["summary_omissions"]
    while True:
        payload = encode(document)
        if len(payload) <= limit:
            return payload
        scope["summary_truncated"] = True
        if "max_output_bytes" not in scope["truncation_reasons"]:
            scope["truncation_reasons"].append("max_output_bytes")
            scope["truncation_reasons"].sort()
        scope["truncated"] = True
        if document["diagnostics"]["samples"]:
            document["diagnostics"]["samples"].pop()
            omissions["diagnostic_samples"] += 1
            continue
        candidates = [c for c in document["classes"] if c["members"]]
        if candidates:
            candidate = max(candidates, key=lambda c: len(encode(c["members"])))
            candidate["members"].pop()
            candidate["members_omitted"] += 1
            omissions["members"] += 1
            continue
        if document["relations"]:
            document["relations"].pop()
            omissions["relations"] += 1
            document["stats"]["relations_emitted"] -= 1
            scope["partial"] = True
            continue
        if len(document["classes"]) > 1:
            document["classes"].pop()
            omissions["classes"] += 1
            document["stats"]["classes_emitted"] -= 1
            scope["partial"] = True
            continue
        raise InputError("--max-output-bytes cannot fit the minimum valid entry metadata; increase it")


def positive(value: str) -> int:
    try:
        number = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("must be a positive integer") from error
    if number <= 0:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return number


def arguments(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True, type=Path, help="Project directory; relative to caller cwd")
    parser.add_argument("--entry", required=True, help="Fully qualified source type, e.g. com.example.OrderService")
    parser.add_argument("--source-root", action="append", default=[], help="Repeatable source directory; relative to --project")
    parser.add_argument("--max-classes", type=positive, default=30, help="Selected type limit including entry (default: 30)")
    parser.add_argument("--max-files", type=positive, help="Actual parser-call limit (default: --max-classes)")
    parser.add_argument("--max-file-bytes", type=positive, default=1048576, help="Maximum source file bytes (default: 1048576)")
    parser.add_argument("--max-members", type=positive, default=20, help="Member summaries per class (default: 20)")
    parser.add_argument("--max-output-bytes", type=positive, default=65536, help="UTF-8 JSON byte limit including newline (default: 65536)")
    options = parser.parse_args(argv)
    options.project = options.project.resolve()
    if not options.project.is_dir():
        parser.error("--project must be an existing directory")
    if not all(part.replace("$", "_").isidentifier() for part in options.entry.split(".")):
        parser.error("--entry must be a dot-separated Java source type name")
    options.max_files = options.max_files or options.max_classes
    return options


def main(argv: list[str] | None = None) -> int:
    try:
        options = arguments(argv)
        result = bounded_output(extract_graph(options), options.max_output_bytes)
        sys.stdout.buffer.write(result)
        return 0
    except InputError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    except (OSError, ImportError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
