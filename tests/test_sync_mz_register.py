"""Testy offline. Operują wyłącznie na rejestrze w katalogu tymczasowym."""
import csv
import hashlib
import html
import io
import json
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from scripts import sync_mz_register as mz


DAY1 = "2026-12-23T11:26:24+00:00"
DAY2 = "2026-12-28T12:59:53+00:00"
HEADER = [
    "Lp.", "Nr w Wykazie", "Tytuł rozporządzenia",
    "Istota rozwiązań, które planuje się zawrzeć w projekcie:",
    "Planowany termin wydania / Publikacja w Dz. U",
    "Przyczyny rezygnacji z prac nad projektem",
]
RCL = {"id": "rcl-42", "title": "Archiwum", "firstSeenAt": DAY1, "custom": True}
BASE = {"meta": {"custom": 9}, "items": [RCL], "extension": ["test"]}


def row(i=1, title="Projekt", withdrawn=""):
    return [str(i), f"MZ {i}", title, "Opis; szczegóły", "I kw.", withdrawn]


def page(rows, header=HEADER, date="15.12.2026"):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, delimiter=";")
    writer.writerow(header)
    writer.writerows(rows)
    payload = json.dumps({"data": "\ufeff" + stream.getvalue(), "description": "Stan na " + date})
    return f"<pre class='hide' id='registerData'>{html.escape(payload)}</pre>"


def response(code=0, status=200, body=b""):
    return subprocess.CompletedProcess(["curl"], code, body, f"http={status:03d} total=2".encode())


class TransportTests(unittest.TestCase):
    def setUp(self):
        self.run = self.enterContext(mock.patch.object(mz.subprocess, "run"))
        self.sleep = self.enterContext(mock.patch.object(mz.time, "sleep"))
        self.err = self.enterContext(redirect_stderr(io.StringIO()))

    def test_partial_timeout_then_success(self):
        self.run.side_effect = [response(28, 200, b"partial"), response(body=b"complete")]
        self.assertEqual(mz.fetch(), "complete")
        first, second = self.run.call_args_list
        self.assertIn("--connect-timeout", first.args[0])
        self.assertIn("--max-time", first.args[0])
        self.assertIn("timeout", first.kwargs)
        self.assertNotIn("--ipv4", first.args[0])
        self.assertIn("--ipv4", second.args[0])
        self.assertIn("curl=28", self.err.getvalue())
        self.sleep.assert_called_once_with(5)

    def test_transient_errors_are_bounded(self):
        for result in (response(28, 0), response(6, 0), response(22, 429),
                       response(22, 503), response(), subprocess.TimeoutExpired("curl", 95)):
            with self.subTest(result=result):
                self.run.reset_mock()
                self.sleep.reset_mock()
                self.run.side_effect = [result] * 3
                with self.assertRaises(RuntimeError):
                    mz.fetch()
                self.assertEqual(self.run.call_count, 3)
                self.assertEqual(self.sleep.call_args_list, [mock.call(5), mock.call(20)])

    def test_permanent_errors_do_not_retry(self):
        for result in (response(22, 404), response(60, 0), response(0, 206, b"partial")):
            with self.subTest(result=result):
                self.run.reset_mock()
                self.run.return_value = result
                with self.assertRaises(RuntimeError):
                    mz.fetch()
                self.run.assert_called_once()

    def test_strict_encoding(self):
        self.run.return_value = response(body=b"\xff")
        with self.assertRaises(UnicodeDecodeError):
            mz.fetch()


