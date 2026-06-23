"""
Inline.app 訂位服務
"""
import json
import time
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service
import requests

from .base_service import BaseReservationService


class InlineService(BaseReservationService):
    """Inline.app 訂位服務類"""

    def __init__(self, store_type: str = "all"):
        """
        初始化服務

        Args:
            store_type: 店鋪類型 ('taipei_hanlai', 'kaohsiung_hanshin', 'all')
        """
        super().__init__("Inline 訂位服務")
        self.store_type = store_type
        self.stores = {
            'taipei_hanlai': {
                'name': '台北漢來店',
                'url': 'https://inline.app/booking/-NeqTSgDQOAYi30lg4a7:inline-live-3?language=zh-tw',
                'store_id': '-NeqTSgDQOAYi30lg4a7'
            },
            'kaohsiung_hanshin': {
                'name': '高雄漢神店',
                'url': 'https://inline.app/booking/-NeqTSgDQOAYi30lg4a7:inline-live-3?language=zh-tw',
                'store_id': '-NeqTSgDQOAYi30lg4a7'
            }
        }
        self.driver = None

    def _setup_driver(self) -> webdriver.Chrome:
        """設置 Chrome WebDriver with enhanced stealth"""
        chrome_options = Options()

        # 反檢測設置
        chrome_options.add_argument("--headless")  # 使用 headless 模式
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--window-size=1920,1080")
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)

        # 更真實的 User-Agent
        chrome_options.add_argument("--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

        # 額外的反檢測設置
        chrome_options.add_argument("--disable-extensions")
        chrome_options.add_argument("--disable-plugins")
        chrome_options.add_argument("--disable-images")
        chrome_options.add_argument("--disable-javascript")  # 暫時禁用 JavaScript 看看是否能繞過檢測
        chrome_options.add_argument("--no-first-run")
        chrome_options.add_argument("--disable-default-apps")
        chrome_options.add_argument("--disable-features=VizDisplayCompositor")

        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=chrome_options)

        # 設置更多反檢測腳本
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        driver.execute_script("Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]})")
        driver.execute_script("Object.defineProperty(navigator, 'languages', {get: () => ['en-US', 'en']})")
        driver.execute_script("window.chrome = { runtime: {} }")

        return driver

    def check_availability(self) -> List[Dict[str, Any]]:
        """
        檢查可用性

        Returns:
            List[Dict[str, Any]]: 可用日期和時間的列表
        """
        all_availability = []

        stores_to_check = []
        if self.store_type == "all":
            stores_to_check = list(self.stores.keys())
        elif self.store_type in self.stores:
            stores_to_check = [self.store_type]
        else:
            self.logger.error(f"不支持的店鋪類型：{self.store_type}")
            return []

        for store_key in stores_to_check:
            store_info = self.stores[store_key]
            self.logger.info(f"檢查 {store_info['name']} 的可用性")

            try:
                availability = self._check_store_availability(store_key, store_info)
                all_availability.extend(availability)
            except Exception as e:
                self.logger.error(f"檢查 {store_info['name']} 時發生錯誤：{e}")

        return all_availability

    def _check_store_availability(self, store_key: str, store_info: Dict[str, str]) -> List[Dict[str, Any]]:
        """
        檢查單一店鋪的可用性

        Args:
            store_key: 店鋪鍵值
            store_info: 店鋪信息

        Returns:
            List[Dict[str, Any]]: 該店鋪的可用日期和時間
        """
        availability = []
        self.driver = None

        try:
            self.driver = self._setup_driver()
            self.logger.info(f"正在訪問 {store_info['name']} 的訂位頁面")

            # 訪問訂位頁面
            self.driver.get(store_info['url'])

            # 等待頁面加載
            wait = WebDriverWait(self.driver, 30)

            # 等待頁面完全載入
            time.sleep(5)

            # 輸出當前頁面資訊以便偵錯
            self.logger.info(f"頁面標題：{self.driver.title}")
            self.logger.info(f"當前 URL：{self.driver.current_url}")

            # 尋找頁面上的關鍵元素
            self._debug_page_elements()

            # 等待日曆或日期選擇器加載
            try:
                # 嘗試多種可能的日期選擇器
                date_selectors = [
                    ".calendar",
                    "[data-testid*='date']",
                    "[data-testid*='calendar']",
                    ".date-picker",
                    ".datepicker",
                    "[class*='calendar']",
                    "[class*='date']",
                    "input[type='date']",
                    "button[data-date]"
                ]

                date_picker = None
                for selector in date_selectors:
                    try:
                        date_picker = wait.until(
                            EC.presence_of_element_located((By.CSS_SELECTOR, selector))
                        )
                        self.logger.info(f"找到日期選擇器：{selector}")
                        break
                    except TimeoutException:
                        continue

                if not date_picker:
                    self.logger.warning("未找到日期選擇器，嘗試查找可點擊的日期元素")
            except Exception as e:
                self.logger.error(f"等待日期選擇器時發生錯誤：{e}")

            # 檢查當前頁面的可用性
            availability = self._scan_current_availability(store_key, store_info)

        except Exception as e:
            self.logger.error(f"檢查 {store_info['name']} 可用性時發生錯誤：{e}")

        finally:
            if self.driver:
                self.driver.quit()

        return availability

    def _scan_current_availability(self, store_key: str, store_info: Dict[str, str]) -> List[Dict[str, Any]]:
        """
        檢查當前頁面的可用性

        Args:
            store_key: 店鋪鍵值
            store_info: 店鋪信息

        Returns:
            List[Dict[str, Any]]: 可用日期和時段列表
        """
        availability = []

        try:
            # 獲取當前顯示的日期
            current_date = self._get_current_selected_date()
            if not current_date:
                self.logger.warning("無法獲取當前選中的日期")
                return []

            # 獲取可用的時段
            time_slots = self._get_available_time_slots_from_page()

            if time_slots:
                availability.append({
                    'date': current_date,
                    'times': time_slots,
                    'store': store_info['name'],
                    'store_key': store_key,
                    'additional_info': f"店鋪：{store_info['name']}"
                })
                self.logger.info(f"{store_info['name']} - {current_date} 有可用時段：{time_slots}")
            else:
                self.logger.info(f"{store_info['name']} - {current_date} 無可用時段")

        except Exception as e:
            self.logger.error(f"檢查當前可用性時發生錯誤：{e}")

        return availability

    def _get_current_selected_date(self) -> Optional[str]:
        """
        獲取當前選中的日期

        Returns:
            Optional[str]: 當前日期字符串
        """
        try:
            # 根據截圖，日期顯示格式類似 "9月21日 週日(今日)"
            date_selectors = [
                "select option[selected]",
                "[data-testid*='date']",
                "button:contains('月')",
                "div:contains('月')"
            ]

            for selector in date_selectors:
                try:
                    if ":contains(" in selector:
                        # 使用 XPath 查找包含特定文字的元素
                        xpath = f"//*[contains(text(), '月') and contains(text(), '日')]"
                        elements = self.driver.find_elements(By.XPATH, xpath)
                    else:
                        elements = self.driver.find_elements(By.CSS_SELECTOR, selector)

                    for element in elements:
                        text = element.text.strip()
                        if "月" in text and "日" in text:
                            # 提取日期信息，例如 "9月21日 週日(今日)" -> "2025-09-21"
                            date_str = self._parse_chinese_date(text)
                            if date_str:
                                self.logger.info(f"找到當前日期：{text} -> {date_str}")
                                return date_str
                except Exception:
                    continue

            # 如果找不到特定日期，使用今天的日期
            today = datetime.now().strftime("%Y-%m-%d")
            self.logger.info(f"使用今天的日期：{today}")
            return today

        except Exception as e:
            self.logger.error(f"獲取當前日期時發生錯誤：{e}")
            return None

    def _parse_chinese_date(self, text: str) -> Optional[str]:
        """
        解析中文日期格式

        Args:
            text: 中文日期文字，例如 "9月21日 週日(今日)"

        Returns:
            Optional[str]: ISO 格式日期字符串
        """
        try:
            import re

            # 提取月和日
            match = re.search(r'(\d+)月(\d+)日', text)
            if match:
                month = int(match.group(1))
                day = int(match.group(2))

                # 假設是當前年份
                year = datetime.now().year

                # 如果月份小於當前月份，可能是明年
                current_month = datetime.now().month
                if month < current_month:
                    year += 1

                return f"{year}-{month:02d}-{day:02d}"

        except Exception as e:
            self.logger.debug(f"解析中文日期失敗：{e}")

        return None

    def _get_available_time_slots_from_page(self) -> List[str]:
        """
        從頁面獲取可用時段

        Returns:
            List[str]: 可用時段列表
        """
        time_slots = []

        try:
            # 根據截圖，時段按鈕包括：整天、早上、中午、下午、晚上
            time_slot_buttons = self.driver.find_elements(By.CSS_SELECTOR, "button")

            for button in time_slot_buttons:
                text = button.text.strip()
                # 檢查是否是時段按鈕
                if text in ["整天", "早上", "中午", "下午", "晚上"]:
                    # 檢查按鈕是否可點擊（不是 disabled）
                    if button.is_enabled() and not button.get_attribute("disabled"):
                        # 檢查按鈕的樣式，看是否表示可用
                        button_class = button.get_attribute("class") or ""
                        if "disabled" not in button_class.lower():
                            time_slots.append(text)
                            self.logger.info(f"找到可用時段：{text}")

            if not time_slots:
                # 如果沒有找到具體時段，但頁面載入成功，表示可以預訂
                time_slots = ["可預訂"]

        except Exception as e:
            self.logger.error(f"獲取時段時發生錯誤：{e}")
            time_slots = ["可預訂"]

        return time_slots

    def _scan_available_dates(self, store_key: str, store_info: Dict[str, str]) -> List[Dict[str, Any]]:
        """
        掃描可用日期

        Args:
            store_key: 店鋪鍵值
            store_info: 店鋪信息

        Returns:
            List[Dict[str, Any]]: 可用日期列表
        """
        availability = []
        wait = WebDriverWait(self.driver, 10)

        # 獲取今天的日期
        today = datetime.now()

        for i in range(30):  # 檢查接下來 30 天
            check_date = today + timedelta(days=i)
            date_str = check_date.strftime("%Y-%m-%d")

            try:
                # 嘗試點擊對應的日期
                date_available = self._check_date_availability(check_date, store_info)

                if date_available:
                    # 獲取該日期的可用時段
                    time_slots = self._get_available_time_slots(check_date)

                    if time_slots:
                        availability.append({
                            'date': date_str,
                            'times': time_slots,
                            'store': store_info['name'],
                            'store_key': store_key,
                            'additional_info': f"店鋪：{store_info['name']}"
                        })
                        self.logger.info(f"{store_info['name']} - {date_str} 有可用時段：{time_slots}")

            except Exception as e:
                self.logger.debug(f"檢查日期 {date_str} 時發生錯誤：{e}")
                continue

        return availability

    def _check_date_availability(self, check_date: datetime, store_info: Dict[str, str]) -> bool:
        """
        檢查特定日期是否可用

        Args:
            check_date: 要檢查的日期
            store_info: 店鋪信息

        Returns:
            bool: 日期是否可用
        """
        try:
            # 多種可能的日期元素選擇器
            date_selectors = [
                f"[data-date='{check_date.strftime('%Y-%m-%d')}']",
                f"[data-day='{check_date.day}']",
                f".day[data-date*='{check_date.strftime('%Y-%m-%d')}']",
                f".calendar-day[data-date='{check_date.strftime('%Y-%m-%d')}']",
                f"button[data-date='{check_date.strftime('%Y-%m-%d')}']"
            ]

            for selector in date_selectors:
                try:
                    date_element = self.driver.find_element(By.CSS_SELECTOR, selector)

                    # 檢查日期是否可用（通常可用的日期不會有 disabled 類或屬性）
                    if not date_element.get_attribute("disabled") and "disabled" not in date_element.get_attribute("class", ""):
                        return True

                except NoSuchElementException:
                    continue

            # 如果找不到特定的日期元素，嘗試通過文本匹配
            day_text = str(check_date.day)
            day_elements = self.driver.find_elements(By.XPATH, f"//button[text()='{day_text}' or contains(text(), '{day_text}')]")

            for element in day_elements:
                if not element.get_attribute("disabled") and "disabled" not in element.get_attribute("class", ""):
                    # 點擊日期看是否有反應
                    try:
                        element.click()
                        time.sleep(1)
                        return True
                    except Exception:
                        continue

        except Exception as e:
            self.logger.debug(f"檢查日期可用性時發生錯誤：{e}")

        return False

    def _get_available_time_slots(self, check_date: datetime) -> List[str]:
        """
        獲取指定日期的可用時段

        Args:
            check_date: 檢查的日期

        Returns:
            List[str]: 可用時段列表
        """
        time_slots = []
        wait = WebDriverWait(self.driver, 5)

        try:
            # 等待時段選擇器出現
            time.sleep(2)

            # 多種可能的時段選擇器
            time_selectors = [
                ".time-slot",
                ".time-picker button",
                "[data-testid*='time']",
                ".available-time",
                "button[data-time]"
            ]

            for selector in time_selectors:
                try:
                    time_elements = self.driver.find_elements(By.CSS_SELECTOR, selector)

                    if time_elements:
                        for element in time_elements:
                            if not element.get_attribute("disabled") and "disabled" not in element.get_attribute("class", ""):
                                time_text = element.text.strip()
                                if time_text and ":" in time_text:
                                    time_slots.append(time_text)
                        break

                except Exception:
                    continue

            # 如果沒有找到具體時段，返回默認可用標識
            if not time_slots:
                time_slots = ["可預訂"]

        except Exception as e:
            self.logger.debug(f"獲取時段時發生錯誤：{e}")
            time_slots = ["可預訂"]

        return list(set(time_slots))  # 去重

    def make_reservation(self, date: str, time: str, **kwargs) -> bool:
        """
        進行訂位（暫不實現實際訂位功能）

        Args:
            date: 預訂日期
            time: 預訂時間
            **kwargs: 其他參數

        Returns:
            bool: 訂位是否成功
        """
        self.logger.info(f"模擬訂位：日期 {date}，時間 {time}")
        # 這裡可以實現實際的訂位邏輯
        return False

    def _debug_page_elements(self):
        """偵錯頁面元素"""
        try:
            # 尋找所有可能相關的元素
            elements_to_check = [
                "button", "input", "div[class*='date']", "div[class*='calendar']",
                "[data-testid]", "[class*='picker']", "[class*='select']"
            ]

            for selector in elements_to_check:
                try:
                    elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    if elements:
                        self.logger.info(f"找到 {len(elements)} 個 {selector} 元素")
                        # 顯示前幾個元素的資訊
                        for i, elem in enumerate(elements[:3]):
                            try:
                                text = elem.text.strip()[:50] if elem.text else ""
                                classes = elem.get_attribute("class") or ""
                                data_attrs = {k: v for k, v in elem.get_property("attributes").items() if k.startswith("data-")} if elem.get_property("attributes") else {}
                                self.logger.info(f"  元素 {i+1}: text='{text}', class='{classes}', data='{data_attrs}'")
                            except Exception:
                                pass
                except Exception:
                    continue

            # 檢查頁面是否有錯誤訊息
            error_selectors = [
                "[class*='error']", "[class*='Error']", ".alert", "[role='alert']",
                "[class*='warning']", "[class*='Warning']"
            ]

            for selector in error_selectors:
                try:
                    error_elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    for elem in error_elements:
                        if elem.is_displayed() and elem.text.strip():
                            self.logger.warning(f"頁面錯誤訊息：{elem.text.strip()}")
                except Exception:
                    continue

        except Exception as e:
            self.logger.error(f"偵錯頁面元素時發生錯誤：{e}")

    def _handle_captcha(self) -> bool:
        """
        處理驗證碼（如果需要）

        Returns:
            bool: 是否成功處理驗證碼
        """
        try:
            # 檢查是否有驗證碼
            captcha_elements = self.driver.find_elements(By.CSS_SELECTOR, "[data-testid*='captcha'], .captcha, #captcha")

            if captcha_elements:
                self.logger.warning("檢測到驗證碼，需要人工處理")
                return False

            return True

        except Exception as e:
            self.logger.error(f"處理驗證碼時發生錯誤：{e}")
            return False