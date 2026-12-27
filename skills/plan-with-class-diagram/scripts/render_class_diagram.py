# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""將 Mermaid 類別圖產生成 PNG，並檢查語法與變動標記。"""

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

MERMAID_VERSION = "11.17.2"
MERMAID_SHA256 = "581ed7d74bd9048d0e3a91363927d72ef22942d7722546b27f7cc29e35390eb8"
MERMAID_URL = f"https://cdn.jsdelivr.net/npm/mermaid@{MERMAID_VERSION}/dist/mermaid.min.js"

MARKS = {"🆕": "added", "✏": "changed", "❌": "removed"}
SYMBOLS = {"added": "🆕", "changed": "✏️", "removed": "❌"}
MARGIN = 16
MAX_PIXELS = 16000  # 瀏覽器單邊截圖上限的保守值

EXIT_OK, EXIT_DIAGRAM, EXIT_INPUT, EXIT_ENVIRONMENT = 0, 1, 2, 3

PAGE = """<!doctype html><meta charset="utf-8">
<style>body{margin:%(margin)dpx;background:#fff}svg{display:block}</style>
<div id="out"></div><script id="result" type="application/json"></script>
<script src="%(library)s"></script>
<script>(async () => {
  const result = {};
  try {
    mermaid.initialize({startOnLoad: false, maxTextSize: 1000000, maxEdges: 5000});
    const {svg} = await mermaid.render("diagram", %(source)s);
    document.getElementById("out").innerHTML = svg;
    const root = document.querySelector("#out svg"), box = root.viewBox.baseVal;
    root.style.maxWidth = "none";
    root.setAttribute("width", box.width);
    root.setAttribute("height", box.height);
    result.type = root.getAttribute("aria-roledescription");
    result.width = box.width;
    result.height = box.height;
    result.defaultFill = mermaid.mermaidAPI.getConfig().themeVariables.mainBkg;
    const text = (node, name) => [...node.querySelectorAll("." + name + " .label")].map(e => e.textContent.trim());
    result.classes = [...root.querySelectorAll('g.node[id*="classId-"]')].map(node => ({
      id: node.id.replace(/^.*?classId-/, "").replace(/-\\d+$/, ""),
      title: text(node, "label-group").join(" "),
      members: [...text(node, "members-group"), ...text(node, "methods-group")],
      styles: [...node.classList],
      fill: (node.querySelector("path, rect") || node).getAttribute("fill"),
    }));
  } catch (error) { result.error = String(error && error.message || error); }
  document.getElementById("result").textContent = JSON.stringify(result).replace(/</g, "\\\\u003c");
})()</script>
"""


class EnvironmentProblem(Exception):
    """目前環境無法產生圖片。"""


def find_browser(requested):
    if requested:
        path = shutil.which(requested) or (requested if Path(requested).is_file() else None)
        if not path:
            raise EnvironmentProblem(f"找不到指定的瀏覽器：{requested}")
        return path
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge", "chrome", "msedge"):
        if shutil.which(name):
            return shutil.which(name)
    apps = ("Google Chrome", "Microsoft Edge", "Chromium")
    candidates = [base / f"{app}.app/Contents/MacOS/{app}" for base in (Path("/Applications"), Path.home() / "Applications") for app in apps]
    for variable in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        if os.environ.get(variable):
            base = Path(os.environ[variable])
            candidates += [base / "Google/Chrome/Application/chrome.exe", base / "Microsoft/Edge/Application/msedge.exe"]
    for path in candidates:
        if path.is_file():
            return str(path)
    raise EnvironmentProblem("找不到 Chrome、Edge 或 Chromium；安裝其中一種，或用 --browser 指定執行檔")


def load_library(cache_dir):
    """回傳已核對雜湊的 Mermaid 函式庫；快取沒有才下載。"""
    path = cache_dir / f"mermaid-{MERMAID_VERSION}.min.js"
    try:
        if path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == MERMAID_SHA256:
            return path
        with urllib.request.urlopen(MERMAID_URL, timeout=60) as response:
            data = response.read()
        if hashlib.sha256(data).hexdigest() != MERMAID_SHA256:
            raise EnvironmentProblem("下載的 Mermaid 與預期的雜湊不符，沒有使用")
        cache_dir.mkdir(parents=True, exist_ok=True)
        partial = path.with_suffix(f".{os.getpid()}.part")
        partial.write_bytes(data)
        partial.replace(path)
    except OSError as error:
        raise EnvironmentProblem(f"無法取得 Mermaid {MERMAID_VERSION}：{error}；可用 --cache-dir 指定可寫或已有檔案的快取目錄") from error
    return path


def run_browser(browser, profile, page, *options):
    command = [browser, "--headless=new", "--disable-gpu", "--no-first-run", "--hide-scrollbars",
               f"--user-data-dir={profile}", "--virtual-time-budget=20000", *options, page.as_uri()]
    try:
        done = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=90)
    except subprocess.TimeoutExpired as error:
        raise EnvironmentProblem("瀏覽器超過 90 秒沒有完成") from error
    except OSError as error:
        raise EnvironmentProblem(f"無法啟動瀏覽器：{error}") from error
    if done.returncode:
        detail = done.stderr.decode("utf-8", "replace").strip().splitlines()[-1:]
        raise EnvironmentProblem(f"瀏覽器結束碼 {done.returncode}：{' '.join(detail)}")
    return done.stdout.decode("utf-8", "replace")


