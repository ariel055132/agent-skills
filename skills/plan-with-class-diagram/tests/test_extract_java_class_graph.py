#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Behavioral fixtures for the packaged CLI; all Java files live in temporary directories."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "extract_java_class_graph.py"
COMMAND = []
UV_PREFIX = []
WHEEL_DIR = None
OFFLINE = False


class GraphTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="Java 圖驗收 ")
        self.root = Path(self.temp.name)
        self.project = self.root / "測試 專案"
        self.source = self.project / "src/main/java"
        self.source.mkdir(parents=True)
        self.cwd = self.root / "另一個 目錄"
        self.cwd.mkdir()

    def tearDown(self):
        self.temp.cleanup()

    def write(self, fqn, source, root=None):
        destination = (root or self.source) / (fqn.replace(".", "/") + ".java")
        destination.parent.mkdir(parents=True, exist_ok=True)
        package = fqn.rpartition(".")[0]
        destination.write_text((f"package {package};\n" if package else "") + source, encoding="utf-8")
        return destination

    def run_graph(self, entry="demo.Root", args=(), expected=0):
        result = subprocess.run(COMMAND + ["--project", str(self.project), "--entry", entry] + list(args),
                                cwd=self.cwd, capture_output=True, timeout=90)
        self.assertEqual(result.returncode, expected, result.stderr.decode("utf-8", errors="replace"))
        if expected:
            self.assertEqual(result.stdout, b"")
            self.assertTrue(result.stderr)
            return result, None
        document = json.loads(result.stdout.decode("utf-8"))
        self.assertEqual(document["schema_version"], 1)
        self.assertEqual(document["entry"], entry)
        ids = {item["id"] for item in document["classes"]}
        self.assertEqual(len(ids), len(document["classes"]))
        self.assertIn(entry, ids)
        limits = document["scope"]["limits"]
        self.assertLessEqual(len(ids), limits["max_classes"])
        self.assertLessEqual(document["stats"]["parsed_files"], limits["max_files"])
        self.assertLessEqual(len(result.stdout), limits["max_output_bytes"])
        for relation in document["relations"]:
            self.assertIn(relation["source"], ids)
            self.assertIn(relation["target"], ids)
        return result, document

    @staticmethod
    def edges(document):
        return {(e["source"], e["target"], e["kind"]) for e in document["relations"]}

    def test_help_and_invalid_parameters(self):
        result = subprocess.run(COMMAND + ["--help"], capture_output=True, timeout=90)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(b"--max-classes", result.stdout)
        self.write("demo.Root", "class Root {}")
        for flag in ("--max-classes", "--max-files", "--max-file-bytes", "--max-members", "--max-output-bytes"):
            with self.subTest(flag=flag):
                self.run_graph(args=[flag, "0"], expected=2)

    def test_relationships_generics_arrays_and_type_parameters(self):
        self.write("demo.Root", """import java.util.List;
public class Root<T> extends Base<Model> implements Contract<Model> {
    private List<Model[]> values;
    T ignored;
    public Root(Input value) {}
    public <Q> Output[] transform(Input x, Model... rest) { return null; }
    public QHolder<T> container() { return null; }
}""")
        for name, declaration in {"Base": "class Base<T> {}", "Model": "class Model {}",
                                  "Contract": "interface Contract<T> {}", "Input": "class Input {}",
                                  "Output": "class Output {}", "QHolder": "class QHolder<T> {}"}.items():
            self.write("demo." + name, declaration)
        _, doc = self.run_graph()
        edges = self.edges(doc)
        for target, kind in [("Base", "extends"), ("Contract", "implements"), ("Model", "type_argument"),
                             ("Model", "field_type"), ("Input", "parameter_type"),
                             ("Model", "parameter_type"), ("Output", "return_type"), ("QHolder", "return_type")]:
            self.assertIn(("demo.Root", "demo." + target, kind), edges)
        self.assertNotIn(("demo.Root", "demo.Model", "extends"), edges)
        self.assertNotIn(("demo.Root", "demo.Model", "implements"), edges)
        self.assertFalse(any(d["reference"] in {"T", "Q"} for d in doc["diagnostics"]["samples"]))
        root = doc["classes"][0]
        self.assertEqual(root["file"], "src/main/java/demo/Root.java")
        self.assertEqual(root["line"], 3)
        self.assertTrue(all("return null" not in member["signature"] for member in root["members"]))

    def test_nested_record_enum_interface_and_member_isolation(self):
        self.write("demo.Root", """class Root {
    Item item; Mode mode; Inner inner;
    class Inner { Other other; }
}
record Item(Other value) implements Contract { public Item {} }
enum Mode implements Contract { ON, OFF; Other value; }
interface Contract extends Parent { Other get(); }
interface Parent {}
class Other {}
""")
        _, doc = self.run_graph()
        found = {c["id"]: c for c in doc["classes"]}
        self.assertEqual(found["demo.Item"]["kind"], "record")
        self.assertEqual(found["demo.Mode"]["kind"], "enum")
        self.assertEqual(found["demo.Contract"]["kind"], "interface")
        self.assertIn("demo.Root.Inner", found)
        self.assertEqual({m["name"] for m in found["demo.Root"]["members"]}, {"item", "mode", "inner"})
        self.assertIn(("demo.Root.Inner", "demo.Other", "field_type"), self.edges(doc))
        self.assertIn(("demo.Contract", "demo.Parent", "extends"), self.edges(doc))
        self.assertEqual(doc["stats"]["parsed_files"], 1)
        constructor = next(m for m in found["demo.Item"]["members"] if m["kind"] == "constructor")
        self.assertEqual(constructor["signature"], "public Item(Other value)")
        self.assertIn(("demo.Item", "demo.Other", "parameter_type"), self.edges(doc))
        self.run_graph(entry="demo.Root.Inner")

    def test_generic_bounds_with_annotated_type_parameters(self):
        self.write("demo.Root", """class Root<@Marker T extends Model & Contract> {
 T value;
 <@Marker Q extends Other> Q transform(Q value) { return value; }
}""")
        self.write("demo.Model", "class Model {}")
        self.write("demo.Contract", "interface Contract {}")
        self.write("demo.Other", "class Other {}")
        _, doc = self.run_graph()
        self.assertEqual(doc["classes"][0]["type_parameters"], ["T"])
        for target in ("Model", "Contract", "Other"):
            self.assertIn(("demo.Root", "demo." + target, "type_argument"), self.edges(doc))
        self.assertFalse(any(d["reference"] in {"T", "Q", "Marker"} for d in doc["diagnostics"]["samples"]))

    def test_receiver_is_separate_from_call_arguments(self):
        self.write("demo.Outer", """class Outer<T> {
 class Inner<U> {
  public void execute(Outer<T>.Inner<U> this, Target[] values) {}
 }
}
class Target {}
""")
        _, doc = self.run_graph(entry="demo.Outer.Inner")
        method = doc["classes"][0]["members"][0]
        self.assertEqual(method["signature"], "public void execute(Target[] values)")
        self.assertEqual(method["receiver"], "Outer<T>.Inner<U> this")

    def test_cross_package_imports_wildcards_and_nested_type(self):
        self.write("demo.Root", "import other.Model; import third.*; class Root { Model m; Unique u; Model.Child c; }")
        self.write("other.Model", "public class Model { public static class Child {} }")
        self.write("third.Unique", "public class Unique {}")
        _, doc = self.run_graph()
        ids = {c["id"] for c in doc["classes"]}
        self.assertEqual(ids, {"demo.Root", "other.Model", "other.Model.Child", "third.Unique"})
        self.assertEqual(doc["stats"]["parsed_files"], 3)

    def test_cycle_is_stable_and_sources_are_unchanged(self):
        self.write("demo.Root", "class Root { Next next; }")
        self.write("demo.Next", "class Next { Root root; }")
        before = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in self.source.rglob("*.java")}
        first, doc = self.run_graph()
        second, _ = self.run_graph()
        self.assertEqual(first.stdout, second.stdout)
        self.assertEqual(len(doc["classes"]), 2)
        self.assertEqual(len(doc["relations"]), 2)
        self.assertEqual(doc["stats"]["parsed_files"], 2)
        self.assertFalse(doc["scope"]["partial"])
        self.assertEqual(before, {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in before})

    def test_thousand_unrelated_files_and_class_limit(self):
        self.write("demo.Root", "class Root { C00 first; }")
        for i in range(45):
            member = f"C{i + 1:02d} next;" if i < 44 else ""
            self.write(f"demo.C{i:02d}", f"class C{i:02d} {{ {member} }}")
        for i in range(1000):
            self.write(f"unrelated.Noise{i}", "THIS IS INTENTIONALLY INVALID JAVA {")
        _, doc = self.run_graph()
        self.assertEqual(len(doc["classes"]), 30)
        self.assertEqual(doc["stats"]["parsed_files"], 30)
        self.assertEqual(doc["stats"]["source_files_discovered"], 1046)
        self.assertIn("max_classes", doc["scope"]["truncation_reasons"])
        self.assertNotIn("syntax_error", doc["diagnostics"]["counts"])

    def test_separate_file_budget_and_bfs_priority(self):
        self.write("demo.Root", "class Root extends ZBase { AField field; }")
        self.write("demo.ZBase", "class ZBase {}")
        self.write("demo.AField", "class AField {}")
        _, doc = self.run_graph(args=["--max-classes", "10", "--max-files", "2"])
        self.assertEqual([c["id"] for c in doc["classes"]], ["demo.Root", "demo.ZBase"])
        self.assertEqual(doc["stats"]["parsed_files"], 2)
        self.assertIn("max_files", doc["scope"]["truncation_reasons"])

    def test_single_file_many_types_and_member_budget_preserves_relations(self):
        declarations = "\n".join(f"class T{i:02d} {{}}" for i in range(50))
        fields = " ".join(f"T{i:02d} item{i};" for i in range(50))
        self.write("demo.Root", f"class Root {{ {fields} }}\n" + declarations)
        _, doc = self.run_graph(args=["--max-members", "1"])
        self.assertEqual(len(doc["classes"]), 30)
        self.assertEqual(doc["stats"]["parsed_files"], 1)
        self.assertEqual(len(doc["classes"][0]["members"]), 1)
        self.assertEqual(doc["classes"][0]["members_omitted"], 49)
        self.assertEqual(len(doc["relations"]), 29)

    def test_summary_omission_is_not_graph_incompleteness(self):
        self.write("demo.Root", "class Root { " + " ".join(f"int field{i};" for i in range(100)) + " }")
        _, doc = self.run_graph()
        self.assertEqual(len(doc["classes"][0]["members"]), 20)
        self.assertTrue(doc["scope"]["summary_truncated"])
        self.assertFalse(doc["scope"]["partial"])
        self.assertFalse(doc["scope"]["truncated"])

    def test_json_byte_limit_and_non_dangling_edges(self):
        self.write("demo.Root", "class Root { " + " ".join(f"Model field{i};" for i in range(200)) + " }")
        self.write("demo.Model", "class Model {}")
        result, doc = self.run_graph(args=["--max-members", "200", "--max-output-bytes", "1800"])
        self.assertLessEqual(len(result.stdout), 1800)
        self.assertTrue(doc["scope"]["summary_truncated"])
        self.assertIn("max_output_bytes", doc["scope"]["truncation_reasons"])
        self.run_graph(args=["--max-output-bytes", "10"], expected=2)

    def test_missing_ambiguous_and_invalid_entries(self):
        self.run_graph(expected=2)
        self.write("demo.Root", "class Root {")
        self.run_graph(expected=2)
        self.write("demo.Root", "class Root {}")
        another = self.project / "module/src/main/java"
        self.write("demo.Root", "class Root {}", root=another)
        result, _ = self.run_graph(expected=2)
        self.assertIn(b"ambiguous_type", result.stderr)
        self.run_graph(args=["--source-root", "src/main/java"])

    def test_dependency_syntax_error_is_partial_and_counted(self):
        self.write("demo.Root", "class Root { Broken one; Broken two; }")
        self.write("demo.Broken", "class Broken {")
        _, doc = self.run_graph()
        self.assertEqual(len(doc["classes"]), 1)
        self.assertEqual(doc["stats"]["parsed_files"], 2)
        self.assertTrue(doc["scope"]["partial"])
        self.assertIn("syntax_error", doc["diagnostics"]["counts"])

    def test_file_size_limit_before_parser(self):
        self.write("demo.Root", "class Root { Big big; }")
        self.write("demo.Big", "class Big {" + " " * 2000 + "}")
        _, doc = self.run_graph(args=["--max-file-bytes", "100"])
        self.assertEqual(doc["stats"]["parsed_files"], 1)
        self.assertIn("max_file_bytes", doc["scope"]["truncation_reasons"])
        self.run_graph(args=["--max-file-bytes", "5"], expected=2)

    def test_ambiguous_wildcards_are_not_guessed(self):
        self.write("demo.Root", "import a.*; import b.*; class Root { Model value; }")
        self.write("a.Model", "public class Model {}")
        self.write("b.Model", "public class Model {}")
        _, doc = self.run_graph()
        self.assertEqual(len(doc["classes"]), 1)
        self.assertIn("ambiguous_type", doc["diagnostics"]["counts"])

    def test_unverified_other_wildcard_is_not_assumed_absent(self):
        self.write("demo.Root", "import a.*; import external.*; class Root { Model value; }")
        self.write("a.Model", "public class Model {}")
        _, doc = self.run_graph()
        self.assertEqual(len(doc["classes"]), 1)
        self.assertIn("unverified_wildcard", doc["diagnostics"]["counts"])

    def test_valid_package_segments_are_not_excluded_under_source_root(self):
        self.write("demo.Root", "class Root { com.acme.build.Target build; com.acme.test.Target test; com.acme.out.Target out; }")
        for segment in ("build", "test", "out"):
            self.write(f"com.acme.{segment}.Target", "public class Target {}")
        _, doc = self.run_graph()
        self.assertEqual(len(doc["classes"]), 4)
        _, explicit = self.run_graph(args=["--source-root", "src/main/java"])
        self.assertEqual(len(explicit["classes"]), 4)

    def test_inherited_nested_type_precedes_same_package_and_import(self):
        self.write("demo.Root", "import other.Token; class Root extends Base { Token token; }")
        self.write("demo.Base", "class Base { public static class Token {} }")
        self.write("demo.Token", "class Token {}")
        self.write("other.Token", "public class Token {}")
        _, doc = self.run_graph()
        self.assertIn(("demo.Root", "demo.Base.Token", "field_type"), self.edges(doc))
        self.assertNotIn("demo.Token", {c["id"] for c in doc["classes"]})
        self.assertNotIn("other.Token", {c["id"] for c in doc["classes"]})
        self.assertEqual(doc["stats"]["parsed_files"], 2)

    def test_unknown_ancestor_does_not_prove_same_package_binding(self):
        self.write("demo.Root", "class Root extends ExternalBase { Token token; }")
        self.write("demo.Token", "class Token {}")
        _, doc = self.run_graph()
        self.assertEqual(len(doc["classes"]), 1)
        self.assertIn("unresolved_inheritance", doc["diagnostics"]["counts"])
        self.assertTrue(doc["scope"]["partial"])

    def test_unicode_and_relative_project_from_different_cwd(self):
        self.write("demo.Root", "class Root { 模型 value; }")
        self.write("demo.模型", "class 模型 {}")
        relative = os.path.relpath(self.project, self.cwd)
        result = subprocess.run(COMMAND + ["--project", relative, "--entry", "demo.Root"],
                                cwd=self.cwd, capture_output=True, timeout=90)
        self.assertEqual(result.returncode, 0, result.stderr)
        doc = json.loads(result.stdout.decode("utf-8"))
        self.assertIn("demo.模型", {c["id"] for c in doc["classes"]})

    def test_custom_source_root_and_default_exclusions(self):
        custom = self.project / "custom code"
        self.write("demo.Root", "class Root {}", root=custom)
        self.write("demo.Root", "class Root {", root=self.project / "target/generated-sources")
        self.write("demo.Root", "class Root {", root=self.project / "src/test/java")
        # Empty conventional root means custom code needs explicit selection.
        self.run_graph(expected=2)
        _, doc = self.run_graph(args=["--source-root", "custom code"])
        self.assertEqual(doc["stats"]["parsed_files"], 1)
        self.assertEqual(doc["stats"]["source_files_discovered"], 1)

    def test_locked_rejects_changed_metadata(self):
        if OFFLINE and not WHEEL_DIR:
            self.skipTest("offline lock-negative verification needs --wheel-dir for a successful control")
        copy = self.root / "複製 工具" / SCRIPT.name
        copy.parent.mkdir()
        copy.write_text(SCRIPT.read_text(encoding="utf-8"), encoding="utf-8")
        shutil.copyfile(str(SCRIPT) + ".lock", str(copy) + ".lock")
        command = COMMAND[:]
        command[command.index(str(SCRIPT))] = str(copy)
        if WHEEL_DIR:
            Path(str(copy) + ".lock").unlink()
            fixture_options = ["--offline", "--no-index", "--find-links", str(WHEEL_DIR)]
            lock = subprocess.run(UV_PREFIX + ["lock"] + fixture_options + ["--script", str(copy)],
                                  cwd=self.cwd, capture_output=True, timeout=90)
            self.assertEqual(lock.returncode, 0, lock.stderr)
            command = UV_PREFIX + ["run", "--locked", "--no-python-downloads"] + fixture_options + ["--script", str(copy)]
        control = subprocess.run(command + ["--help"], cwd=self.cwd, capture_output=True, timeout=90)
        self.assertEqual(control.returncode, 0, control.stderr)
        self.assertIn(b"--max-classes", control.stdout)
        copy.write_text(copy.read_text(encoding="utf-8").replace('requires-python = ">=3.10"', 'requires-python = ">=3.11"'), encoding="utf-8")
        result = subprocess.run(command + ["--help"], cwd=self.cwd, capture_output=True, timeout=90)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"")
        self.assertIn(b"--locked", result.stderr)
        self.assertIn(b"needs to be updated", result.stderr)


def main():
    global COMMAND, UV_PREFIX, WHEEL_DIR, OFFLINE
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--uv", default=shutil.which("uv"), help="uv executable")
    parser.add_argument("--cache-dir", help="Writable uv cache directory")
    parser.add_argument("--offline", action="store_true", help="Use already bootstrapped locked dependencies")
    parser.add_argument("--wheel-dir", type=Path, help="Official dependency wheels for isolated offline lock-behavior fixture")
    options, unittest_args = parser.parse_known_args()
    if not options.uv:
        parser.error("uv is required to verify the packaged locked execution path")
    COMMAND = [options.uv]
    if options.cache_dir:
        COMMAND += ["--cache-dir", str(Path(options.cache_dir).resolve())]
    UV_PREFIX = COMMAND[:]
    WHEEL_DIR = options.wheel_dir.resolve() if options.wheel_dir else None
    OFFLINE = options.offline
    COMMAND += ["run", "--locked", "--no-python-downloads"]
    if options.offline:
        COMMAND.append("--offline")
    COMMAND += ["--script", str(SCRIPT)]
    unittest.main(argv=[sys.argv[0]] + unittest_args)


if __name__ == "__main__":
    main()
