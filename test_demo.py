import json
import threading
import unittest
from functools import partial
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from server import DemoHandler, Inspections


class DemoTests(unittest.TestCase):
    def setUp(self):
        self.now = 100
        self.inspections = Inspections(lambda: self.now)
        handler = partial(DemoHandler, inspections=self.inspections)
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join, 2)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.origin = f"http://127.0.0.1:{self.server.server_port}"

    def request(self, path, data=None):
        headers = {"Content-Type": "application/json"}
        body = json.dumps(data).encode() if data is not None else None
        try:
            response = urlopen(Request(self.origin + path, data=body, headers=headers), timeout=3)
        except HTTPError as error:
            response = error
        with response:
            return response.status, json.load(response)

    def test_success_and_empty(self):
        for scenario, expected in [("buraco", 1), ("controle", 0)]:
            with self.subTest(scenario=scenario):
                status, job = self.request("/api/inspections", {"scenario": scenario})
                self.assertEqual(status, 202)
                self.assertEqual(self.request(job["status_url"])[1]["status"], "queued")
                self.now += 0.5
                self.assertEqual(self.request(job["status_url"])[1]["status"], "started")
                self.now += 1
                status, state = self.request(job["status_url"])
                self.assertEqual((status, state["status"], state["mode"]), (200, "finished", "simulated"))
                self.assertEqual(len(state["result"]["detections"]), expected)

    def test_failed_upload_does_not_create_job(self):
        status, result = self.request("/api/inspections", {"scenario": "falha"})
        self.assertEqual((status, result["queued"]), (503, False))
        self.assertEqual(self.inspections.jobs, {})

    def test_replays_baseline_coordinates_on_the_real_sample(self):
        status, job = self.request("/api/inspections", {"scenario": "brazildnit"})
        self.assertEqual(status, 202)
        self.now += 1
        _, result = self.request(job["status_url"])
        self.assertEqual((result["mode"], result["result_source"]), ("simulated", "recorded_baseline"))
        self.assertEqual(result["result"]["detections"][0]["bbox"], [349, 299, 397, 327])
        with urlopen(self.origin + "/assets/brazildnit-amostra.jpg", timeout=3) as image:
            self.assertEqual(image.headers.get_content_type(), "image/jpeg")
            self.assertEqual(image.read(2), b"\xff\xd8")

    def test_rejects_unknown_inputs(self):
        self.assertEqual(self.request("/api/inspections", {"scenario": []})[0], 400)
        self.assertEqual(self.request("/api/inspections", {"scenario": "buraco", "image": "x"})[0], 400)
        self.assertEqual(self.request("/api/inspections/unknown")[0], 404)

    def test_chart_fixture_matches_report(self):
        status, data = self.request("/demo-data.json")
        self.assertEqual(status, 200)
        self.assertEqual([entry["baseline"][0] for entry in data["metrics"]], [0.528, 0.310, 0.151])
        self.assertEqual([entry["track"][0] for entry in data["metrics"]], [0.092, 0.451, 0.013])
        self.assertEqual(data["operating"][1]["track"], [0, 4, 28, 0])

    def test_walkthrough_and_credit_are_served(self):
        with urlopen(self.origin + "/assets/siiu-demonstracao.mp4", timeout=3) as video:
            self.assertEqual(video.headers.get_content_type(), "video/mp4")
            self.assertEqual(video.read(8)[4:], b"ftyp")
        with urlopen(self.origin + "/NOTICE", timeout=3) as notice:
            self.assertIn("10.17632/t576ydh9v8.4", notice.read().decode())


if __name__ == "__main__":
    unittest.main()
