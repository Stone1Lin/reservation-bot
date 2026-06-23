"""
太平山訂位服務
"""
import cv2
import numpy as np
from datetime import datetime
from PIL import Image, ImageEnhance, ImageFilter
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from webdriver_manager.chrome import ChromeDriverManager
import pytesseract
from typing import List, Dict, Any
from services.base_service import BaseReservationService
from config import settings


class TaipingMountainService(BaseReservationService):
    """太平山訂位服務類"""
    
    def __init__(self):
        """初始化太平山服務"""
        super().__init__("太平山")
        self.url = settings.taiping_mountain_url
        self.room_type = settings.taiping_mountain_room_type
        self.driver = None
        self.wait = None
        self.verification_code_path = "verification_code.png"
    
    def _setup_driver(self):
        """設置 WebDriver（背景模式）"""
        try:
            chrome_options = Options()

            # 強制使用背景模式
            chrome_options.add_argument("--headless=new")  # 使用新的 headless 模式
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_argument("--window-size=1920,1080")  # 設定視窗大小

            # 用戶代理設定（模擬正常瀏覽器）
            chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

            # 網站兼容性設定
            chrome_options.add_argument("--disable-blink-features=AutomationControlled")  # 隱藏自動化特徵
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)

            # 性能優化設定
            chrome_options.add_argument("--disable-extensions")
            chrome_options.add_argument("--disable-plugins")
            chrome_options.add_argument("--disable-background-networking")
            chrome_options.add_argument("--disable-background-timer-throttling")
            chrome_options.add_argument("--disable-renderer-backgrounding")
            chrome_options.add_argument("--disable-backgrounding-occluded-windows")

            # 確保在背景模式下網站功能正常
            chrome_options.add_argument("--disable-features=TranslateUI")
            chrome_options.add_argument("--disable-ipc-flooding-protection")

            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)

            # 設定額外的 WebDriver 屬性以避免被檢測
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")

            self.wait = WebDriverWait(self.driver, settings.selenium_timeout)

            self.logger.info("WebDriver 已設置為背景模式")
            self.logger.info(f"視窗大小：{self.driver.get_window_size()}")
            self.logger.info("已隱藏自動化檢測特徵")

        except Exception as e:
            self.logger.error(f"設置 WebDriver 時發生錯誤：{e}")
            raise

    def _test_headless_mode(self) -> bool:
        """
        測試背景模式是否正常工作

        Returns:
            bool: 背景模式是否正常
        """
        try:
            if not self.driver:
                return False

            # 測試基本導航功能
            self.driver.get("data:text/html,<html><body><h1>Headless Test</h1></body></html>")
            test_element = self.driver.find_element(By.TAG_NAME, "h1")

            if test_element.text == "Headless Test":
                self.logger.info("✅ 背景模式基本功能正常")

                # 測試截圖功能（驗證碼需要）
                screenshot_path = "test_headless.png"
                self.driver.save_screenshot(screenshot_path)

                import os
                if os.path.exists(screenshot_path):
                    self.logger.info("✅ 背景模式截圖功能正常")
                    os.remove(screenshot_path)  # 清理測試文件
                    return True
                else:
                    self.logger.warning("❌ 背景模式截圖功能異常")
                    return False
            else:
                self.logger.warning("❌ 背景模式基本功能異常")
                return False

        except Exception as e:
            self.logger.error(f"測試背景模式時發生錯誤：{e}")
            return False

    def _close_driver(self):
        """關閉 WebDriver"""
        if self.driver:
            try:
                self.driver.quit()
                self.logger.info("WebDriver 已關閉")
            except Exception as e:
                self.logger.error(f"關閉 WebDriver 時發生錯誤：{e}")
    
    def check_availability(self) -> Dict[str, List[Dict[str, Any]]]:
        """
        檢查可用性

        Returns:
            Dict[str, List[Dict[str, Any]]]: 按房型分組的可用日期和時間
            格式：{'房型名稱': [{'room_type': '房型', 'date': '日期', 'available': True, ...}, ...]}
        """
        try:
            self._setup_driver()

            # 測試背景模式是否正常
            if not self._test_headless_mode():
                self.logger.warning("背景模式測試失敗，但繼續執行")

            self._navigate_to_page()
            self._handle_announcement()
            self._handle_captcha()
            room_availability = self._select_room_type()
            return room_availability

        except Exception as e:
            self.logger.error(f"檢查可用性時發生錯誤：{e}")
            return {}
        finally:
            self._close_driver()
    
    def _navigate_to_page(self):
        """導航到訂位頁面"""
        try:
            self.driver.get(self.url)
            self.logger.info("成功導航到太平山訂位頁面")
        except Exception as e:
            self.logger.error(f"導航到頁面時發生錯誤：{e}")
            raise
    
    def _handle_announcement(self):
        """處理公告彈窗"""
        try:
            announcement_close = self.wait.until(
                EC.element_to_be_clickable((By.XPATH, "//div[@id='show']/div"))
            )
            announcement_close.click()
            self.logger.info("已關閉公告")
        except TimeoutException:
            self.logger.info("沒有找到公告關閉按鈕或已自動關閉")
        except Exception as e:
            self.logger.error(f"處理公告時發生錯誤：{e}")
    
    def _handle_captcha(self, max_attempts=3):
        """處理驗證碼"""
        for attempt in range(max_attempts):
            try:
                self.logger.info(f"驗證碼處理嘗試 {attempt + 1}/{max_attempts}")

                # 截圖驗證碼
                captcha_element = self.wait.until(
                    EC.presence_of_element_located((By.XPATH, "//*[@id='captchaImg']"))
                )
                captcha_element.screenshot(self.verification_code_path)
                self.logger.info("驗證碼截圖成功")

                # 多種方式識別驗證碼
                captcha_text = self._recognize_captcha()
                if not captcha_text:
                    if attempt < max_attempts - 1:
                        self.logger.warning(f"第 {attempt + 1} 次驗證碼識別失敗，重新嘗試")
                        self._refresh_captcha()
                        continue
                    else:
                        raise Exception("多次嘗試後仍無法識別驗證碼")

                self.logger.info(f"驗證碼識別結果：{captcha_text}")

                # 輸入驗證碼
                captcha_input = self.wait.until(
                    EC.element_to_be_clickable((By.ID, "captcha"))
                )
                captcha_input.clear()
                captcha_input.send_keys(captcha_text)
                self.logger.info("驗證碼輸入完成")

                # 點擊訂房按鈕
                submit_btn = self.wait.until(
                    EC.element_to_be_clickable((By.XPATH, "//input[@type='submit' and @value='線上訂房']"))
                )
                submit_btn.click()
                self.logger.info("已點擊訂房按鈕")

                # 檢查是否成功進入下一頁（沒有驗證碼錯誤提示）
                if self._verify_captcha_success():
                    self.logger.info(f"第 {attempt + 1} 次驗證碼驗證成功")
                    return
                else:
                    if attempt < max_attempts - 1:
                        self.logger.warning(f"第 {attempt + 1} 次驗證碼驗證失敗，重新嘗試")
                        continue
                    else:
                        raise Exception("多次嘗試後驗證碼仍然錯誤")

            except Exception as e:
                if attempt == max_attempts - 1:
                    self.logger.error(f"處理驗證碼時發生錯誤：{e}")
                    raise
                else:
                    self.logger.warning(f"第 {attempt + 1} 次處理驗證碼失敗：{e}，重新嘗試")
                    if attempt < max_attempts - 1:
                        self._refresh_captcha()

    def _recognize_captcha(self) -> str:
        """
        使用多種方法識別驗證碼

        Returns:
            str: 識別出的驗證碼文字
        """
        try:
            image = Image.open(self.verification_code_path)

            # 方法1: 基本OCR
            captcha_text = self._ocr_basic(image)
            if self._validate_captcha_text(captcha_text):
                self.logger.info(f"基本OCR識別成功: {captcha_text}")
                return captcha_text

            # 方法2: 圖像預處理後OCR
            captcha_text = self._ocr_with_preprocessing(image)
            if self._validate_captcha_text(captcha_text):
                self.logger.info(f"預處理OCR識別成功: {captcha_text}")
                return captcha_text

            # 方法3: 使用OpenCV處理
            captcha_text = self._ocr_with_opencv()
            if self._validate_captcha_text(captcha_text):
                self.logger.info(f"OpenCV OCR識別成功: {captcha_text}")
                return captcha_text

            self.logger.warning("所有OCR方法都無法識別出有效驗證碼")
            return ""

        except Exception as e:
            self.logger.error(f"驗證碼識別時發生錯誤：{e}")
            return ""

    def _ocr_basic(self, image) -> str:
        """基本OCR識別"""
        try:
            # 使用多種PSM模式
            psm_modes = ['7', '8', '13', '6']
            for psm in psm_modes:
                text = pytesseract.image_to_string(image, config=f'--psm {psm} -c tessedit_char_whitelist=0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz').strip()
                if text and len(text) >= 3:  # 假設驗證碼至少3個字符
                    return text
            return ""
        except Exception as e:
            self.logger.debug(f"基本OCR識別錯誤：{e}")
            return ""

    def _ocr_with_preprocessing(self, image) -> str:
        """圖像預處理後OCR識別"""
        try:
            # 放大圖像
            image = image.resize((image.width * 3, image.height * 3), Image.LANCZOS)

            # 轉換為灰度
            image = image.convert('L')

            # 增強對比度
            enhancer = ImageEnhance.Contrast(image)
            image = enhancer.enhance(2.0)

            # 增強銳度
            enhancer = ImageEnhance.Sharpness(image)
            image = enhancer.enhance(2.0)

            # 應用濾鏡
            image = image.filter(ImageFilter.MedianFilter())

            # OCR識別
            psm_modes = ['7', '8', '13']
            for psm in psm_modes:
                text = pytesseract.image_to_string(image, config=f'--psm {psm} -c tessedit_char_whitelist=0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz').strip()
                if text and len(text) >= 3:
                    return text
            return ""

        except Exception as e:
            self.logger.debug(f"預處理OCR識別錯誤：{e}")
            return ""

    def _ocr_with_opencv(self) -> str:
        """使用OpenCV處理後OCR識別"""
        try:
            # 讀取圖像
            img = cv2.imread(self.verification_code_path)
            if img is None:
                return ""

            # 轉換為灰度
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

            # 放大圖像
            scale = 3
            gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)

            # 降噪
            gray = cv2.bilateralFilter(gray, 9, 75, 75)

            # 二值化
            _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

            # 形態學操作
            kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
            binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)

            # 保存處理後的圖像
            processed_path = self.verification_code_path.replace('.png', '_processed.png')
            cv2.imwrite(processed_path, binary)

            # OCR識別
            psm_modes = ['7', '8', '13']
            for psm in psm_modes:
                text = pytesseract.image_to_string(processed_path, config=f'--psm {psm} -c tessedit_char_whitelist=0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz').strip()
                if text and len(text) >= 3:
                    return text
            return ""

        except Exception as e:
            self.logger.debug(f"OpenCV OCR識別錯誤：{e}")
            return ""

    def _validate_captcha_text(self, text: str) -> bool:
        """驗證驗證碼文字是否有效"""
        if not text:
            return False

        # 基本驗證：長度和字符
        text = text.strip()
        if len(text) < 3 or len(text) > 8:
            return False

        # 只包含數字和字母
        if not text.isalnum():
            return False

        return True

    def _refresh_captcha(self):
        """刷新驗證碼"""
        try:
            # 嘗試點擊驗證碼圖像來刷新
            captcha_element = self.wait.until(
                EC.element_to_be_clickable((By.XPATH, "//*[@id='captchaImg']"))
            )
            captcha_element.click()
            self.logger.info("已點擊刷新驗證碼")

            # 等待新驗證碼載入
            import time
            time.sleep(1)

        except Exception as e:
            self.logger.debug(f"刷新驗證碼時發生錯誤：{e}")

    def _verify_captcha_success(self) -> bool:
        """驗證驗證碼是否成功"""
        try:
            # 等待一下讓頁面響應
            import time
            time.sleep(2)

            # 檢查是否有錯誤訊息
            error_messages = [
                "驗證碼錯誤",
                "驗證碼不正確",
                "認證碼錯誤",
                "請重新輸入",
                "verification code"
            ]

            page_source = self.driver.page_source.lower()
            for error_msg in error_messages:
                if error_msg.lower() in page_source:
                    return False

            # 檢查是否成功進入房型選擇頁面
            try:
                self.wait.until(
                    EC.presence_of_element_located((By.TAG_NAME, "h3"))
                )
                return True
            except TimeoutException:
                return False

        except Exception as e:
            self.logger.debug(f"驗證驗證碼成功狀態時發生錯誤：{e}")
            return False
    def _select_room_type(self) -> Dict[str, List[Dict[str, Any]]]:
        """選擇房型並獲取每個房型的可預訂時間"""
        try:
            room_availability = {}
            room_types = settings.taiping_mountain_room_type
            processed_rooms = set()  # 記錄已處理的房型，避免重複處理

            self.logger.info(f"目標房型列表：{room_types}")

            # 逐個處理房型，每次重新獲取房型列表避免 stale element
            for room_type in room_types:
                try:
                    if room_type in processed_rooms:
                        continue

                    self.logger.info(f"正在尋找房型 '{room_type}'")

                    # 重新獲取房型列表
                    room_list = self.wait.until(
                        EC.presence_of_all_elements_located((By.TAG_NAME, "h3"))
                    )

                    target_room = None
                    for room in room_list:
                        try:
                            if room.text and room.text.strip() == room_type:
                                target_room = room
                                break
                        except Exception as e:
                            self.logger.debug(f"檢查房型元素時發生錯誤：{e}")
                            continue

                    if not target_room:
                        self.logger.warning(f"未找到房型：{room_type}")
                        room_availability[room_type] = []
                        processed_rooms.add(room_type)
                        continue

                    self.logger.info(f"找到目標房型：{room_type}")

                    # 點擊該房型的訂房按鈕
                    submit_btn = self._find_room_submit_button(target_room)
                    if not submit_btn:
                        self.logger.warning(f"未找到房型 '{room_type}' 的訂房按鈕")
                        room_availability[room_type] = []
                        processed_rooms.add(room_type)
                        continue

                    submit_btn.click()
                    self.logger.info(f"已點擊房型 '{room_type}' 的訂房按鈕")

                    # 獲取該房型的可用日期
                    available_dates = self._get_available_dates_for_room_type(room_type)
                    room_availability[room_type] = available_dates

                    self.logger.info(f"房型 '{room_type}' 找到 {len(available_dates)} 個可預訂時段")
                    processed_rooms.add(room_type)

                except Exception as e:
                    self.logger.error(f"處理房型 '{room_type}' 時發生錯誤：{e}")
                    room_availability[room_type] = []
                    processed_rooms.add(room_type)

            return room_availability

        except Exception as e:
            self.logger.error(f"選擇房型時發生錯誤：{e}")
            raise

    def _find_room_submit_button(self, room_element):
        """
        尋找房型的訂房按鈕

        Args:
            room_element: 房型元素

        Returns:
            WebElement: 訂房按鈕元素，找不到則返回 None
        """
        try:
            # 方法1: 使用原來的 XPath
            submit_btn = room_element.find_element(
                By.XPATH,
                ".//following-sibling::input[@type='submit' and @value='我要訂房' and @class='text']"
            )
            return submit_btn
        except Exception as e:
            self.logger.debug(f"方法1找不到訂房按鈕：{e}")

        try:
            # 方法2: 更寬鬆的搜尋
            submit_btn = room_element.find_element(
                By.XPATH,
                ".//following-sibling::input[@value='我要訂房']"
            )
            return submit_btn
        except Exception as e:
            self.logger.debug(f"方法2找不到訂房按鈕：{e}")

        try:
            # 方法3: 在父元素中搜尋
            parent = room_element.find_element(By.XPATH, "..")
            submit_btn = parent.find_element(
                By.XPATH,
                ".//input[@type='submit' and @value='我要訂房']"
            )
            return submit_btn
        except Exception as e:
            self.logger.debug(f"方法3找不到訂房按鈕：{e}")

        return None

    def _return_to_room_selection(self, room_name: str) -> bool:
        """
        返回到房型選擇頁面

        Args:
            room_name: 當前處理的房型名稱

        Returns:
            bool: 是否成功返回
        """
        try:
            # 嘗試多種返回按鈕的定位方式
            back_button_xpaths = [
                "//input[@type='reset' and @value='回選擇房型' and @class='btn']",
                "//input[@value='回選擇房型']",
                "//input[contains(@value, '回選') or contains(@value, '返回')]",
                "//button[contains(text(), '回選擇房型')]",
                "//a[contains(text(), '回選擇房型')]"
            ]

            for xpath in back_button_xpaths:
                try:
                    back_btn = self.wait.until(
                        EC.element_to_be_clickable((By.XPATH, xpath))
                    )
                    back_btn.click()
                    self.logger.info(f"已返回選擇房型頁面（處理完房型：{room_name}）")

                    # 等待房型頁面載入
                    self.wait.until(
                        EC.presence_of_element_located((By.TAG_NAME, "h3"))
                    )
                    return True

                except TimeoutException:
                    self.logger.debug(f"使用 XPath {xpath} 找不到返回按鈕")
                    continue

            # 如果找不到返回按鈕，嘗試重新導航到主頁面
            self.logger.warning(f"找不到返回按鈕，嘗試重新導航（房型：{room_name}）")
            self._navigate_to_page()
            self._handle_announcement()
            self._handle_captcha()
            return True

        except Exception as e:
            self.logger.error(f"返回房型選擇頁面時發生錯誤（房型：{room_name}）：{e}")
            return False

    def _get_available_dates_for_room_type(self, room_name: str) -> List[Dict[str, Any]]:
        """
        獲取指定房型的可用日期

        Args:
            room_name: 房型名稱

        Returns:
            List[Dict[str, Any]]: 該房型的可用日期和時間列表
        """
        try:
            calendar_ids = ['tr_calendar1', 'tr_calendar2', 'tr_calendar3']
            all_holiday_elements = []

            for calendar_id in calendar_ids:
                try:
                    calendar_ele = self.wait.until(
                        EC.presence_of_element_located((By.ID, calendar_id))
                    )

                    # 嘗試獲取日曆的月份信息
                    calendar_month_year = self._extract_calendar_month_year(calendar_ele)
                    self.logger.info(f"日曆 {calendar_id} 對應月份：{calendar_month_year}")

                    tbody_elements = self.wait.until(
                        lambda _: calendar_ele.find_elements(By.XPATH, "./table/tbody/tr")
                        if len(calendar_ele.find_elements(By.XPATH, "./table/tbody/tr")) > 0
                        else False
                    )

                    for tbody in tbody_elements:
                        available_elements = self._find_order_holiday_recursive(tbody)
                        # 為每個元素添加月份信息
                        for element in available_elements:
                            element.calendar_month_year = calendar_month_year
                        all_holiday_elements.extend(available_elements)

                except TimeoutException:
                    self.logger.info(f"無法找到日曆 {calendar_id}")
                    continue

            self.logger.info(f"房型 '{room_name}' 總共找到 {len(all_holiday_elements)} 個可訂位元素 (order_holiday + order_day)")

            # 解析日期和時間信息
            availability_data = []
            for element in all_holiday_elements:
                try:
                    # 嘗試多種方式獲取日期信息
                    date_str = None

                    # 方法1: 從 title 屬性獲取
                    title = element.get_attribute('title')
                    if title and title.strip():
                        date_str = title.strip()
                        self.logger.debug(f"從 title 獲取日期：{date_str}")

                    # 方法2: 從元素文本獲取
                    if not date_str:
                        text = element.text
                        if text and text.strip():
                            date_str = text.strip()
                            self.logger.debug(f"從 text 獲取日期：{date_str}")

                    # 方法3: 從 onclick 屬性獲取（可能包含日期信息）
                    if not date_str:
                        onclick = element.get_attribute('onclick')
                        if onclick:
                            self.logger.debug(f"onClick 屬性：{onclick}")
                            # 嘗試從 onclick 中提取日期信息
                            import re
                            date_match = re.search(r'(\d{4}[-/]\d{1,2}[-/]\d{1,2})', onclick)
                            if date_match:
                                date_str = date_match.group(1)
                                self.logger.debug(f"從 onclick 提取日期：{date_str}")

                    # 方法4: 檢查父元素或相鄰元素
                    if not date_str:
                        try:
                            # 檢查父元素
                            parent = element.find_element(By.XPATH, "..")
                            parent_text = parent.text if parent else ""
                            if parent_text and len(parent_text) < 50:  # 避免獲取過長的文本
                                self.logger.debug(f"父元素文本：{parent_text}")

                            # 檢查所有屬性
                            all_attrs = self.driver.execute_script(
                                "var items = {}; for (index = 0; index < arguments[0].attributes.length; ++index) { items[arguments[0].attributes[index].name] = arguments[0].attributes[index].value }; return items;",
                                element
                            )
                            self.logger.debug(f"元素所有屬性：{all_attrs}")

                            # 嘗試從各種屬性中解析日期
                            for attr_name, attr_value in all_attrs.items():
                                if attr_value and isinstance(attr_value, str):
                                    # 嘗試提取日期模式
                                    date_patterns = [
                                        r'(\d{4}[-/]\d{1,2}[-/]\d{1,2})',  # YYYY-MM-DD 或 YYYY/MM/DD
                                        r'(\d{1,2}[-/]\d{1,2})',           # MM-DD 或 MM/DD
                                        r'(\d{1,2})'                       # DD
                                    ]

                                    for pattern in date_patterns:
                                        match = re.search(pattern, attr_value)
                                        if match:
                                            potential_date = match.group(1)
                                            self.logger.debug(f"從屬性 {attr_name} 提取潛在日期：{potential_date}")
                                            if self._validate_date_string(potential_date):
                                                date_str = potential_date
                                                break
                                    if date_str:
                                        break

                        except Exception as attr_e:
                            self.logger.debug(f"獲取元素屬性時發生錯誤：{attr_e}")

                    # 方法5: 檢查 data-* 屬性
                    if not date_str:
                        try:
                            data_attrs = ['data-date', 'data-day', 'data-time', 'data-value']
                            for attr in data_attrs:
                                value = element.get_attribute(attr)
                                if value and self._validate_date_string(value):
                                    date_str = value
                                    self.logger.debug(f"從 {attr} 獲取日期：{date_str}")
                                    break
                        except Exception as e:
                            self.logger.debug(f"檢查 data 屬性時發生錯誤：{e}")

                    # 嘗試結合日曆月份信息完善日期
                    if date_str:
                        final_date = self._construct_full_date(date_str, getattr(element, 'calendar_month_year', None))

                        date_info = {
                            'room_type': room_name,
                            'date': final_date,
                            'element': element,  # 保存元素用於後續點擊操作
                            'available': True,
                            'raw_date': date_str,  # 保存原始日期
                            'calendar_month': getattr(element, 'calendar_month_year', None)
                        }
                        availability_data.append(date_info)
                        self.logger.info(f"成功解析日期：{final_date} (原始：{date_str}, 日曆月份：{getattr(element, 'calendar_month_year', 'N/A')})")
                    else:
                        self.logger.warning(f"無法從元素獲取日期信息，元素HTML：{element.get_attribute('outerHTML')[:200]}")

                except Exception as e:
                    self.logger.error(f"解析可訂位元素時發生錯誤：{e}")
                    continue

            # 返回到選擇房型頁面（如果有返回按鈕）
            self._return_to_room_selection(room_name)

            return availability_data

        except Exception as e:
            self.logger.error(f"獲取房型 '{room_name}' 可用日期時發生錯誤：{e}")
            return []

    def _get_available_dates(self) -> List[Dict[str, Any]]:
        """
        獲取可用日期
        
        Returns:
            List[Dict[str, Any]]: 可用日期列表
        """
        try:
            calendar_ids = ['tr_calendar1', 'tr_calendar2', 'tr_calendar3']
            all_holiday_elements = []
            
            for calendar_id in calendar_ids:
                try:
                    calendar_ele = self.wait.until(
                        EC.presence_of_element_located((By.ID, calendar_id))
                    )
                    tbody_elements = self.wait.until(
                        lambda _: calendar_ele.find_elements(By.XPATH, "./table/tbody/tr")
                        if len(calendar_ele.find_elements(By.XPATH, "./table/tbody/tr")) > 0
                        else False
                    )
                    
                    for tbody in tbody_elements:
                        available_elements = self._find_order_holiday_recursive(tbody)
                        all_holiday_elements.extend(available_elements)

                except TimeoutException:
                    self.logger.info(f"無法找到日曆 {calendar_id}")
                    continue

            self.logger.info(f"總共找到 {len(all_holiday_elements)} 個可訂位元素 (order_holiday + order_day)")
            
            # TODO: 解析日期信息並返回結構化數據
            # 這裡需要根據實際的 HTML 結構來解析日期和時間信息
            availability_data = []
            for _ in all_holiday_elements:
                # 解析元素獲取日期和時間信息
                # 這部分需要根據實際的 HTML 結構來實現
                pass
            
            # 返回選擇房型
            back_room_type_btn = self.wait.until(
                EC.element_to_be_clickable((By.XPATH, "//input[@type='reset' and @value='回選擇房型' and @class='btn'"))
            )
            back_room_type_btn.click()
            self.logger.info("返回選擇房型頁面")
            return availability_data
            
        except Exception as e:
            self.logger.error(f"獲取可用日期時發生錯誤：{e}")
            return []
    
    def _find_order_holiday_recursive(self, element, result_list=None):
        """
        遞迴查找所有具有 class="order_holiday" 或 class="order_day" 屬性的可訂位元素

        Args:
            element: 當前要搜索的 WebElement
            result_list: 存儲結果的列表

        Returns:
            List: 包含所有找到的可訂位元素的列表 (order_holiday + order_day)
        """
        if result_list is None:
            result_list = []

        try:
            class_attr = element.get_attribute("class")
            if class_attr:
                # 檢查是否包含 order_holiday 或 order_day
                if "order_holiday" in class_attr or "order_day" in class_attr:
                    result_list.append(element)
                    # 記錄找到的元素類型
                    element_type = "order_holiday" if "order_holiday" in class_attr else "order_day"
                    self.logger.debug(f"找到可訂位元素：{element_type} - {element.text}")

            child_elements = element.find_elements(By.XPATH, "./*")
            for child in child_elements:
                self._find_order_holiday_recursive(child, result_list)

        except Exception as e:
            self.logger.error(f"處理元素時發生錯誤：{e}")

        return result_list

    def _validate_date_string(self, date_str: str) -> bool:
        """
        驗證日期字符串是否有效

        Args:
            date_str: 待驗證的日期字符串

        Returns:
            bool: 是否為有效日期
        """
        if not date_str or not isinstance(date_str, str):
            return False

        date_str = date_str.strip()

        # 檢查是否為純數字日期（1-31）
        if date_str.isdigit():
            day = int(date_str)
            return 1 <= day <= 31

        # 檢查其他日期格式
        import re
        date_patterns = [
            r'^\d{4}[-/]\d{1,2}[-/]\d{1,2}$',  # YYYY-MM-DD 或 YYYY/MM/DD
            r'^\d{1,2}[-/]\d{1,2}$',           # MM-DD 或 MM/DD
        ]

        for pattern in date_patterns:
            if re.match(pattern, date_str):
                try:
                    # 嘗試解析日期以驗證有效性
                    if '/' in date_str:
                        parts = date_str.split('/')
                    else:
                        parts = date_str.split('-')

                    if len(parts) == 3:  # YYYY-MM-DD
                        year, month, day = int(parts[0]), int(parts[1]), int(parts[2])
                        return 1900 <= year <= 2100 and 1 <= month <= 12 and 1 <= day <= 31
                    elif len(parts) == 2:  # MM-DD
                        month, day = int(parts[0]), int(parts[1])
                        return 1 <= month <= 12 and 1 <= day <= 31

                except (ValueError, IndexError):
                    continue

        return False

    def _extract_calendar_month_year(self, calendar_element) -> str:
        """
        從日曆元素中提取月份和年份信息

        Args:
            calendar_element: 日曆元素

        Returns:
            str: 月份年份信息，格式如 "2025-10"
        """
        try:
            # 嘗試多種方式獲取月份年份信息
            selectors = [
                ".//th[contains(@class, 'calendar_title')]",
                ".//th[contains(text(), '年') and contains(text(), '月')]",
                ".//caption",
                ".//thead//th[1]",
                ".//th[1]",
            ]

            for selector in selectors:
                try:
                    title_elements = calendar_element.find_elements(By.XPATH, selector)
                    for title_element in title_elements:
                        title_text = title_element.text.strip()
                        if title_text:
                            self.logger.debug(f"找到日曆標題：{title_text}")

                            # 嘗試提取年月信息
                            import re
                            # 匹配格式如：2025年10月、2025-10、10月 2025等
                            patterns = [
                                r'(\d{4})年(\d{1,2})月',
                                r'(\d{4})[-/](\d{1,2})',
                                r'(\d{1,2})月\s*(\d{4})',
                                r'(\d{4})\s+(\d{1,2})',
                                r'(\d{1,2})/(\d{4})'
                            ]

                            for pattern in patterns:
                                match = re.search(pattern, title_text)
                                if match:
                                    if '月' in pattern or pattern.endswith('(\d{1,2})'):
                                        year, month = match.group(1), match.group(2)
                                    else:
                                        year, month = match.group(1), match.group(2)

                                    return f"{year}-{int(month):02d}"

                except Exception as e:
                    self.logger.debug(f"處理日曆標題元素時發生錯誤：{e}")
                    continue

            # 如果無法從標題獲取，嘗試從 ID 推斷
            current_date = datetime.now()
            calendar_id = calendar_element.get_attribute('id')

            if calendar_id == 'tr_calendar1':
                # 假設是當前月份
                return f"{current_date.year}-{current_date.month:02d}"
            elif calendar_id == 'tr_calendar2':
                # 假設是下個月
                next_month = current_date.month + 1
                year = current_date.year
                if next_month > 12:
                    next_month = 1
                    year += 1
                return f"{year}-{next_month:02d}"
            elif calendar_id == 'tr_calendar3':
                # 假設是下下個月
                next_month = current_date.month + 2
                year = current_date.year
                if next_month > 12:
                    next_month = next_month - 12
                    year += 1
                return f"{year}-{next_month:02d}"

        except Exception as e:
            self.logger.error(f"提取日曆月份年份時發生錯誤：{e}")

        # 兜底：返回當前月份
        current_date = datetime.now()
        return f"{current_date.year}-{current_date.month:02d}"

    def _construct_full_date(self, date_str: str, calendar_month_year: str) -> str:
        """
        結合日期字符串和日曆月份信息構建完整日期

        Args:
            date_str: 原始日期字符串
            calendar_month_year: 日曆月份年份，格式如 "2025-10"

        Returns:
            str: 完整日期字符串
        """
        try:
            if not date_str:
                return ""

            date_str = date_str.strip()

            # 如果已經是完整日期格式，直接返回
            import re
            if re.match(r'^\d{4}[-/]\d{1,2}[-/]\d{1,2}$', date_str):
                return date_str

            # 如果有日曆月份信息，結合使用
            if calendar_month_year:
                try:
                    year, month = calendar_month_year.split('-')

                    # 如果是純數字（日期）
                    if date_str.isdigit():
                        day = int(date_str)
                        if 1 <= day <= 31:
                            return f"{year}-{month}-{day:02d}"

                    # 如果是月-日格式，使用提供的年份
                    elif re.match(r'^\d{1,2}[-/]\d{1,2}$', date_str):
                        parts = re.split(r'[-/]', date_str)
                        if len(parts) == 2:
                            parsed_month, day = int(parts[0]), int(parts[1])
                            # 檢查月份是否匹配
                            if parsed_month == int(month):
                                return f"{year}-{month}-{day:02d}"
                            else:
                                # 月份不匹配，使用解析的月份
                                return f"{year}-{parsed_month:02d}-{day:02d}"

                except (ValueError, IndexError) as e:
                    self.logger.debug(f"解析日曆月份信息時發生錯誤：{e}")

            # 兜底：如果沒有日曆月份信息或解析失敗，使用當前日期補全
            current_date = datetime.now()

            if date_str.isdigit():
                day = int(date_str)
                if 1 <= day <= 31:
                    return f"{current_date.year}-{current_date.month:02d}-{day:02d}"

            elif re.match(r'^\d{1,2}[-/]\d{1,2}$', date_str):
                parts = re.split(r'[-/]', date_str)
                if len(parts) == 2:
                    month, day = int(parts[0]), int(parts[1])
                    if 1 <= month <= 12 and 1 <= day <= 31:
                        return f"{current_date.year}-{month:02d}-{day:02d}"

            # 如果都無法解析，返回原始字符串
            self.logger.warning(f"無法構建完整日期，返回原始值：{date_str}")
            return date_str

        except Exception as e:
            self.logger.error(f"構建完整日期時發生錯誤：{e}")
            return date_str or ""

    def make_reservation(self, date: str, time: str, **kwargs) -> bool:
        """
        進行訂位

        Args:
            date: 日期
            time: 時間
            **kwargs: 其他參數

        Returns:
            bool: 訂位是否成功
        """
        # TODO: 實現訂位功能
        self.logger.warning(f"訂位功能尚未實現 (date={date}, time={time}, kwargs={kwargs})")
        return False
    
    def __del__(self):
        """析構函數，確保 WebDriver 被正確關閉"""
        self._close_driver() 