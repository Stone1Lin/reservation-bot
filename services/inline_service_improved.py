"""
Inline.app 訂位服務 - 改進版
使用多種技術繞過反機器人檢測
"""
import json
import time
import random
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
from selenium.webdriver.common.action_chains import ActionChains
import undetected_chromedriver as uc

from .base_service import BaseReservationService


class InlineServiceImproved(BaseReservationService):
    """Inline.app 訂位服務類 - 改進版"""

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

    def _setup_driver_undetected(self) -> uc.Chrome:
        """
        使用 undetected-chromedriver 設置 WebDriver
        這是最有效的繞過 PerimeterX 的方法
        """
        options = uc.ChromeOptions()

        # 基本設置
        options.add_argument("--window-size=1920,1080")
        options.add_argument("--start-maximized")

        # 重要：不使用 headless 模式可以提高成功率
        # options.add_argument("--headless=new")

        # 禁用一些可能被檢測的特性
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--no-sandbox")

        # 語言設置
        options.add_argument("--lang=zh-TW")
        options.add_experimental_option('prefs', {
            'intl.accept_languages': 'zh-TW,zh,en-US,en',
            'profile.default_content_setting_values.notifications': 2,  # 禁用通知
        })

        # 移除自動化標識
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)

        try:
            # 創建 undetected chrome driver
            # use_subprocess=True 可以提高穩定性
            driver = uc.Chrome(
                options=options,
                version_main=None,
                use_subprocess=True,
                browser_executable_path=None
            )

            # 設置合理的超時
            driver.set_page_load_timeout(60)  # 增加超時時間

            self.logger.info("✓ undetected-chromedriver 初始化成功")

        except Exception as e:
            self.logger.error(f"初始化 undetected-chromedriver 失敗：{e}")
            raise

        return driver

    def _setup_driver_stealth(self) -> webdriver.Chrome:
        """
        使用 selenium-stealth 設置 WebDriver
        作為 undetected-chromedriver 的替代方案
        """
        from selenium_stealth import stealth

        chrome_options = Options()
        chrome_options.add_argument("--window-size=1920,1080")
        chrome_options.add_argument("--start-maximized")
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)

        # 真實的 User-Agent
        chrome_options.add_argument(
            "--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        )

        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=chrome_options)

        # 應用 stealth 設置
        stealth(driver,
                languages=["zh-TW", "zh", "en-US", "en"],
                vendor="Google Inc.",
                platform="MacIntel",
                webgl_vendor="Intel Inc.",
                renderer="Intel Iris OpenGL Engine",
                fix_hairline=True,
        )

        return driver

    def _human_like_delay(self, min_ms: int = 100, max_ms: int = 500):
        """模擬人類操作延遲"""
        delay = random.uniform(min_ms / 1000, max_ms / 1000)
        time.sleep(delay)

    def _simulate_human_mouse_movement(self, driver, element):
        """模擬人類滑鼠移動"""
        try:
            actions = ActionChains(driver)

            # 隨機移動路徑
            for _ in range(random.randint(1, 3)):
                x_offset = random.randint(-100, 100)
                y_offset = random.randint(-100, 100)
                actions.move_by_offset(x_offset, y_offset)
                self._human_like_delay(50, 150)

            # 移動到目標元素
            actions.move_to_element(element)
            self._human_like_delay(100, 300)

            # 點擊
            actions.click()
            actions.perform()

        except Exception as e:
            self.logger.debug(f"模擬滑鼠移動失敗：{e}")
            element.click()

    def _wait_for_page_load(self, driver, timeout: int = 30):
        """等待頁面完全加載，包括 JavaScript"""
        try:
            WebDriverWait(driver, timeout).until(
                lambda d: d.execute_script("return document.readyState") == "complete"
            )
            # 額外等待 AJAX 請求
            self._human_like_delay(1000, 2000)

            # 檢查是否有 PerimeterX challenge
            if self._is_perimeterx_challenge(driver):
                self.logger.warning("偵測到 PerimeterX 驗證，嘗試等待...")
                return self._handle_perimeterx_challenge(driver)

            return True
        except Exception as e:
            self.logger.error(f"等待頁面加載失敗：{e}")
            return False

    def _is_perimeterx_challenge(self, driver) -> bool:
        """檢查是否遇到 PerimeterX 驗證"""
        try:
            page_source = driver.page_source.lower()

            # 檢查常見的 PerimeterX 標識
            px_indicators = [
                "perimeterx",
                "px-captcha",
                "_pxappid",
                "access to this page has been denied",
                "press & hold"
            ]

            return any(indicator in page_source for indicator in px_indicators)
        except:
            return False

    def _handle_perimeterx_challenge(self, driver, max_wait: int = 90) -> bool:
        """
        處理 PerimeterX 驗證

        策略：
        1. 等待自動通過（undetected-chromedriver 有時能自動通過）
        2. 如果有 "Press & Hold" 按鈕，嘗試模擬點擊
        3. 模擬人類瀏覽行為以降低懷疑
        """
        self.logger.info("嘗試處理 PerimeterX 驗證...")

        start_time = time.time()
        check_count = 0

        while time.time() - start_time < max_wait:
            try:
                check_count += 1
                elapsed = int(time.time() - start_time)
                self.logger.info(f"檢查 PX 狀態 (第 {check_count} 次，已等待 {elapsed}s)...")

                # 檢查是否已經通過驗證
                if not self._is_perimeterx_challenge(driver):
                    self.logger.info("✓ 成功通過 PerimeterX 驗證")
                    return True

                # 模擬人類滑鼠移動
                try:
                    # 隨機移動滑鼠
                    actions = ActionChains(driver)
                    for _ in range(random.randint(1, 2)):
                        x = random.randint(100, 800)
                        y = random.randint(100, 600)
                        actions.move_by_offset(x, y)
                    actions.perform()
                except:
                    pass

                # 嘗試尋找並點擊 "Press & Hold" 按鈕
                try:
                    # 多種選擇器
                    button_selectors = [
                        ".px-captcha-error-button",
                        "[class*='captcha'][class*='button']",
                        "div[class*='error'] button",
                        "button"
                    ]

                    for selector in button_selectors:
                        try:
                            buttons = driver.find_elements(By.CSS_SELECTOR, selector)
                            for button in buttons:
                                if button.is_displayed():
                                    button_text = button.text.lower()
                                    if 'press' in button_text or 'hold' in button_text or '按住' in button_text:
                                        self.logger.info(f"找到按鈕：{button.text}，嘗試長按...")

                                        # 移動到按鈕
                                        actions = ActionChains(driver)
                                        actions.move_to_element(button)
                                        actions.pause(random.uniform(0.5, 1))

                                        # 長按
                                        actions.click_and_hold()
                                        actions.pause(random.uniform(4, 6))  # 長按 4-6 秒
                                        actions.release()
                                        actions.perform()

                                        self.logger.info("已完成長按操作，等待響應...")
                                        self._human_like_delay(3000, 5000)

                                        # 再次檢查是否通過
                                        if not self._is_perimeterx_challenge(driver):
                                            self.logger.info("✓ 長按後成功通過驗證")
                                            return True

                                        break
                        except:
                            continue

                except Exception as e:
                    self.logger.debug(f"處理按鈕時發生錯誤：{e}")

                # 等待一段時間後重試（等待時間隨次數增加）
                wait_time = min(5000, 2000 + check_count * 500)
                self._human_like_delay(wait_time, wait_time + 1000)

            except Exception as e:
                self.logger.debug(f"處理 PX 驗證時發生錯誤：{e}")
                self._human_like_delay(2000, 3000)

        self.logger.error(f"無法通過 PerimeterX 驗證（共嘗試 {check_count} 次）")

        # 保存失敗時的截圖
        try:
            screenshot_path = f"px_failed_{int(time.time())}.png"
            driver.save_screenshot(screenshot_path)
            self.logger.info(f"已保存失敗截圖：{screenshot_path}")
        except:
            pass

        return False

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
            # 優先使用 undetected-chromedriver
            try:
                self.driver = self._setup_driver_undetected()
                self.logger.info("使用 undetected-chromedriver")
            except Exception as e:
                self.logger.warning(f"無法使用 undetected-chromedriver: {e}")
                self.driver = self._setup_driver_stealth()
                self.logger.info("使用 selenium-stealth")

            self.logger.info(f"正在訪問 {store_info['name']} 的訂位頁面")

            # 訪問訂位頁面
            self.driver.get(store_info['url'])

            # 等待頁面加載並處理可能的驗證
            if not self._wait_for_page_load(self.driver):
                self.logger.error("頁面加載失敗或無法通過驗證")
                return []

            # 輸出當前頁面資訊
            self.logger.info(f"頁面標題：{self.driver.title}")
            self.logger.info(f"當前 URL：{self.driver.current_url}")

            # 檢查是否成功載入
            if self._is_perimeterx_challenge(self.driver):
                self.logger.error("仍然被 PerimeterX 阻擋")
                # 保存截圖以便調試
                try:
                    self.driver.save_screenshot(f"px_blocked_{store_key}.png")
                    self.logger.info(f"已保存截圖到 px_blocked_{store_key}.png")
                except:
                    pass
                return []

            # 模擬人類瀏覽行為
            self._simulate_human_browsing()

            # 檢查當前頁面的可用性
            availability = self._scan_current_availability(store_key, store_info)

        except Exception as e:
            self.logger.error(f"檢查 {store_info['name']} 可用性時發生錯誤：{e}")

        finally:
            if self.driver:
                self.driver.quit()

        return availability

    def _simulate_human_browsing(self):
        """模擬人類瀏覽行為"""
        try:
            # 隨機滾動頁面
            scroll_height = self.driver.execute_script("return document.body.scrollHeight")

            for _ in range(random.randint(2, 4)):
                scroll_to = random.randint(0, scroll_height)
                self.driver.execute_script(f"window.scrollTo(0, {scroll_to});")
                self._human_like_delay(500, 1000)

            # 滾動回頂部
            self.driver.execute_script("window.scrollTo(0, 0);")
            self._human_like_delay(500, 1000)

        except Exception as e:
            self.logger.debug(f"模擬瀏覽行為失敗：{e}")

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
            # 等待關鍵元素加載
            wait = WebDriverWait(self.driver, 20)

            # 嘗試尋找日期選擇器或日期顯示
            try:
                date_element = wait.until(
                    EC.presence_of_element_located((
                        By.XPATH,
                        "//*[contains(text(), '月') and contains(text(), '日')]"
                    ))
                )

                current_date = self._get_current_selected_date()
                time_slots = self._get_available_time_slots_from_page()

                if time_slots:
                    availability.append({
                        'date': current_date or datetime.now().strftime("%Y-%m-%d"),
                        'times': time_slots,
                        'store': store_info['name'],
                        'store_key': store_key,
                        'additional_info': f"店鋪：{store_info['name']}"
                    })
                    self.logger.info(f"{store_info['name']} - {current_date} 有可用時段：{time_slots}")

            except TimeoutException:
                self.logger.warning("未找到日期選擇器，可能頁面結構已改變")
                # 保存頁面源碼以便調試
                try:
                    with open(f"inline_page_source_{store_key}.html", "w", encoding="utf-8") as f:
                        f.write(self.driver.page_source)
                    self.logger.info(f"已保存頁面源碼到 inline_page_source_{store_key}.html")
                except:
                    pass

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
            xpath = "//*[contains(text(), '月') and contains(text(), '日')]"
            elements = self.driver.find_elements(By.XPATH, xpath)

            for element in elements:
                text = element.text.strip()
                if "月" in text and "日" in text:
                    date_str = self._parse_chinese_date(text)
                    if date_str:
                        self.logger.info(f"找到當前日期：{text} -> {date_str}")
                        return date_str

            # 如果找不到，使用今天的日期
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

            match = re.search(r'(\d+)月(\d+)日', text)
            if match:
                month = int(match.group(1))
                day = int(match.group(2))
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
            time_slot_buttons = self.driver.find_elements(By.CSS_SELECTOR, "button")

            for button in time_slot_buttons:
                text = button.text.strip()
                if text in ["整天", "早上", "中午", "下午", "晚上"]:
                    if button.is_enabled() and not button.get_attribute("disabled"):
                        button_class = button.get_attribute("class") or ""
                        if "disabled" not in button_class.lower():
                            time_slots.append(text)
                            self.logger.info(f"找到可用時段：{text}")

            if not time_slots:
                time_slots = ["可預訂"]

        except Exception as e:
            self.logger.error(f"獲取時段時發生錯誤：{e}")
            time_slots = ["可預訂"]

        return time_slots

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
        return False
