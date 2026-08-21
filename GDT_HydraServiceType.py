import socket
import ssl

from gdo.core.GDT_Enum import GDT_Enum


class GDT_HydraServiceType(GDT_Enum):
    """Known Hydra service probes for entries in a monitor's port document."""

    TCP = 'tcp'
    HTTP = 'http'
    IRC = 'irc'
    SMTP = 'smtp'

    def gdo_choices(self) -> dict:
        return {
            self.TCP: 'TCP',
            self.HTTP: 'HTTP',
            self.IRC: 'IRC',
            self.SMTP: 'SMTP',
        }

    @classmethod
    def check(cls, host: str, port: int, encryption: str, service_type: str,
              timeout: float = 5.0) -> tuple[bool, str]:
        """Return ``(is_up, detail)`` for one declared port service."""
        try:
            with cls.connect(host, port, encryption, timeout) as sock:
                if service_type == cls.TCP:
                    return True, 'TCP connection accepted'
                if service_type == cls.IRC:
                    return cls.check_irc(sock)
                if service_type == cls.HTTP:
                    return cls.check_http(sock, host)
                if service_type == cls.SMTP:
                    return cls.check_smtp(sock, host, encryption)
                return False, f'Unknown Hydra service type: {service_type}'
        except (OSError, ssl.SSLError) as ex:
            return False, str(ex)

    @staticmethod
    def connect(host: str, port: int, encryption: str, timeout: float) -> socket.socket:
        sock = socket.create_connection((host, port), timeout=timeout)
        sock.settimeout(timeout)
        if encryption == 'tls':
            return ssl.create_default_context().wrap_socket(sock, server_hostname=host)
        if encryption in ('plain', 'starttls'):
            return sock
        sock.close()
        raise ValueError(f'Unsupported direct encryption mode: {encryption}')

    @staticmethod
    def check_irc(sock: socket.socket) -> tuple[bool, str]:
        banner = sock.recv(1024).decode('utf-8', errors='replace').strip()
        if banner.startswith(':') or 'NOTICE AUTH' in banner or banner.startswith('PING'):
            return True, banner
        return False, f'Expected IRC banner, got: {banner[:120]}'

    @staticmethod
    def check_http(sock: socket.socket, host: str) -> tuple[bool, str]:
        sock.sendall(f'HEAD / HTTP/1.0\r\nHost: {host}\r\n\r\n'.encode())
        line = sock.recv(1024).decode('ascii', errors='replace').splitlines()[0:1]
        if line and line[0].startswith('HTTP/'):
            return True, line[0]
        return False, 'Expected an HTTP status line'

    @staticmethod
    def check_smtp(sock: socket.socket, host: str, encryption: str) -> tuple[bool, str]:
        banner = sock.recv(1024).decode('ascii', errors='replace').strip()
        if not banner.startswith('220'):
            return False, f'Expected SMTP 220 banner, got: {banner[:120]}'
        if encryption != 'starttls':
            return True, banner
        sock.sendall(b'EHLO hydra\r\n')
        capabilities = sock.recv(4096).decode('ascii', errors='replace')
        if 'STARTTLS' not in capabilities.upper():
            return False, 'SMTP server did not advertise STARTTLS'
        sock.sendall(b'STARTTLS\r\n')
        response = sock.recv(1024).decode('ascii', errors='replace').strip()
        if not response.startswith('220'):
            return False, f'SMTP rejected STARTTLS: {response[:120]}'
        try:
            with ssl.create_default_context().wrap_socket(sock, server_hostname=host):
                return True, 'SMTP STARTTLS handshake accepted'
        except ssl.SSLError as ex:
            return False, str(ex)