def status_of(text):
    return next((status for mark, status in MARKS.items() if mark in text), None)


def find_problems(classes, default_fill, source):
    """檢查符號、底色與成員標記是否一致。"""
    problems = []
    for item in classes:
        name, titled = item["id"], status_of(item["title"])
        styled = next((style for style in item["styles"] if style in SYMBOLS), None)
        if titled != styled:
            problems.append(f"{name}：標題符號是 {SYMBOLS.get(titled, '無')}，樣式是 {styled or '無'}，兩者要一致")
        elif styled and (item["fill"] or "").lower() == (default_fill or "").lower():
            problems.append(f"{name}：樣式 {styled} 沒有生效；定義 classDef {styled}，並放在所有類別宣告之後")
        marked = any(status_of(member) for member in item["members"])
        noted = re.search(rf"^\s*note\s+for\s+`?{re.escape(name)}`?\s", source, re.M)
        if titled == "changed" and not marked and not noted:
            problems.append(f"{name}：標為修改，但沒有成員符號也沒有說明，看不出改了什麼")
        if titled is None and marked:
            problems.append(f"{name}：成員有變動符號，但類別沒有標為修改")
    return problems


def render(source, output, browser, library, scale):
    work = Path(tempfile.mkdtemp(prefix="class-diagram-"))
    try:
        page = work / "page.html"
        page.write_text(PAGE % {"margin": MARGIN, "library": library.as_uri(),
                                "source": json.dumps(source).replace("<", "\\u003c")}, encoding="utf-8")
        dom = run_browser(browser, work / "profile", page, "--dump-dom")
        found = re.search(r'<script id="result" type="application/json">(.+?)</script>', dom, re.S)
        if not found:
            raise EnvironmentProblem("瀏覽器沒有完成產圖")
        result = json.loads(found.group(1))
        if "error" in result:
            return None, [f"語法錯誤：{result['error']}"]
        if result["type"] != "classDiagram":
            return None, [f"不是類別圖：{result['type']}"]
        problems = find_problems(result["classes"], result["defaultFill"], source)
        if problems:
            return result, problems
        width, height = (math.ceil(result[side]) + 2 * MARGIN for side in ("width", "height"))
        scale = min(scale, MAX_PIXELS / max(width, height))
        image = work / "image.png"
        run_browser(browser, work / "profile", page, f"--window-size={width},{height}",
                    f"--force-device-scale-factor={scale:.3f}", f"--screenshot={image}")
        if not image.is_file():
            raise EnvironmentProblem("瀏覽器沒有產生圖片")
        partial = output.with_name(f".{output.name}.part")
        shutil.copyfile(image, partial)
        partial.replace(output)
        return result, []
    finally:
        shutil.rmtree(work, ignore_errors=True)  # 瀏覽器可能仍在釋放設定檔


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog="結束碼：0 已產生圖片；1 圖稿有語法或標記問題；2 輸入或輸出路徑錯誤；3 目前環境無法產圖")
    parser.add_argument("--input", required=True, type=Path, help="類別圖 .mmd 檔")
    parser.add_argument("--output", type=Path, help="PNG 位置，預設與 .mmd 同名同資料夾；已存在時覆蓋")
    parser.add_argument("--browser", help="Chrome、Edge 或 Chromium 執行檔，預設自動尋找")
    parser.add_argument("--cache-dir", type=Path, help="Mermaid 函式庫的快取目錄，預設為使用者快取目錄")
    parser.add_argument("--scale", type=float, default=2, help="解析度倍率，預設 2；圖太大時自動降低")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    source_path = args.input.resolve()
    output = (args.output or args.input.with_suffix(".png")).resolve()
    if args.scale <= 0:
        parser.error("--scale 必須大於 0")
    if output == source_path or not output.parent.is_dir():
        parser.error(f"輸出位置不可用：{output}")
    try:
        source = source_path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as error:
        parser.error(f"無法讀取 {source_path}：{error}")

    cache_dir = args.cache_dir or Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "plan-with-class-diagram"
    try:
        result, problems = render(source, output, find_browser(args.browser), load_library(cache_dir.resolve()), args.scale)
    except EnvironmentProblem as error:
        print(f"無法產圖：{error}", file=sys.stderr)
        return EXIT_ENVIRONMENT
    except OSError as error:
        print(f"無法寫入：{error}", file=sys.stderr)
        return EXIT_INPUT

    groups = {name: [] for name in (*SYMBOLS, "unchanged")}
    for item in (result or {}).get("classes", []):
        groups[status_of(item["title"]) or "unchanged"].append(item["id"])
    print(json.dumps({"image": None if problems else str(output), "problems": problems, "classes": groups}, ensure_ascii=False, indent=2))
    return EXIT_DIAGRAM if problems else EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
