"""Requests transport whose sockets use previously validated numeric addresses."""

import ipaddress
import socket
from urllib.parse import urlsplit, urlunsplit

from requests.adapters import HTTPAdapter
from requests.packages.urllib3.connection import HTTPConnection, HTTPSConnection
from requests.packages.urllib3.connectionpool import HTTPConnectionPool, HTTPSConnectionPool
from requests.packages.urllib3.exceptions import ConnectTimeoutError, NewConnectionError
from requests.utils import select_proxy


def resolve_public(url):
    from .public_http import is_public_address, validate_public_url

    validate_public_url(url)
    parsed = urlsplit(url)
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    host = parsed.hostname.lower().rstrip(".")
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        records = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    else:
        family = socket.AF_INET6 if address.version == 6 else socket.AF_INET
        records = [(family, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", (str(address), port))]
    if not records or any(not is_public_address(record[4][0]) for record in records):
        raise ValueError("Source resolves to a nonpublic address")
    family, kind, protocol, _, address = records[0]
    numeric = str(ipaddress.ip_address(address[0]))
    destination = (numeric, port, 0, 0) if family == socket.AF_INET6 else (numeric, port)
    return host.encode("idna").decode("ascii"), port, (family, kind, protocol, destination)


class PinnedAdapter(HTTPAdapter):
    def __init__(self, url, resolved, proxies=None):
        host, port, record = resolved
        self.target = urlsplit(url)
        self.target_record = record
        self.records = {(host, port): record}
        proxy = select_proxy(url, proxies or {})
        if proxy:
            proxy_host, proxy_port, proxy_record = resolve_public(proxy)
            self.records[(proxy_host, proxy_port)] = proxy_record
        records = self.records
        target_hostname = host
        target_record = self.target_record

        class PinnedSocket:
            def _new_conn(connection):
                key = (connection.host.lower().rstrip(".").encode("idna").decode("ascii"), connection.port)
                family, kind, protocol, destination = records[key]
                transport = socket.socket(family, kind, protocol)
                try:
                    transport.settimeout(connection.timeout)
                    for option in connection.socket_options or []:
                        transport.setsockopt(*option)
                    transport.connect(destination)
                    return transport
                except socket.timeout as error:
                    transport.close()
                    raise ConnectTimeoutError(connection, "Pinned connection timed out") from error
                except OSError as error:
                    transport.close()
                    raise NewConnectionError(connection, "Pinned connection failed") from error

            def set_tunnel(connection, host, port=None, headers=None, scheme="http"):
                connection.server_hostname = target_hostname
                connection.assert_hostname = target_hostname
                return super().set_tunnel(target_record[3][0], port, headers, scheme=scheme)

        class PinnedHTTPConnection(PinnedSocket, HTTPConnection):
            pass

        class PinnedHTTPSConnection(PinnedSocket, HTTPSConnection):
            pass

        class PinnedHTTPPool(HTTPConnectionPool):
            ConnectionCls = PinnedHTTPConnection

        class PinnedHTTPSPool(HTTPSConnectionPool):
            ConnectionCls = PinnedHTTPSConnection

        self.pool_classes = {"http": PinnedHTTPPool, "https": PinnedHTTPSPool}
        super().__init__(max_retries=0)
        self.poolmanager.pool_classes_by_scheme = self.pool_classes

    def proxy_manager_for(self, proxy, **proxy_kwargs):
        manager = super().proxy_manager_for(proxy, **proxy_kwargs)
        manager.pool_classes_by_scheme = self.pool_classes
        return manager

    def request_url(self, request, proxies):
        result = super().request_url(request, proxies)
        if self.target.scheme == "http" and select_proxy(request.url, proxies or {}):
            numeric = self.target_record[3][0]
            authority = f"[{numeric}]" if ":" in numeric else numeric
            authority += f":{self.target.port or 80}"
            result = urlunsplit(urlsplit(request.url)._replace(netloc=authority, fragment=""))
        return result

    def send(self, request, **kwargs):
        if not kwargs.get("verify", True):
            raise ValueError("Public HTTPS requires certificate verification")
        request.headers["Host"] = urlsplit(request.url).netloc
        return super().send(request, **kwargs)