class HistoryTests(unittest.TestCase):
    def test_legacy_fingerprint_and_optional_fields(self):
        data = mz.merge(BASE, page([row(), row(2, ""), row(3, withdrawn="tak")]), DAY1)
        self.assertEqual(data["meta"]["sourceAsOf"], "2026-12-15")
        self.assertEqual(data["meta"]["sourceRowCount"], 3)
        self.assertEqual(data["meta"]["projectCount"], 2)
        self.assertEqual(data["meta"]["newSincePreviousCheck"], 1)
        item = data["items"][0]
        self.assertEqual(item["id"], "mz-register-mz-1")
        expected = hashlib.sha256("MZ 1ProjektOpis; szczegółyI kw.".encode()).hexdigest()
        self.assertEqual(item["sourceFingerprint"], expected)
        self.assertEqual(data["items"][-1], RCL)
        self.assertEqual(data["extension"], BASE["extension"])
        self.assertEqual(data["meta"]["custom"], 9)

    def test_repeated_fetch_and_real_change(self):
        first = mz.merge(BASE, page([row()]), DAY1)
        first["items"][0]["extra"] = "pole lokalne"
        same = mz.merge(first, page([row(title="  Projekt ")]), DAY2)
        changed = mz.merge(first, page([row(title="Zmiana")]), DAY2)
        for data in (same, changed):
            item = data["items"][0]
            self.assertFalse(item["isNew"])
            self.assertEqual(item["firstSeenAt"], DAY1)
            self.assertEqual(item["lastSeenAt"], DAY2)
            self.assertEqual(item["extra"], "pole lokalne")
            self.assertEqual(data["meta"]["newSincePreviousCheck"], 0)
        self.assertEqual(same["items"][0]["updatedAt"], DAY1)
        self.assertEqual(same["meta"]["updatedSincePreviousCheck"], 0)
        self.assertEqual(changed["items"][0]["updatedAt"], DAY2)
        self.assertEqual(changed["meta"]["updatedSincePreviousCheck"], 1)

    def test_rollover_withdrawal_and_return(self):
        rows = [row(i) for i in range(1, 81)]
        first = mz.merge(BASE, page(rows), DAY1)
        second = mz.merge(first, page(rows + [row(81)]), DAY2)
        self.assertEqual(second["meta"]["projectCount"], 82)
        self.assertEqual(second["meta"]["visibleAtSourceCount"], 80)
        self.assertEqual(second["items"][0]["id"], "mz-register-mz-81")
        archive = second["items"][80]
        self.assertEqual(archive["id"], "mz-register-mz-1")
        self.assertFalse(archive["isNew"])
        self.assertEqual(archive["lastSeenAt"], DAY1)
        self.assertEqual(archive["shortStatus"], "Zapisany w historii")
        self.assertTrue(archive["archived"])
        self.assertNotIn("archived", first["items"][79])
        third = mz.merge(second, page(rows + [row(81, withdrawn="tak")]), DAY2)
        index = {x["id"]: x for x in third["items"]}
        self.assertEqual(len(index), 82)
        self.assertEqual(index["rcl-42"], RCL)
        self.assertEqual(index[archive["id"]]["firstSeenAt"], DAY1)
        self.assertFalse(index[archive["id"]]["isNew"])
        self.assertNotIn("archived", index[archive["id"]])
        self.assertEqual(index["mz-register-mz-81"]["shortStatus"], "Zapisany w historii")

    def test_missing_id_is_retained_and_unknown_sources_survive(self):
        data = mz.merge(BASE, page([row(), row(2)]), DAY1)
        other = {"id": "legacy-7", "title": "Inny rejestr"}
        data["items"].append(other)
        data["meta"]["projectCount"] += 1
        updated = mz.merge(data, page([row(2), row(3)]), DAY2)
        self.assertIn(other, updated["items"])
        self.assertEqual(updated["meta"]["projectCount"], 5)
        self.assertIn("mz-register-mz-1", [item["id"] for item in updated["items"]])

    def test_truncation_over_80_and_stale_version(self):
        rows = [row(i) for i in range(1, 101)]
        data = mz.merge(BASE, page(rows), DAY1)
        for source in (page(rows[:90]), page(rows, date="01.12.2026"), page(rows, date=""),
                       page([row(i) for i in range(201, 301)])):
            with self.assertRaises(ValueError):
                mz.merge(data, source, DAY2)

    def test_check_time_never_moves_back_and_source_date_agrees_with_warsaw(self):
        evening = "2026-12-27T23:15:00+00:00"
        data = mz.merge(BASE, page([row()], date="28.12.2026"), evening)
        self.assertEqual(data["meta"]["sourceAsOf"], "2026-12-28")
        with self.assertRaisesRegex(ValueError, "w przyszłości"):
            mz.merge(data, page([row()], date="29.12.2026"), DAY2)
        with self.assertRaisesRegex(ValueError, "poprzedza"):
            mz.merge(data, page([row()]), DAY1)
        with self.assertRaisesRegex(ValueError, "strefy czasowej"):
            mz.merge(BASE, page([row()]), "2026-12-28T12:15:00")


class FileTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.path = root / "mz-legislation.json"
        self.enterContext(mock.patch.object(mz, "OUTPUT", self.path))
        self.output = self.enterContext(redirect_stdout(io.StringIO()))
        self.errors = self.enterContext(redirect_stderr(io.StringIO()))
        self.source = page([row(), row(2)])
        self.original = json.dumps(mz.merge(BASE, self.source, DAY1)).encode()
        self.path.write_bytes(self.original)

    def unchanged(self):
        self.assertEqual(self.path.read_bytes(), self.original)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_no_write_on_timeout(self):
        with mock.patch.object(mz.subprocess, "run", return_value=response(28, 0)), \
                mock.patch.object(mz.time, "sleep"):
            self.assertEqual(mz.main([]), 1)
        self.unchanged()

    def test_no_write_on_invalid_source(self):
        duplicate = row(3)
        duplicate[1] = "MZ-1"
        for source in ("", "<html>Brak serwisu</html>", "<pre id='registerData'>{</pre>",
                       "<pre id='registerData'>{}</pre>", self.source * 2, page([]),
                       page([row()], header=HEADER[:-1]), page([row(), row()]),
                       page([row(), duplicate]), page([row()[:-1]]), page([row() + ["extra"]]),
                       page([row(0), row()]), page([row(1, withdrawn="tak")]),
                       page([row()], date="20.12.2026")):
            with self.subTest(source=source[:60]), mock.patch.object(mz, "fetch", return_value=source):
                self.assertEqual(mz.main([]), 1)
                self.unchanged()

    def test_missing_or_corrupt_history_is_not_recreated(self):
        self.path.unlink()
        with mock.patch.object(mz, "fetch") as fetch:
            self.assertEqual(mz.main([]), 1)
            self.assertFalse(self.path.exists())
            for content in (b"{", b"[]", b'{"meta":{},"items":[]}',
                            json.dumps({"meta": {}, "items": [RCL, RCL]}).encode(),
                            json.dumps({"meta": {"projectCount": 2}, "items": [RCL]}).encode()):
                self.path.write_bytes(content)
                self.assertEqual(mz.main([]), 1)
                self.assertEqual(self.path.read_bytes(), content)
            fetch.assert_not_called()

    def test_write_failures_leave_no_temporary_files(self):
        for operation in ("fsync", "replace"):
            with mock.patch.object(mz, "fetch", return_value=self.source), \
                    mock.patch.object(mz.os, operation, side_effect=OSError("disk")):
                self.assertEqual(mz.main([]), 1)
                self.unchanged()

    def test_competing_change_is_not_overwritten(self):
        def change():
            self.path.write_bytes(self.original + b"\n")
            return self.source

        with mock.patch.object(mz, "fetch", side_effect=change):
            self.assertEqual(mz.main([]), 1)
        self.assertEqual(self.path.read_bytes(), self.original + b"\n")

    def test_dry_run_and_success(self):
        with mock.patch.object(mz, "fetch", return_value=page([row(), row(2), row(3)])):
            self.assertEqual(mz.main(["--dry-run"]), 0)
            self.unchanged()
            self.assertEqual(mz.main([]), 0)
        data = json.loads(self.path.read_bytes())
        self.assertEqual(data["meta"]["projectCount"], 4)
        self.assertEqual(data["items"][0]["id"], "mz-register-mz-3")
        self.assertEqual(data["items"][-1], RCL)


if __name__ == "__main__":
    unittest.main()
