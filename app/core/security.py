import socket
import ipaddress
from urllib.parse import urlparse
from fastapi import HTTPException

def is_safe_url(url: str) -> bool:
    """
    指定されたURLが安全かどうかを判定します（SSRF対策）。
    URLのホスト名がローカルIP（localhost、127.0.0.1、192.168.x.xなどのプライベートIP）を指している場合、Falseを返します。
    """
    try:
        parsed_url = urlparse(url)
        host = parsed_url.hostname
        if not host:
            return False

        # 1. ホスト名自体の簡易チェック
        host_lower = host.lower()
        if host_lower in ["localhost", "localhost.localdomain"]:
            return False

        # 2. DNS名前解決を行ってIPアドレスを取得
        # getaddrinfoを使用し、IPv4/IPv6の両方を解決
        addr_infos = socket.getaddrinfo(host, None)
        
        for item in addr_infos:
            ip_str = item[4][0]
            ip_obj = ipaddress.ip_address(ip_str)
            
            # プライベートアドレス、ループバックアドレス、リンクローカル、マルチキャスト等の判定
            if (
                ip_obj.is_private          # 10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16
                or ip_obj.is_loopback      # 127.0.0.1, ::1
                or ip_obj.is_link_local    # 169.254.x.x
                or ip_obj.is_multicast
                or ip_obj.is_unspecified   # 0.0.0.0
            ):
                return False
                
        return True
    except Exception:
        # 名前解決できないなどのエラーが発生した場合は安全ではないとみなす
        return False

def validate_safe_url(url: str) -> str:
    """
    SSRF防止のためにURLを検証し、安全でない場合はHTTPExceptionを発生させます。
    """
    if not url.startswith(("http://", "https://")):
        raise HTTPException(status_code=400, detail="URLのスキームは http:// または https:// である必要があります。")
        
    if not is_safe_url(url):
        raise HTTPException(status_code=400, detail="指定されたURLへのリクエストはセキュリティポリシーにより禁止されています。")
        
    return url
