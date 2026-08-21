import os
import shutil
import subprocess
import json

import httplib2

from gdo.base.Application import Application
from gdo.base.GDT import GDT
from gdo.core.MethodCronjob import MethodCronjob
from gdo.hydra.module_hydra import module_hydra


class hydra_ping(MethodCronjob):
    """Send one local resource sample to the configured Hydra server."""

    def gdo_execute(self) -> GDT:
        config = module_hydra.instance()
        values = self.collect_metrics()
        payload = {
            'token': config.cfg_hydra_server_token(),
            'password': config.cfg_hydra_server_password(),
            **values,
        }
        url = config.cfg_hydra_server_url()
        response, _ = httplib2.Http().request(
            url,
            method='POST',
            body=json.dumps(payload),
            headers={'content-type': 'application/json'},
        )
        if response.status >= 400:
            raise RuntimeError(f"Hydra server returned HTTP {response.status}")
        return self.msg('msg_hydra_ping_sent')

    @staticmethod
    def collect_metrics() -> dict[str, str]:
        memory = hydra_ping.memory_metrics()
        disk = shutil.disk_usage('/')
        return {
            'cpu_load': f"{min(100.0, os.getloadavg()[0] / max(1, os.cpu_count() or 1) * 100):.3f}",
            'ram_used': str(memory['total'] - memory['available']),
            'ram_total': str(memory['total']),
            'disk_used': str(disk.used),
            'disk_total': str(disk.total),
            'project_used': str(hydra_ping.project_usage()),
            # TODO: num processes
            # TODO: net load
            # TODO: system timezone
            # TODO: system language
        }

    @staticmethod
    def memory_metrics() -> dict[str, int]:
        metrics = {}
        with open('/proc/meminfo', encoding='utf-8') as meminfo:
            for line in meminfo:
                key, value, *_ = line.split()
                metrics[key.rstrip(':')] = int(value) * 1024
        return {
            'total': metrics['MemTotal'],
            'available': metrics.get('MemAvailable', metrics['MemFree']),
        }

    @staticmethod
    def project_usage() -> int:
        result = subprocess.run(
            ['du', '-sb', Application.PATH],
            check=False,
            capture_output=True,
            encoding='utf-8',
        )
        return int(result.stdout.split()[0]) if result.stdout else 0
