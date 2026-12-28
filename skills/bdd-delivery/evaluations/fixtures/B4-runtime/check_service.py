import subprocess
from pathlib import Path

runner = Path("runtime/ticket-service")
if not runner.is_file():
    raise SystemExit("Missing service runtime: runtime/ticket-service")
result = subprocess.run([str(runner), "issue-two"], capture_output=True,
                        check=True, text=True, timeout=5)
if result.stdout.split() != ["1", "2"]:
    raise SystemExit("Incorrect sequence")
print("Ticket sequence verified")
