import os
import socket
import threading
import unittest
from pathlib import Path

from gdo.base.Application import Application
from gdo.hydra.method.hydra_ping import hydra_ping
from gdo.hydra.GDT_HydraServiceType import GDT_HydraServiceType


class HydraClientTest(unittest.TestCase):

    def setUp(self):
        Application.init(str(Path(__file__).parents[3]))

    def test_01_collects_local_resource_metrics(self):
        metrics = hydra_ping.collect_metrics()
        self.assertEqual({'cpu_load', 'ram_used', 'ram_total', 'disk_used', 'disk_total', 'project_used'}, set(metrics))
        self.assertGreater(int(metrics['ram_total']), 0)
        self.assertGreater(int(metrics['disk_total']), 0)
        self.assertGreaterEqual(float(metrics['cpu_load']), 0)

    def test_02_irc_probe_accepts_an_irc_banner(self):
        listener = socket.socket()
        listener.bind(('127.0.0.1', 0))
        listener.listen(1)
        port = listener.getsockname()[1]

        def serve_banner():
            client, _ = listener.accept()
            client.sendall(b':test.example NOTICE AUTH :*** Looking up your hostname\r\n')
            client.close()
            listener.close()

        thread = threading.Thread(target=serve_banner)
        thread.start()
        up, detail = GDT_HydraServiceType.check('127.0.0.1', port, 'plain', 'irc')
        thread.join()
        self.assertTrue(up, detail)
        self.assertIn('NOTICE AUTH', detail)


if __name__ == '__main__':
    unittest.main()
