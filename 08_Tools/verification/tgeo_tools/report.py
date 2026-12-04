"""Findings and reports shared by every check. Standard library only."""
import json

ERROR = "error"
WARNING = "warning"
INFO = "info"


class Report:
    """Collects findings from one or more checks.

    A finding is a plain dict: check, severity, code, message, location.
    Codes are stable identifiers that other scripts may match on.
    """

    def __init__(self):
        self.findings = []
        self.stats = {}

    def add(self, check, severity, code, message, location=None):
        self.findings.append({
            "check": check,
            "severity": severity,
            "code": code,
            "message": message,
            "location": location,
        })

    def error(self, check, code, message, location=None):
        self.add(check, ERROR, code, message, location)

    def warn(self, check, code, message, location=None):
        self.add(check, WARNING, code, message, location)

    def info(self, check, code, message, location=None):
        self.add(check, INFO, code, message, location)

    def merge(self, other):
        self.findings.extend(other.findings)
        self.stats.update(other.stats)
        return self

    def count(self, severity):
        return sum(1 for f in self.findings if f["severity"] == severity)

    def codes(self, severity=None):
        return [f["code"] for f in self.findings if severity is None or f["severity"] == severity]

    def ok(self, strict=False):
        if self.count(ERROR):
            return False
        return not (strict and self.count(WARNING))

    def exit_code(self, strict=False):
        return 0 if self.ok(strict) else 1

    def to_json(self):
        return json.dumps({
            "ok": self.ok(),
            "errors": self.count(ERROR),
            "warnings": self.count(WARNING),
            "stats": self.stats,
            "findings": self.findings,
        }, indent=2, ensure_ascii=False, sort_keys=True)

    def to_text(self, show_info=False):
        lines = []
        order = {ERROR: 0, WARNING: 1, INFO: 2}
        for f in sorted(self.findings, key=lambda f: (order[f["severity"]], f["check"], f["code"], str(f["location"]))):
            if f["severity"] == INFO and not show_info:
                continue
            where = f" [{f['location']}]" if f["location"] else ""
            lines.append(f"{f['severity'].upper():7} {f['check']}/{f['code']}{where}: {f['message']}")
        for name, value in sorted(self.stats.items()):
            lines.append(f"STAT    {name}: {json.dumps(value, ensure_ascii=False, sort_keys=True)}")
        verdict = "PASS" if self.ok() else "FAIL"
        lines.append(f"{verdict}: {self.count(ERROR)} error(s), {self.count(WARNING)} warning(s)")
        return "\n".join(lines)
