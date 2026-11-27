"""Exercise the actual Requests/urllib3 transport with stubbed sockets and TLS."""

from io import BytesIO
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest
import requests

from megadeal.public_http import fetch_public


@pytest.fixture
def wire(monkeypatch):
    sockets = []

    class Socket:
        def __init__(self, *args):
            self.destination = None
            self.sent = b""
            self.closed = False
            sockets.append(self)

        def settimeout(self, value):
            pass

        def setsockopt(self, *args):
            pass

        def connect(self, destination):
            self.destination = destination

        def sendall(self, data):
            self.sent += bytes(data)

        def makefile(self, *args, **kwargs):
            return BytesIO(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok")

        def close(self):
            self.closed = True

    monkeypatch.setattr("socket.socket", Socket)
    return sockets


def transport_request(session, method, url, **kwargs):
    request = requests.Request(method, url, headers=kwargs.pop("headers", None), params=kwargs.pop("params", None))
    kwargs.pop("allow_redirects", None)
    return session.send(session.prepare_request(request), allow_redirects=False, **kwargs)


@pytest.mark.parametrize("scheme", ["http", "https"])
def test_numeric_connect_never_re_resolves_and_preserves_host(wire, scheme):
    resolver = Mock(side_effect=[[(2, 1, 6, "", ("8.8.8.8", 443))],
                                [(2, 1, 6, "", ("127.0.0.1", 443))]])
    tls = Mock(side_effect=lambda sock, **kwargs: SimpleNamespace(socket=sock, is_verified=True))
    with patch("socket.getaddrinfo", resolver), \
            patch("requests.sessions.Session.request", transport_request), \
            patch("requests.packages.urllib3.connection._ssl_wrap_socket_and_match_hostname", tls):
        response = fetch_public(scheme + "://public.example/path", headers={"Host": "wrong.example"})
    assert response.content == b"ok"
    assert resolver.call_count == 1
    assert len(wire) == 1
    assert wire[0].destination == ("8.8.8.8", 443 if scheme == "https" else 80)
    assert b"Host: public.example\r\n" in wire[0].sent
    if scheme == "https":
        assert tls.call_args.kwargs["server_hostname"] == "public.example"
        assert tls.call_args.kwargs["cert_reqs"] == "CERT_REQUIRED"
        assert tls.call_args.kwargs["assert_hostname"] is not False


def test_redirect_each_hop_gets_a_new_pin(wire):
    answers = [[(2, 1, 6, "", (address, 80))] for address in ("8.8.8.8", "1.1.1.1")]
    first = requests.Response()
    first.status_code = 302
    first.headers["Location"] = "http://next.example/end"
    first._content = b""
    first._content_consumed = True
    calls = []

    def send(session, method, url, **kwargs):
        calls.append(url)
        if len(calls) == 1:
            adapter = session.get_adapter(url)
            pool = adapter.get_connection(url)
            connection = pool._new_conn()
            connection.connect()
            return first
        return transport_request(session, method, url, **kwargs)

    with patch("socket.getaddrinfo", side_effect=answers) as resolver, \
            patch("requests.sessions.Session.request", send):
        assert fetch_public("http://public.example/start").content == b"ok"
    assert resolver.call_count == 2
    assert [item.destination for item in wire] == [("8.8.8.8", 80), ("1.1.1.1", 80)]


def test_mixed_answers_rejected_before_socket():
    with patch("socket.getaddrinfo", return_value=[(2, 1, 6, "", (value, 80))
                                                  for value in ("8.8.8.8", "10.0.0.1")]), \
            patch("socket.socket") as transport:
        with pytest.raises(ValueError, match="nonpublic"):
            fetch_public("http://public.example")
    transport.assert_not_called()


@pytest.mark.parametrize("address", ["8.8.8.8", "[2606:4700:4700::1111]"])
def test_literal_public_ip_uses_no_dns(wire, address):
    with patch("socket.getaddrinfo", side_effect=AssertionError("Unexpected DNS")), \
            patch("requests.sessions.Session.request", transport_request):
        assert fetch_public("http://" + address + "/").content == b"ok"
    assert wire[0].destination[0] == address.strip("[]")


@pytest.mark.parametrize("target,proxy", [("http", "http"), ("https", "http"), ("https", "https")])
def test_proxy_socket_and_connect_target_are_pinned(wire, target, proxy):
    answers = [[(2, 1, 6, "", (address, 80))] for address in ("8.8.8.8", "1.1.1.1")]
    tls = Mock(side_effect=lambda sock, **kwargs: SimpleNamespace(socket=sock, is_verified=True))
    with patch("socket.getaddrinfo", side_effect=answers) as resolver, \
            patch("requests.sessions.Session.request", transport_request), \
            patch("requests.packages.urllib3.connection._ssl_wrap_socket_and_match_hostname", tls):
        assert fetch_public(target + "://public.example/path", params={"extra": "1"},
                            proxies={target: proxy + "://proxy.example:8080"}).content == b"ok"
    assert resolver.call_count == 2
    assert wire[0].destination == ("1.1.1.1", 8080)
    assert b"Host: public.example\r\n" in wire[0].sent
    if target == "https":
        assert b"CONNECT 8.8.8.8:443 " in wire[0].sent
        assert tls.call_args.kwargs["server_hostname"] == "public.example"
        assert tls.call_args.kwargs["assert_hostname"] == "public.example"
        if proxy == "https":
            assert tls.call_args_list[0].kwargs["server_hostname"] == "proxy.example"
            assert tls.call_args_list[0].kwargs["cert_reqs"] == "CERT_REQUIRED"
    else:
        assert wire[0].sent.startswith(b"GET http://8.8.8.8:80/path?extra=1 ")


def test_tls_verification_cannot_be_disabled(wire):
    with patch("socket.getaddrinfo", return_value=[(2, 1, 6, "", ("8.8.8.8", 443))]), \
            patch("requests.sessions.Session.request", transport_request):
        for disabled in (False, 0, "", None):
            with pytest.raises(ValueError, match="certificate verification"):
                fetch_public("https://public.example", verify=disabled)
    assert not wire
