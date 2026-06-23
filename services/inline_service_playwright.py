"""
Inline.app 訂位服務 - Playwright 版本
作為 Selenium 的替代方案，Playwright 有更好的反檢測能力
"""
import time
import random
from datetime import datetime
from typing import List, Dict, Any, Optional

try:
    from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False
    sync_playwright = None
    PlaywrightTimeout = Exception

from .base_service import BaseReservationService


class InlineServicePlaywright(BaseReservationService):
    """Inline.app 訂位服務類 - Playwright 版本"""

    def __init__(self, store_type: str = "all"):
        """
        初始化服務

        Args:
            store_type: 店鋪類型 ('taipei_hanlai', 'kaohsiung_hanshin', 'all')
        """
        if not PLAYWRIGHT_AVAILABLE:
            raise ImportError(
                "Playwright 未安裝。請執行：\n"
                "pip install playwright\n"
                "playwright install chromium"
            )

        super().__init__("Inline 訂位服務 (Playwright)")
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

    def _check_store_availability(
        self, store_key: str, store_info: Dict[str, str]
    ) -> List[Dict[str, Any]]:
        """
        檢查單一店鋪的可用性

        Args:
            store_key: 店鋪鍵值
            store_info: 店鋪信息

        Returns:
            List[Dict[str, Any]]: 該店鋪的可用日期和時間
        """
        availability = []

        with sync_playwright() as p:
            # 啟動瀏覽器
            browser = p.chromium.launch(
                headless=False,  # Playwright 的 headless 模式也能很好地工作
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--no-sandbox',
                    '--disable-dev-shm-usage',
                ]
            )

            # 創建瀏覽器上下文
            context = browser.new_context(
                user_agent=(
                    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) '
                    'AppleWebKit/537.36 (KHTML, like Gecko) '
                    'Chrome/131.0.0.0 Safari/537.36'
                ),
                viewport={'width': 1920, 'height': 1080},
                locale='zh-TW',
                timezone_id='Asia/Taipei',
                # 啟用 JavaScript
                java_script_enabled=True,
                # 接受所有 cookies
                accept_downloads=False,
            )

            # 添加額外的初始化腳本以隱藏自動化特徵
            context.add_init_script("""
                // 隱藏 webdriver 屬性
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                });

                // 模擬真實的 Chrome 環境
                window.chrome = {
                    runtime: {}
                };

                // 添加插件
                Object.defineProperty(navigator, 'plugins', {
                    get: () => [1, 2, 3, 4, 5]
                });

                // 模擬語言設定
                Object.defineProperty(navigator, 'languages', {
                    get: () => ['zh-TW', 'zh', 'en-US', 'en']
                });
            """)

            try:
                page = context.new_page()

                self.logger.info(f"正在訪問 {store_info['name']} 的訂位頁面")

                # 訪問頁面
                page.goto(store_info['url'], wait_until='networkidle', timeout=30000)

                # 檢查是否遇到 PerimeterX challenge
                page_content = page.content().lower()

                if 'perimeterx' in page_content or 'access to this page has been denied' in page_content:
                    self.logger.warning("偵測到 PerimeterX 驗證")

                    # 嘗試處理 PX challenge
                    if self._handle_perimeterx_playwright(page):
                        self.logger.info("成功通過 PerimeterX 驗證")
                    else:
                        self.logger.error("無法通過 PerimeterX 驗證")
                        # 保存截圖
                        page.screenshot(path=f"px_blocked_{store_key}_playwright.png")
                        return []

                # 模擬人類行為
                self._simulate_human_behavior_playwright(page)

                # 獲取頁面信息
                self.logger.info(f"頁面標題：{page.title()}")
                self.logger.info(f"當前 URL：{page.url}")

                # 檢查可用性
                availability = self._scan_availability_playwright(page, store_key, store_info)

            except PlaywrightTimeout as e:
                self.logger.error(f"頁面載入超時：{e}")
                try:
                    page.screenshot(path=f"timeout_{store_key}_playwright.png")
                except:
                    pass

            except Exception as e:
                self.logger.error(f"檢查可用性時發生錯誤：{e}")
                import traceback
                self.logger.error(traceback.format_exc())

            finally:
                browser.close()

        return availability

    def _handle_perimeterx_playwright(self, page, max_wait: int = 60) -> bool:
        """
        使用 Playwright 處理 PerimeterX 驗證

        Args:
            page: Playwright page 物件
            max_wait: 最大等待時間（秒）

        Returns:
            bool: 是否成功通過驗證
        """
        self.logger.info("嘗試處理 PerimeterX 驗證...")

        start_time = time.time()

        while time.time() - start_time < max_wait:
            try:
                page_content = page.content().lower()

                # 檢查是否已通過驗證
                if 'perimeterx' not in page_content:
                    return True

                # 尋找 "Press & Hold" 按鈕
                try:
                    button = page.locator('.px-captcha-error-button').first

                    if button.is_visible():
                        self.logger.info("找到 Press & Hold 按鈕，嘗試點擊...")

                        # 獲取按鈕位置
                        box = button.bounding_box()

                        if box:
                            # 移動到按鈕並長按
                            page.mouse.move(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2)
                            time.sleep(random.uniform(0.5, 1))

                            # 長按
                            page.mouse.down()
                            time.sleep(random.uniform(3, 5))
                            page.mouse.up()

                            # 等待響應
                            time.sleep(3)

                except Exception as e:
                    self.logger.debug(f"處理按鈕時發生錯誤：{e}")

                # 等待後重試
                time.sleep(2)

            except Exception as e:
                self.logger.debug(f"處理 PX 驗證時發生錯誤：{e}")

        return False

    def _simulate_human_behavior_playwright(self, page):
        """使用 Playwright 模擬人類行為"""
        try:
            # 隨機滾動
            for _ in range(random.randint(2, 4)):
                scroll_y = random.randint(100, 800)
                page.mouse.wheel(0, scroll_y)
                time.sleep(random.uniform(0.3, 0.8))

            # 滾動回頂部
            page.mouse.wheel(0, -1000)
            time.sleep(random.uniform(0.5, 1))

            # 隨機移動滑鼠
            for _ in range(random.randint(1, 3)):
                x = random.randint(100, 1800)
                y = random.randint(100, 900)
                page.mouse.move(x, y)
                time.sleep(random.uniform(0.1, 0.3))

        except Exception as e:
            self.logger.debug(f"模擬行為失敗：{e}")

    def _scan_availability_playwright(
        self, page, store_key: str, store_info: Dict[str, str]
    ) -> List[Dict[str, Any]]:
        """
        使用 Playwright 掃描可用性

        Args:
            page: Playwright page 物件
            store_key: 店鋪鍵值
            store_info: 店鋪信息

        Returns:
            List[Dict[str, Any]]: 可用日期和時段列表
        """
        availability = []

        try:
            # 等待日期元素加載
            try:
                page.wait_for_selector(
                    "text=/\\d+月\\d+日/",
                    timeout=10000
                )
            except PlaywrightTimeout:
                self.logger.warning("未找到日期選擇器")
                # 保存頁面以便調試
                page.screenshot(path=f"no_date_{store_key}_playwright.png")
                with open(f"page_source_{store_key}_playwright.html", "w", encoding="utf-8") as f:
                    f.write(page.content())
                return []

            # 獲取當前日期
            current_date = self._get_current_date_playwright(page)

            # 獲取可用時段
            time_slots = self._get_time_slots_playwright(page)

            if time_slots:
                availability.append({
                    'date': current_date or datetime.now().strftime("%Y-%m-%d"),
                    'times': time_slots,
                    'store': store_info['name'],
                    'store_key': store_key,
                    'additional_info': f"店鋪：{store_info['name']}"
                })
                self.logger.info(f"{store_info['name']} - {current_date} 有可用時段：{time_slots}")
            else:
                self.logger.info(f"{store_info['name']} - {current_date} 無可用時段")

        except Exception as e:
            self.logger.error(f"掃描可用性時發生錯誤：{e}")

        return availability

    def _get_current_date_playwright(self, page) -> Optional[str]:
        """使用 Playwright 獲取當前日期"""
        try:
            # 尋找包含 "月" 和 "日" 的元素
            date_elements = page.locator("text=/\\d+月\\d+日/").all()

            for element in date_elements:
                text = element.text_content()
                if text:
                    date_str = self._parse_chinese_date(text)
                    if date_str:
                        self.logger.info(f"找到當前日期：{text} -> {date_str}")
                        return date_str

            # 如果找不到，使用今天
            today = datetime.now().strftime("%Y-%m-%d")
            self.logger.info(f"使用今天的日期：{today}")
            return today

        except Exception as e:
            self.logger.error(f"獲取日期時發生錯誤：{e}")
            return None

    def _get_time_slots_playwright(self, page) -> List[str]:
        """使用 Playwright 獲取可用時段"""
        time_slots = []

        try:
            # 尋找時段按鈕
            buttons = page.locator("button").all()

            for button in buttons:
                try:
                    text = button.text_content()
                    if text and text.strip() in ["整天", "早上", "中午", "下午", "晚上"]:
                        # 檢查按鈕是否可用
                        if button.is_enabled() and not button.is_disabled():
                            time_slots.append(text.strip())
                            self.logger.info(f"找到可用時段：{text}")
                except:
                    continue

            if not time_slots:
                time_slots = ["可預訂"]

        except Exception as e:
            self.logger.error(f"獲取時段時發生錯誤：{e}")
            time_slots = ["可預訂"]

        return time_slots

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
