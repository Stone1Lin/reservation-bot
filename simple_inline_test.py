#!/usr/bin/env python3
"""
簡單的 inline.app 測試 - 使用 requests
"""
import requests
import json
from datetime import datetime

def test_inline_api():
    """測試 inline.app 的 API"""

    # 設定 headers 模擬瀏覽器
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'zh-TW,zh;q=0.9,en;q=0.8',
        'Accept-Encoding': 'gzip, deflate, br',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
    }

    session = requests.Session()
    session.headers.update(headers)

    try:
        print("正在測試 inline.app...")

        # 訪問主頁面
        url = "https://inline.app/booking/-NeqTSgDQOAYi30lg4a7:inline-live-3?language=zh-tw"
        response = session.get(url, timeout=10)

        print(f"狀態碼：{response.status_code}")
        print(f"響應長度：{len(response.text)} 字元")

        # 無論狀態碼如何，都檢查內容
        content = response.text

        # 保存頁面內容以便檢查
        with open("inline_page_content.html", "w", encoding="utf-8") as f:
            f.write(content)
        print("✓ 已保存頁面內容到 inline_page_content.html")

        if response.status_code == 200:
            if "島語" in content:
                print("✓ 成功找到餐廳名稱")

            # 查找可能的 API 端點
            if "api" in content.lower():
                print("✓ 頁面可能包含 API 調用")

            return True

        else:
            print(f"✗ 請求失敗，狀態碼：{response.status_code}")

            # 檢查是否是 Cloudflare 或其他保護
            if "cloudflare" in content.lower():
                print("檢測到 Cloudflare 保護")
            if "access denied" in content.lower():
                print("檢測到訂阻絕訊息")
            if "403" in content:
                print("檢測到 403 錯誤頁面")

            return False

    except Exception as e:
        print(f"✗ 錯誤：{e}")
        return False

if __name__ == "__main__":
    test_inline_api()