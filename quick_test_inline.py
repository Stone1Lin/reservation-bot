#!/usr/bin/env python3
"""
快速測試 Inline 服務
"""
import sys
import os
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

# 添加項目根目錄到 Python 路徑
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def quick_test():
    """快速測試 inline.app 頁面結構"""

    # 設置 Chrome WebDriver
    chrome_options = Options()
    chrome_options.add_argument("--headless")  # 使用 headless 模式節省時間
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36")

    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=chrome_options)

    try:
        print("訪問 inline.app 頁面...")
        driver.get("https://inline.app/booking/-NeqTSgDQOAYi30lg4a7:inline-live-3?language=zh-tw")

        # 等待頁面加載
        time.sleep(10)

        print(f"頁面標題：{driver.title}")
        print(f"當前 URL：{driver.current_url}")

        # 查找所有可能的日期選擇元素
        date_selectors = [
            "input[type='date']",
            "[data-testid*='date']",
            "[data-testid*='calendar']",
            ".calendar",
            ".date-picker",
            ".datepicker",
            "[class*='calendar']",
            "[class*='date']",
            "button[data-date]",
            "[role='button']"
        ]

        print("\n=== 尋找日期選擇器 ===")
        for selector in date_selectors:
            try:
                elements = driver.find_elements(By.CSS_SELECTOR, selector)
                if elements:
                    print(f"✓ 找到 {len(elements)} 個 {selector} 元素")
                    for i, elem in enumerate(elements[:2]):
                        try:
                            text = elem.text.strip()[:50] if elem.text else ""
                            classes = elem.get_attribute("class") or ""
                            print(f"  - 元素 {i+1}: text='{text}', class='{classes}'")
                        except:
                            pass
            except Exception as e:
                print(f"✗ {selector}: {e}")

        # 查找可能的預訂按鈕
        print("\n=== 尋找預訂相關按鈕 ===")
        button_selectors = [
            "button",
            "[role='button']",
            "a[href*='book']",
            "[class*='book']",
            "[data-testid*='book']"
        ]

        for selector in button_selectors:
            try:
                elements = driver.find_elements(By.CSS_SELECTOR, selector)
                if elements:
                    print(f"✓ 找到 {len(elements)} 個 {selector} 元素")
                    for i, elem in enumerate(elements[:3]):
                        try:
                            text = elem.text.strip()[:30] if elem.text else ""
                            if text:
                                print(f"  - 按鈕 {i+1}: '{text}'")
                        except:
                            pass
            except Exception as e:
                print(f"✗ {selector}: {e}")

        # 截圖保存（可選）
        try:
            driver.save_screenshot("inline_page_debug.png")
            print("\n✓ 已保存截圖到 inline_page_debug.png")
        except:
            pass

        return True

    except Exception as e:
        print(f"測試失敗：{e}")
        return False

    finally:
        driver.quit()

if __name__ == "__main__":
    quick_test()